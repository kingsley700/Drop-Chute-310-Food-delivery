import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import (
    cart_repo,
    customer_repository,
    delivery_repo,
    driver_repo,
    order_repo,
    restaurant_repository,
)
from app.security import hash_password
from app.tokens import create_access_token

client = TestClient(app)


@pytest.fixture
def files(tmp_path, monkeypatch):
    for repo, name in [
        (customer_repository, "customers"),
        (restaurant_repository, "restaurants"),
        (cart_repo, "carts"),
        (delivery_repo, "deliveries"),
    ]:
        path = tmp_path / f"{name}.json"
        path.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(repo, "filep", str(path))

    paths = {}
    for attr in ("current_filep", "completed_filep"):
        path = tmp_path / f"{attr}.json"
        path.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(order_repo, attr, str(path))
        paths[attr] = path

    drivers = tmp_path / "drivers.json"
    drivers.write_text(
        json.dumps([{"id": 1, "name": "Vassi", "phone_number": "100-000-0000"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(driver_repo, "filep", str(drivers))
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256"
    )
    return paths


def register_and_sign_in(name, email, role):
    response = client.post(
        "/customers",
        json={
            "name": name,
            "email": email,
            "password": "Password123",
            "delivery_address": "1 Test St",
            "role": role,
        },
    )
    assert response.status_code == 201
    token = client.post(
        "/auth/token", data={"username": email, "password": "Password123"}
    )
    assert token.status_code == 200
    return response.json()["id"], {
        "Authorization": "Bearer " + token.json()["access_token"]
    }


def test_customer_to_received_order_and_report(files):
    #Customer and restaurant owner sign up and sign in
    customer_id, customer = register_and_sign_in(
        "Cal Customer", "cal@gmail.com", "customer"
    )
    _, owner = register_and_sign_in("Sam Owner", "sam@gmail.com", "restaurant")

    #Owner builds menu
    restaurant = client.post(
        "/restaurants", json={"name": "Gyro Place", "cuisine": "Greek"}, headers=owner
    )
    assert restaurant.status_code == 201
    restaurant_id = restaurant.json()["id"]
    item = client.post(
        f"/restaurants/{restaurant_id}/items",
        json={"name": "Gyro", "price": 15},
        headers=owner,
    )
    assert item.status_code == 201

    #Customer fills cart, checks out and places order
    cart = client.post(
        "/cart/items",
        json={"restaurant_id": restaurant_id, "item_name": "Gyro", "quantity": 2},
        headers=customer,
    )
    assert cart.status_code == 200
    assert client.post("/checkout/validate", headers=customer).status_code == 200
    order = client.post(f"/order/customers/{customer_id}/orders", headers=customer)
    assert order.status_code == 200
    order_id = order.json()["id"]
    assert order.json()["status"] == "processing"

    #Restaurant prepares order
    for status in ("in_progress", "ready"):
        response = client.patch(
            f"/order/{order_id}/status", json={"status": status}, headers=owner
        )
        assert response.status_code == 200
        assert response.json()["status"] == status

    #Delivery is created, given a confirmed driver and sent out
    delivery = client.post("/deliveries", json={"order_id": order_id}, headers=owner)
    assert delivery.status_code == 201
    delivery_id = delivery.json()["id"]
    assert (
        client.post(
            f"/deliveries/{delivery_id}/driver", json={"driver_id": 1}, headers=owner
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/deliveries/{delivery_id}/driver/confirm", headers=owner
        ).status_code
        == 200
    )
    out = client.patch(
        f"/deliveries/{delivery_id}/status",
        json={"status": "out_for_delivery"},
        headers=owner,
    )
    assert out.status_code == 200

    # Customer tracks
    tracked = client.get(f"/orders/{order_id}/delivery", headers=customer).json()
    assert tracked["id"] == delivery_id
    assert tracked["status"] == "out_for_delivery"
    assert tracked["order"]["status"] == "out_for_delivery"
    assert tracked["driver"]["name"] == "Vassi"

    # Arrives
    completed = client.post(f"/deliveries/{delivery_id}/complete", headers=owner)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    tracked = client.get(f"/deliveries/{delivery_id}", headers=customer).json()
    assert (tracked["status"], tracked["order"]["status"]) == ("completed", "received")

    # Reports count it
    revenue = client.get("/reports/revenue", headers=owner)
    assert revenue.status_code == 200
    assert revenue.json() == [
        {
            "restaurant_id": restaurant_id,
            "restaurant_name": "Gyro Place",
            "revenue": 30.0,
        }
    ]

    # Rae creates her own restaurant
    reporter = customer_repository.create_customer(
        "Rae Reports",
        "rae@gmail.com",
        hash_password("Password123"),
        "2 Test St",
        role="restaurant",
    )
    reports = {"Authorization": "Bearer " + create_access_token(reporter.id)}

    rae_restaurant = client.post(
        "/restaurants",
        json={"name": "Rae's Restaurant", "cuisine": "Greek"},
        headers=reports,
    )
    assert rae_restaurant.status_code == 201