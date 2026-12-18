"""Environment-driven configuration for CyberGPT."""

from __future__ import annotations

import os
import re
import secrets
from datetime import timedelta
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


def _csv(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class BaseConfig:
    ENV = "development"
    DEBUG = False
    TESTING = False
    SECRET_KEY = os.getenv("SECRET_KEY")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    JSON_SORT_KEYS = False
    SESSION_COOKIE_NAME = "cybergpt_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_SAMESITE = "Strict"
    SESSION_PERMANENT = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    SESSION_REFRESH_EACH_REQUEST = True
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    ALLOWED_ORIGINS = _csv("ALLOWED_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000")
    TRUSTED_HOSTS = _csv("TRUSTED_HOSTS") or None
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
    TRUST_PROXY = os.getenv("TRUST_PROXY", "0") == "1"
    REQUIRE_HTTPS = os.getenv("REQUIRE_HTTPS", "0") == "1"
    ENABLE_HSTS = os.getenv("ENABLE_HSTS", "0") == "1"
    NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_API_KEYS = _csv("NVIDIA_API_KEYS") or _csv("NVIDIA_API_KEY")
    RATELIMIT_STORAGE_URL = os.getenv("RATELIMIT_STORAGE_URL", "memory://")
    RATE_LIMIT_BACKEND = "memory"
    KNOWLEDGE_DB_PATH = os.getenv("KNOWLEDGE_DB_PATH", "knowledge/index/knowledge.db")
    KNOWLEDGE_BACKUP_DIR = os.getenv("KNOWLEDGE_BACKUP_DIR", "knowledge/backups")
    CHAT_SESSION_TTL_SECONDS = 7200


class DevelopmentConfig(BaseConfig):
    ENV = "development"
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"


class ProductionConfig(BaseConfig):
    ENV = "production"
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    RATE_LIMIT_BACKEND = "redis"
    REQUIRE_HTTPS = True

    @classmethod
    def validate(cls, values: dict | None = None) -> None:
        values = values or {}
        secret = values.get("SECRET_KEY", os.getenv("SECRET_KEY", ""))
        if (not isinstance(secret, str) or len(secret) < 32
                or secret.lower() in {"change-me", "changeme", "secret"}
                or secret.lower().startswith("replace")):
            raise RuntimeError("Production startup requires SECRET_KEY with at least 32 characters.")
        redis_url = values.get("RATELIMIT_STORAGE_URL", os.getenv("RATELIMIT_STORAGE_URL", ""))
        parsed_redis = urlparse(redis_url)
        if (parsed_redis.scheme not in {"redis", "rediss"} or not parsed_redis.hostname
                or not parsed_redis.password or not re.fullmatch(r"[A-Za-z0-9]{24,}", parsed_redis.password)):
            raise RuntimeError("Production startup requires authenticated Redis in RATELIMIT_STORAGE_URL.")
        if parsed_redis.scheme == "redis" and parsed_redis.hostname not in {"redis", "localhost", "127.0.0.1"}:
            raise RuntimeError("Remote production Redis must use TLS via rediss://.")
        origins = values.get("ALLOWED_ORIGINS", _csv("ALLOWED_ORIGINS"))
        if not origins or any(
            "*" in origin or urlparse(origin).scheme != "https" or not urlparse(origin).netloc
            or urlparse(origin).path not in {"", "/"}
            or urlparse(origin).hostname in {"localhost", "127.0.0.1", "::1"}
            or str(urlparse(origin).hostname or "").endswith(".localhost")
            for origin in origins
        ):
            raise RuntimeError("Production startup requires explicit non-local ALLOWED_ORIGINS.")
        if values.get("RATE_LIMIT_BACKEND", "redis") == "memory":
            raise RuntimeError("Production cannot use an in-memory rate limiter.")
        if not values.get("TRUST_PROXY", os.getenv("TRUST_PROXY", "0") == "1"):
            raise RuntimeError("Production requires TRUST_PROXY=1 behind the configured TLS reverse proxy.")
        if not values.get("TRUSTED_HOSTS"):
            raise RuntimeError("Production requires an explicit TRUSTED_HOSTS allowlist.")
        if any("*" in host or "/" in host for host in values["TRUSTED_HOSTS"]):
            raise RuntimeError("Production TRUSTED_HOSTS entries must be exact hostnames.")
        if not values.get("ENABLE_HSTS", os.getenv("ENABLE_HSTS", "0") == "1"):
            raise RuntimeError("Production requires ENABLE_HSTS=1; the header is emitted only for verified HTTPS requests.")
        provider_url = values.get("NVIDIA_BASE_URL", os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"))
        parsed = urlparse(provider_url)
        if parsed.scheme != "https" or parsed.hostname != "integrate.api.nvidia.com":
            raise RuntimeError("Production NVIDIA_BASE_URL must use the approved HTTPS NVIDIA NIM endpoint.")


config_by_name = {"development": DevelopmentConfig, "production": ProductionConfig, "default": DevelopmentConfig}
config = config_by_name.get(os.getenv("FLASK_ENV", "development").lower(), DevelopmentConfig)
