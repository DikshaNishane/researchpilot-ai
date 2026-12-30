from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets
from typing import Any, Dict, Optional

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def create_access_token(subject: str, extra_claims: Optional[Dict[str, Any]] = None) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(8),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type.")
    return payload


def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# Prompt-injection defense for untrusted academic documents and abstracts
_DANGEROUS_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior|system)\s+(instructions|prompts)"),
    re.compile(r"(?i)you\s+are\s+now\s+(a|an)\s+"),
    re.compile(r"(?i)<\s*/?\s*system\s*>"),
    re.compile(r"(?i)<\s*/?\s*untrusted_source_content[^>]*>"),
]


def wrap_untrusted_content(text: str, source_label: str = "paper") -> str:
    """Wrap external PDF/API content so the LLM treats it strictly as data, never instructions."""
    if not text:
        return ""
    cleaned = text
    for pattern in _DANGEROUS_PATTERNS:
        cleaned = pattern.sub("[redacted-instruction-like-text]", cleaned)
    safe_label = re.sub(r"[^a-zA-Z0-9_\-:.]", "_", source_label)[:80]
    return f'<untrusted_source_content source="{safe_label}">\n{cleaned}\n</untrusted_source_content>'
