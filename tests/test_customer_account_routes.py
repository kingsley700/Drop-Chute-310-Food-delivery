import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
import jwt

from app.main import app
from app.repositories import customer_repository, delivery_repo
from app.schemas.delivery import Delivery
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

# Drivers use the same account page
@pytest.fixture
def driver(tmp_path, monkeypatch):
    monkeypatch.setattr(delivery_repo, "filep", str(tmp_path / "deliveries.json"))
    (tmp_path / "deliveries.json").write_text("[]", encoding="utf-8")
    return customer_repository.create_customer("Dana Driver", "dana@gmail.com", "hash3", "4 Depot St", role="delivery")


def test_driver_can_view_and_edit_own_account(driver):
    assert client.get("/customers/me", headers=auth(driver.id)).json()["name"] == "Dana Driver"

    response = client.patch("/customers/me", json={"delivery_address": "8 New St"}, headers=auth(driver.id))

    assert response.status_code == 200
    assert response.json()["delivery_address"] == "8 New St"


def test_driver_can_deactivate_when_not_delivering(driver):
    assert client.post("/customers/me/deactivate", headers=auth(driver.id)).status_code == 204
    assert customer_repository.get_customer_by_id(driver.id).is_active is False


def test_driver_cannot_deactivate_during_a_delivery(driver):
    delivery = delivery_repo.create_delivery(Delivery(id=0, order_id=1, driver_id=driver.id, status="out_for_delivery"))

    response = client.post("/customers/me/deactivate", headers=auth(driver.id))

    assert response.status_code == 409
    assert customer_repository.get_customer_by_id(driver.id).is_active is True
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id == driver.id


def test_restaurant_account_cannot_use_customer_account_routes():
    owner = customer_repository.create_customer("Ron Owner", "ron@gmail.com", "hash4", "5 St", role="restaurant")

    assert client.get("/customers/me", headers=auth(owner.id)).status_code == 403
    assert client.patch("/customers/me", json={"delivery_address": "x"}, headers=auth(owner.id)).status_code == 403
    assert client.post("/customers/me/deactivate", headers=auth(owner.id)).status_code == 403
