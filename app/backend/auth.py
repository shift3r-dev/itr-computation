"""Password hashing, JWT issuance and FastAPI authentication dependencies."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.backend.db import RefreshSession, User, get_db

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ISSUER = os.getenv("JWT_ISSUER", "itr-computation")
ACCESS_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))
REFRESH_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "30"))


def _secret() -> str:
    if JWT_SECRET:
        return JWT_SECRET
    if os.getenv("RENDER") or os.getenv("ENVIRONMENT") == "production":
        raise RuntimeError("JWT_SECRET must be configured in production.")
    return "development-only-change-me"


def hash_password(password: str) -> str:
    """Hash a password with scrypt and a random 128-bit salt."""

    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode(),
        salt=salt,
        n=2**15,
        r=8,
        p=1,
        dklen=32,
        maxmem=64 * 1024 * 1024,
    )
    return "scrypt$32768$8$1$" + base64.urlsafe_b64encode(salt + derived).decode()


def verify_password(password: str, encoded: str) -> bool:
    """Verify a password without timing-sensitive comparison."""

    try:
        algorithm, n, r, p, payload = encoded.split("$", 4)
        raw = base64.urlsafe_b64decode(payload.encode())
        salt, expected = raw[:16], raw[16:]
        actual = hashlib.scrypt(
            password.encode(),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=64 * 1024 * 1024,
        )
        return algorithm == "scrypt" and hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _encode(user: User, token_type: str, expires: timedelta, jti: str | None = None) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user.id,
        "email": user.email,
        "type": token_type,
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": now + expires,
        "jti": jti or str(uuid.uuid4()),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def issue_tokens(db: Session, user: User) -> tuple[str, str]:
    """Issue an access token and persist a revocable refresh session."""

    access = _encode(user, "access", timedelta(minutes=ACCESS_MINUTES))
    jti = str(uuid.uuid4())
    refresh = _encode(user, "refresh", timedelta(days=REFRESH_DAYS), jti)
    db.add(
        RefreshSession(
            user_id=user.id,
            token_hash=hashlib.sha256(refresh.encode()).hexdigest(),
            expires_at=datetime.now(UTC) + timedelta(days=REFRESH_DAYS),
        )
    )
    db.commit()
    return access, refresh


def decode_token(token: str, expected_type: str) -> dict:
    """Decode and validate issuer, expiry and token type."""

    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"], issuer=JWT_ISSUER)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token.") from exc
    if payload.get("type") != expected_type:
        raise HTTPException(status_code=401, detail="Incorrect authentication token type.")
    return payload


def _bearer(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    return header.split(" ", 1)[1].strip()


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Require an active authenticated user."""

    token = _bearer(request)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication is required.")
    payload = decode_token(token, "access")
    user = db.get(User, payload.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User account is unavailable.")
    return user


def optional_user(request: Request, db: Session) -> User | None:
    """Return the authenticated user when a valid bearer token is supplied."""

    token = _bearer(request)
    if not token:
        return None
    payload = decode_token(token, "access")
    return db.scalar(select(User).where(User.id == payload.get("sub"), User.is_active.is_(True)))
