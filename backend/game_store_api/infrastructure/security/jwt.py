from datetime import datetime, timedelta, timezone

import jwt

from game_store_api.config import Config


def create_access_token(subject: str, role: str = "user") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)


def decode_claims(token: str) -> dict | None:
    """Return the token's claims, or None if it's missing/invalid/expired."""
    try:
        return jwt.decode(
            token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None


def decode_subject(token: str) -> str | None:
    """Return the token's subject, or None if the token is missing/invalid/expired."""
    claims = decode_claims(token)
    return claims.get("sub") if claims else None
