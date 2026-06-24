from datetime import datetime, timedelta, timezone

import jwt

from game_store_api.config import Config


def create_access_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)


def decode_subject(token: str) -> str | None:
    """Return the token's subject, or None if the token is missing/invalid/expired."""
    try:
        payload = jwt.decode(
            token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None
    return payload.get("sub")
