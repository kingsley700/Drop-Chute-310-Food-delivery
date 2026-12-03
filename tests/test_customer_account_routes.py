import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
import jwt

from app.main import app
from app.repositories import customer_repository
from app.tokens import create_access_token, SECRET_KEY, ALGORITHM

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    path = tmp_path / "customers.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(customer_repository, "filep", str(path))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")
    customer_repository.create_customer("Sam Graham", "sam@gmail.com", "hash1", "755 Academy Way")
    customer_repository.create_customer("Alex Roy", "alex@gmail.com", "hash2", "12 Main Street")


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def test_view_own_account():
    response = client.get("/customers/me", headers=auth(1))

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Sam Graham",
        "email": "sam@gmail.com",
        "delivery_address": "755 Academy Way",
    }


def test_update_own_delivery_address():
    response = client.patch("/customers/me", json={"delivery_address": "99 New Road"}, headers=auth(1))

    assert response.status_code == 200
    assert response.json()["delivery_address"] == "99 New Road"
    assert client.get("/customers/me", headers=auth(1)).json()["delivery_address"] == "99 New Road"


def test_nonexistent_account_returns_401():
    response = client.get("/customers/me", headers=auth(999))

    assert response.status_code == 401


def test_deactivate_own_account_keeps_the_record():
    response = client.post("/customers/me/deactivate", headers=auth(1))

    assert response.status_code == 204
    records = customer_repository._read_data()
    assert len(records) == 2
    assert records[0]["is_active"] is False
    assert records[0]["email"] == "sam@gmail.com"


def test_deactivated_customer_token_stops_working():
    token = auth(1)
    client.post("/customers/me/deactivate", headers=token)

    assert client.get("/customers/me", headers=token).status_code == 401


def test_deactivate_nonexistent_account_returns_401():
    response = client.post("/customers/me/deactivate", headers=auth(999))

    assert response.status_code == 401

# I did all of these without ANY AI yippee

def test_missing_token_returns_401():
    assert client.get("/customers/me").status_code==401
    assert client.patch("/customers/me", json={"delivery_address": "99 New Road"}).status_code==401
    assert client.post("/customers/me/deactivate").status_code==401


def test_invalid_token_returns_401():
    headers={"Authorization": "Bearer invalid token"}
    assert client.get("/customers/me", headers=headers).status_code==401
    assert client.patch("/customers/me", json={"delivery_address": "99 New Road"}, headers=headers).status_code==401
    assert client.post("/customers/me/deactivate", headers=headers).status_code==401   


def test_expired_token_returns401():
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    headers={"Authorization": "Bearer "+token}
    assert client.get("/customers/me", headers=headers).status_code==401
    assert client.patch("/customers/me", json={"delivery_address": "99 New Road"}, headers=headers).status_code==401
    assert client.post("/customers/me/deactivate", headers=headers).status_code==401