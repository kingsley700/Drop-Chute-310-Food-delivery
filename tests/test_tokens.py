from datetime import datetime, timedelta, timezone
import jwt
import pytest
from app.exceptions import AuthenticationError
from app import tokens
from app.tokens import create_access_token, decode_token


def test_valid_token_verifies_to_the_customer_id():
    token = create_access_token(7)

    assert decode_token(token) == 7


def test_expired_token_is_rejected():
    payload = {
        "sub": "7",
        "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    token = jwt.encode(
        payload,
        tokens.SECRET_KEY,
        algorithm=tokens.ALGORITHM,
    )

    with pytest.raises(AuthenticationError):
        decode_token(token)


def test_tampered_token_is_rejected():
    token = create_access_token(7)
    header, payload, signature = token.split(".")
    if signature[0] == "A":
        bad_signature = "B" + signature[1:]
    else:
        bad_signature = "A" + signature[1:]

    with pytest.raises(AuthenticationError):
        decode_token(header + "." + payload + "." + bad_signature)