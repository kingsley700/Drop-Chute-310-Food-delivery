import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, order_repo, restaurant_repository
from app.schemas.order import Order, OrderStatus
from app.tokens import create_access_token

client = TestClient(app)

SAMS_RESTAURANT = "11111111-1111-4111-8111-111111111111"


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    customers = tmp_path / "customers.json"
    restaurants = tmp_path / "restaurants.json"
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    for path in (customers, current, completed):
        path.write_text("[]", encoding="utf-8")
    restaurants.write_text(
        json.dumps([{"id": SAMS_RESTAURANT, "name": "Pizza Place", "cuisine": "Italian", "items": [], "owner_id": 1}]),
        encoding="utf-8",
    )

    monkeypatch.setattr(customer_repository, "filep", str(customers))
    monkeypatch.setattr(restaurant_repository, "filep", str(restaurants))
    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")

    customer_repository.create_customer("Sam Graham", "sam@gmail.com", "hash1", "755 Academy Way", role="restaurant")  # id 1, owns Pizza Place
    customer_repository.create_customer("Alex Roy", "alex@gmail.com", "hash2", "12 Main Street", role="restaurant")    # id 2, other owner
    customer_repository.create_customer("Cal Customer", "cal@gmail.com", "hash3", "2 Test St")                       # id 3, plain customer


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def create_order(status=OrderStatus.processing):
    order = order_repo.create_order(Order(
        id=0, customer_id=3, restaurant_id=SAMS_RESTAURANT, items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc"
    ))
    if status != OrderStatus.processing:
        order.status = status
        order_repo.update_order(order)
    return order


def status_url(order_id):
    return f"/order/{order_id}/status"


def test_owner_moves_order_to_next_status():
    order = create_order(OrderStatus.in_progress)

    response = client.patch(status_url(order.id), json={"status": "ready"}, headers=auth(1))

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert order_repo.get_order_by_id(order.id).status == OrderStatus.ready


def test_owner_walks_order_from_processing_to_ready():
    order = create_order()

    for status in ("in_progress", "ready"):
        assert client.patch(status_url(order.id), json={"status": status}, headers=auth(1)).status_code == 200

    assert order_repo.get_order_by_id(order.id).status == OrderStatus.ready


@pytest.mark.parametrize("new_status", ["ready", "processing"])  # skipping a step, going backwards
def test_invalid_move_is_409(new_status):
    order = create_order()
    order_repo.update_order(order.model_copy(update={"status": OrderStatus.processing}))

    response = client.patch(status_url(order.id), json={"status": new_status}, headers=auth(1))

    assert response.status_code == 409
    assert order_repo.get_order_by_id(order.id).status == OrderStatus.processing


def test_missing_order_is_404():
    assert client.patch(status_url(999), json={"status": "ready"}, headers=auth(1)).status_code == 404


def test_needs_sign_in():
    order = create_order()

    assert client.patch(status_url(order.id), json={"status": "in_progress"}).status_code == 401


@pytest.mark.parametrize("customer_id", [2, 3])  # owner of a different restaurant, plain customer
def test_not_the_restaurant_owner_is_403(customer_id):
    order = create_order()

    response = client.patch(status_url(order.id), json={"status": "in_progress"}, headers=auth(customer_id))

    assert response.status_code == 403
    assert order_repo.get_order_by_id(order.id).status == OrderStatus.processing


def test_bad_body_is_422():
    order = create_order()

    assert client.patch(status_url(order.id), json={}, headers=auth(1)).status_code == 422
    assert client.patch(status_url(order.id), json={"status": "teleported"}, headers=auth(1)).status_code == 422


def test_response_codes_are_documented():
    responses = app.openapi()["paths"]["/order/{order_id}/status"]["patch"]["responses"]

    assert {"200", "401", "403", "404", "409", "422"} <= set(responses)
