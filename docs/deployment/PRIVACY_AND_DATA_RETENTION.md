# Privacy and Data Retention

This document reflects application behavior. Hosting and NVIDIA provider retention also depend on their current terms and operator configuration.

## Data processed

- Chat messages, short conversation context, and user-attached text are processed by CyberGPT. If provider inference is needed, that content is sent to the configured NVIDIA NIM endpoint.
- Retrieved CyBOK content and citations are sent as a separate untrusted evidence message only when the local retrieval result passes citation validation.
- An optional NVIDIA NIM BYOK credential is held in page memory, sent to CyberGPT in the chat request, and used for the NVIDIA request. It is not intentionally logged or stored server-side. Legacy `cybergpt_byok` localStorage is migrated in memory and removed on the next settings/chat read.
- A password candidate is submitted to the local password-audit endpoint when requested. The application does not log, retain, or send it to NVIDIA; the response contains length and audit results, not the candidate itself. Use test values rather than real passwords.
- Planner tasks persist in browser localStorage until deleted or browser site data is cleared. Recent-operation labels and chat transcript are held in page memory.

## Server retention

- Development uses bounded process memory. Conversation history is capped at 10 messages/session and 512 sessions; stale sessions expire after the configured two-hour inactivity period, and process restart clears the cache.
- Production requires Redis. Conversation history uses the opaque, signed browser-session ID as a Redis key and has a two-hour TTL. The cookie is HttpOnly, SameSite Strict, Secure in production, refreshed while active, and expires after two hours.
- The clear-history control deletes only the active browser session's history, clears the visible chat view, and rotates its identifier. It cannot delete prompts already sent to NVIDIA.
- Redis persistence, backups, operator logs, and infrastructure access logs are controlled by the deployment operator and must follow the staging/production guide.

## Provider and deletion limits

The browser sends chat prompts, attachments, and an optional BYOK key to this application's same-origin API. When provider inference is used, CyberGPT sends the prompt/context and optional BYOK key only to its configured NVIDIA NIM API base URL. Production configuration pins that URL to NVIDIA's HTTPS endpoint. Provider retention is subject to NVIDIA's applicable account terms and controls; CyberGPT cannot promise provider deletion.

The application does not provide a cross-device account or durable user identity. Clearing browser storage removes Planner data and page-held state; server history is cleared using the in-app control or expires from Redis. Infrastructure logs/backups may have separate retention.
