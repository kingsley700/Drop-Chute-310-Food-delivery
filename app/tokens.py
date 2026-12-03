from datetime import datetime, timedelta, timezone
import os

import jwt
from dotenv import load_dotenv
from jwt.exceptions import InvalidTokenError

from app.exceptions import AuthenticationError

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


def create_access_token(customer_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(customer_id),
        "exp": expire,
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> int:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        customer_id = payload.get("sub")

        if customer_id is None:
            raise AuthenticationError("Invalid token")

        return int(customer_id)

    except (InvalidTokenError, ValueError):
        raise AuthenticationError("Invalid or expired token")