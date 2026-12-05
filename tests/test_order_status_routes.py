import json
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, order_repo, restaurant_repository, delivery_repo
from app.schemas.order import Order, OrderStatus
from app.tokens import create_access_token

client = TestClient(app)

SAMS_RESTAURANT = "11111111-1111-4111-8111-111111111111"
SAMS_CAFE = "22222222-2222-4222-8222-222222222222"
ALEXS_RESTAURANT = "33333333-3333-4333-8333-333333333333"


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    customers = tmp_path / "customers.json"
    restaurants = tmp_path / "restaurants.json"
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    deliveries = tmp_path / "deliveries.json"
    for path in (customers, current, completed, deliveries):
        path.write_text("[]", encoding="utf-8")
    restaurants.write_text(json.dumps([
        {"id": SAMS_RESTAURANT, "name": "Pizza Place", "cuisine": "Italian", "items": [], "owner_id": 1}, 
        {"id": SAMS_CAFE, "name": "Sam's Cafe", "cuisine": "Cafe", "items": [], "owner_id": 1},
        {"id": ALEXS_RESTAURANT, "name": "Burger Barn", "cuisine": "American", "items": [], "owner_id": 2},
    ]), encoding="utf-8")

    monkeypatch.setattr(customer_repository, "filep", str(customers))
    monkeypatch.setattr(restaurant_repository, "filep", str(restaurants))
    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")

    customer_repository.create_customer("Sam Graham", "sam@gmail.com", "hash1", "755 Academy Way", role="restaurant")  # id 1, owns Pizza Place and Sam's Cafe
    customer_repository.create_customer("Alex Roy", "alex@gmail.com", "hash2", "12 Main Street", role="restaurant")    # id 2, own Burger Barn
    customer_repository.create_customer("Cal Customer", "cal@gmail.com", "hash3", "2 Test St")                       # id 3, plain customer
    customer_repository.create_customer("Dee Customer", "dee@gmail.com", "hash4", "4 Test St")                       # id 4, another customer


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def create_order(status=OrderStatus.processing, restaurant_id=SAMS_RESTAURANT, created_at=None, customer_id=3):
    order = order_repo.create_order(Order(
        id=0, customer_id=customer_id, restaurant_id=restaurant_id, items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc",
        created_at=created_at or datetime.now()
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


#list orders from owners restaurant
LIST_URL = "/order/restaurant"

def test_owner_only_sees_their_orders():
    # the completed order is newest, so it only comes first if the list is sorted
    active = create_order(restaurant_id=SAMS_CAFE, created_at=datetime(2026, 12, 1))                   # current file
    create_order(restaurant_id=ALEXS_RESTAURANT, created_at=datetime(2026, 12, 2))                     # not Sam's
    received = create_order(OrderStatus.received, SAMS_RESTAURANT, created_at=datetime(2026, 12, 3))   # completed file

    response = client.get(LIST_URL, headers=auth(1))

    assert response.status_code == 200
    assert [order["id"] for order in response.json()] == [received.id, active.id]


def test_list_needs_restaurant_role():
    assert client.get(LIST_URL).status_code == 401
    assert client.get(LIST_URL, headers=auth(3)).status_code == 403


def test_list_response_codes_are_documented():
    responses = app.openapi()["paths"][LIST_URL]["get"]["responses"]

    assert {"200", "401", "403"} <= set(responses)


def cancel_url(order_id):
    return f"/order/me/orders/{order_id}/cancel"


def test_customer_cancels_order_and_it_stays_in_history_and_details():
    order = create_order(OrderStatus.ready)

    response = client.post(cancel_url(order.id), headers=auth(3))

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert client.get("/order/customers/3/orders", headers=auth(3)).json()[0]["status"] == "cancelled"
    assert client.get(f"/order/customers/3/orders/{order.id}", headers=auth(3)).json()["status"] == "cancelled"


def test_rejected_cancel_leaves_orders_unchanged():
    order = create_order()
    received = create_order(OrderStatus.received)
    sams_own_order = create_order(customer_id=1)

    assert client.post(cancel_url(order.id)).status_code == 401                       # no token
    assert client.post(cancel_url(order.id), headers=auth(4)).status_code == 403      # another customer
    assert client.post(cancel_url(sams_own_order.id), headers=auth(1)).status_code == 403  # restaurant role, own order
    assert client.post(cancel_url(received.id), headers=auth(3)).status_code == 409   # already received

    assert order_repo.get_order_by_id(order.id).status == OrderStatus.processing
    assert order_repo.get_order_by_id(sams_own_order.id).status == OrderStatus.processing
    assert order_repo.get_order_by_id(received.id).status == OrderStatus.received