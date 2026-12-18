"""Bounded, expiring chat history keyed only by a server-issued session ID."""

from __future__ import annotations

import json
import time
from collections import OrderedDict, deque
from threading import RLock


class ChatHistoryStore:
    def __init__(self, redis_client=None, ttl_seconds: int = 7200, max_sessions: int = 512, max_messages: int = 10):
        self.redis = redis_client
        self.ttl_seconds = int(ttl_seconds)
        self.max_sessions = int(max_sessions)
        self.max_messages = int(max_messages)
        self.memory = OrderedDict()
        self.last_seen = {}
        self.lock = RLock()

    def _cleanup(self, now=None):
        now = now or time.time()
        expired = [sid for sid, ts in self.last_seen.items() if now - ts > self.ttl_seconds]
        for sid in expired:
            self.memory.pop(sid, None)
            self.last_seen.pop(sid, None)

    def append(self, session_id: str, role: str, content: str):
        item = json.dumps({"role": role, "content": content}, ensure_ascii=False)
        if self.redis is not None:
            key = f"cybergpt:chat:{session_id}"
            pipe = self.redis.pipeline(transaction=True)
            pipe.rpush(key, item)
            pipe.ltrim(key, -self.max_messages, -1)
            pipe.expire(key, self.ttl_seconds)
            pipe.execute()
            return
        now = time.time()
        with self.lock:
            self._cleanup(now)
            if session_id not in self.memory:
                while len(self.memory) >= self.max_sessions:
                    old, _ = self.memory.popitem(last=False)
                    self.last_seen.pop(old, None)
                self.memory[session_id] = deque(maxlen=self.max_messages)
            self.memory[session_id].append({"role": role, "content": content})
            self.last_seen[session_id] = now
            self.memory.move_to_end(session_id)

    def get(self, session_id: str):
        if self.redis is not None:
            rows = self.redis.lrange(f"cybergpt:chat:{session_id}", 0, -1)
            if rows:
                self.redis.expire(f"cybergpt:chat:{session_id}", self.ttl_seconds)
            return [json.loads(row) for row in rows]
        now = time.time()
        with self.lock:
            self._cleanup(now)
            self.last_seen[session_id] = now
            return list(self.memory.get(session_id, ()))

    def clear(self, session_id: str):
        if self.redis is not None:
            return int(self.redis.eval(
                "local n=redis.call('LLEN',KEYS[1]); redis.call('DEL',KEYS[1]); return n",
                1, f"cybergpt:chat:{session_id}"
            ))
        with self.lock:
            removed = self.memory.pop(session_id, None)
            self.last_seen.pop(session_id, None)
            return len(removed) if removed else 0

    def count(self):
        if self.redis is not None:
            return sum(1 for _ in self.redis.scan_iter(match="cybergpt:chat:*", count=200))
        with self.lock:
            self._cleanup()
            return len(self.memory)
