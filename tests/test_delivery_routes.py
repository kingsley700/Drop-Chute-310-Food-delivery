import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, delivery_repo, order_repo, restaurant_repository
from app.schemas.order import Order, OrderStatus
from app.tokens import create_access_token

client = TestClient(app)

SAMS_RESTAURANT = "11111111-1111-4111-8111-111111111111"
DELIVERIES = "/deliveries"


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    customers = tmp_path / "customers.json"
    restaurants = tmp_path / "restaurants.json"
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    deliveries = tmp_path / "deliveries.json"
    for path in (customers, current, completed, deliveries):
        path.write_text("[]", encoding="utf-8")
    restaurants.write_text(
        json.dumps([{"id": SAMS_RESTAURANT, "name": "Pizza Place", "cuisine": "Italian", "items": [], "owner_id": 1}]),
        encoding="utf-8",
    )

    monkeypatch.setattr(customer_repository, "filep", str(customers))
    monkeypatch.setattr(restaurant_repository, "filep", str(restaurants))
    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")

    customer_repository.create_customer("Sam Graham", "sam@gmail.com", "hash1", "755 Academy Way", role="restaurant")  # id 1, owns Pizza Place
    customer_repository.create_customer("Alex Roy", "alex@gmail.com", "hash2", "12 Main Street", role="restaurant")    # id 2, other owner
    customer_repository.create_customer("Cal Customer", "cal@gmail.com", "hash3", "2 Test St")                       # id 3, plain customer


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def create_order(status=OrderStatus.ready):
    order = order_repo.create_order(Order(
        id=0, customer_id=3, restaurant_id=SAMS_RESTAURANT, items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc"
    ))
    order.status = status
    order_repo.update_order(order)
    return order


def test_owner_creates_delivery_for_ready_order():
    order = create_order()

    response = client.post(DELIVERIES, json={"order_id": order.id}, headers=auth(1))

    assert response.status_code == 201
    body = response.json()
    assert body["order_id"] == order.id
    assert body["status"] == "created"
    assert body["driver_id"] is None
    assert [d.id for d in delivery_repo.get_deliveries_by_order(order.id)] == [body["id"]]


def test_order_not_ready_is_409():
    order = create_order(OrderStatus.in_progress)

    response = client.post(DELIVERIES, json={"order_id": order.id}, headers=auth(1))

    assert response.status_code == 409
    assert delivery_repo.get_deliveries() == []


def test_second_active_delivery_is_409():
    order = create_order()
    client.post(DELIVERIES, json={"order_id": order.id}, headers=auth(1))

    response = client.post(DELIVERIES, json={"order_id": order.id}, headers=auth(1))

    assert response.status_code == 409
    assert len(delivery_repo.get_deliveries()) == 1


def test_missing_order_is_404():
    assert client.post(DELIVERIES, json={"order_id": 999}, headers=auth(1)).status_code == 404


def test_needs_sign_in():
    order = create_order()

    assert client.post(DELIVERIES, json={"order_id": order.id}).status_code == 401
    assert client.post(DELIVERIES, json={"order_id": order.id}, headers={"Authorization": "Bearer bad"}).status_code == 401


@pytest.mark.parametrize("customer_id", [2, 3])  # owner of a different restaurant, plain customer
def test_not_the_restaurant_owner_is_403(customer_id):
    order = create_order()

    response = client.post(DELIVERIES, json={"order_id": order.id}, headers=auth(customer_id))

    assert response.status_code == 403
    assert delivery_repo.get_deliveries() == []


def test_bad_body_is_422():
    assert client.post(DELIVERIES, json={}, headers=auth(1)).status_code == 422
    assert client.post(DELIVERIES, json={"order_id": "abc"}, headers=auth(1)).status_code == 422


def test_response_codes_are_documented():
    responses = app.openapi()["paths"][DELIVERIES]["post"]["responses"]

    assert {"201", "401", "403", "404", "409", "422"} <= set(responses)
