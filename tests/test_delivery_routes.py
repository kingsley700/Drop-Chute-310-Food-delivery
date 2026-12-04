import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, delivery_repo, driver_repo, order_repo, restaurant_repository
from app.schemas.delivery import DeliveryStatus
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
    drivers = tmp_path / "drivers.json"
    drivers.write_text(json.dumps([
        {"id": 1, "name": "Vassi", "phone_number": "100-000-0000"},
        {"id": 2, "name": "Teppei", "phone_number": "999-999-9999"},
    ]), encoding="utf-8")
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
    monkeypatch.setattr(driver_repo, "filep", str(drivers))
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



# ---- assigning and confirming a driver ----

def create_delivery(status=DeliveryStatus.created):
    """creates a delivery for a ready order of Sam's restaurant, then sets its status for the test"""
    body = client.post(DELIVERIES, json={"order_id": create_order().id}, headers=auth(1)).json()
    delivery = delivery_repo.get_delivery_by_id(body["id"])
    if status != DeliveryStatus.created:
        delivery = delivery_repo.update_delivery(delivery.model_copy(update={"status": status}))
    return delivery


def driver_url(delivery_id):
    return f"{DELIVERIES}/{delivery_id}/driver"


def confirm_url(delivery_id):
    return f"{DELIVERIES}/{delivery_id}/driver/confirm"


def test_owner_assigns_driver():
    delivery = create_delivery()

    response = client.post(driver_url(delivery.id), json={"driver_id": 2}, headers=auth(1))

    assert response.status_code == 200
    body = response.json()
    assert body["driver_id"] == 2
    assert body["driver_confirmed"] is False
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id == 2


def test_assign_unknown_driver_is_404():
    delivery = create_delivery()

    response = client.post(driver_url(delivery.id), json={"driver_id": 999}, headers=auth(1))

    assert response.status_code == 404
    assert response.json()["detail"] == "Driver not found"
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_assign_to_unknown_delivery_is_404():
    response = client.post(driver_url(999), json={"driver_id": 1}, headers=auth(1))

    assert response.status_code == 404
    assert response.json()["detail"] == "Delivery not found"


def test_assign_to_completed_delivery_is_409():
    delivery = create_delivery(DeliveryStatus.completed)

    response = client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))

    assert response.status_code == 409
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_owner_confirms_assigned_driver():
    delivery = create_delivery()
    client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))

    response = client.post(confirm_url(delivery.id), headers=auth(1))

    assert response.status_code == 200
    assert response.json()["driver_id"] == 1
    assert response.json()["driver_confirmed"] is True
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_confirmed is True


def test_confirm_without_driver_is_409():
    delivery = create_delivery()

    assert client.post(confirm_url(delivery.id), headers=auth(1)).status_code == 409


def test_confirm_after_delivery_started_is_409():
    delivery = create_delivery()
    client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))
    delivery_repo.update_delivery(delivery_repo.get_delivery_by_id(delivery.id).model_copy(update={"status": DeliveryStatus.out_for_delivery}))

    assert client.post(confirm_url(delivery.id), headers=auth(1)).status_code == 409
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_confirmed is False


def test_confirm_unknown_delivery_is_404():
    assert client.post(confirm_url(999), headers=auth(1)).status_code == 404


def test_driver_routes_need_sign_in():
    delivery = create_delivery()

    assert client.post(driver_url(delivery.id), json={"driver_id": 1}).status_code == 401
    assert client.post(confirm_url(delivery.id)).status_code == 401


@pytest.mark.parametrize("customer_id", [2, 3])  # owner of a different restaurant, plain customer
def test_driver_routes_not_the_owner_is_403(customer_id):
    delivery = create_delivery()
    client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))

    assert client.post(driver_url(delivery.id), json={"driver_id": 2}, headers=auth(customer_id)).status_code == 403
    assert client.post(confirm_url(delivery.id), headers=auth(customer_id)).status_code == 403

    saved = delivery_repo.get_delivery_by_id(delivery.id)
    assert (saved.driver_id, saved.driver_confirmed) == (1, False)


def test_assign_bad_body_is_422():
    delivery = create_delivery()

    assert client.post(driver_url(delivery.id), json={}, headers=auth(1)).status_code == 422
    assert client.post(driver_url(delivery.id), json={"driver_id": "abc"}, headers=auth(1)).status_code == 422
    assert client.post(driver_url("abc"), json={"driver_id": 1}, headers=auth(1)).status_code == 422


def test_driver_response_codes_are_documented():
    paths = app.openapi()["paths"]

    assert {"200", "401", "403", "404", "409", "422"} <= set(paths[DELIVERIES + "/{delivery_id}/driver"]["post"]["responses"])
    assert {"200", "401", "403", "404", "409", "422"} <= set(paths[DELIVERIES + "/{delivery_id}/driver/confirm"]["post"]["responses"])


# ---- tracking a delivery ----

def delivery_url(delivery_id):
    return f"{DELIVERIES}/{delivery_id}"


def order_delivery_url(order_id):
    return f"/orders/{order_id}/delivery"


def status_url(delivery_id):
    return f"{DELIVERIES}/{delivery_id}/status"


def complete_url(delivery_id):
    return f"{DELIVERIES}/{delivery_id}/complete"


def confirmed_delivery():
    delivery = create_delivery()
    client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))
    client.post(confirm_url(delivery.id), headers=auth(1))
    return delivery


@pytest.mark.parametrize("customer_id", [1, 3])  # restaurant owner, the order's customer
def test_delivery_can_be_tracked_by_id_and_by_order(customer_id):
    delivery = confirmed_delivery()

    by_id = client.get(delivery_url(delivery.id), headers=auth(customer_id))
    by_order = client.get(order_delivery_url(delivery.order_id), headers=auth(customer_id))

    assert by_id.status_code == by_order.status_code == 200
    assert by_id.json() == by_order.json()
    body = by_id.json()
    assert body["id"] == delivery.id
    assert body["status"] == "driver_confirmed"
    assert body["order"]["id"] == delivery.order_id
    assert body["order"]["status"] == "ready"
    assert body["driver"] == {"id": 1, "name": "Vassi", "phone_number": "100-000-0000"}


def test_tracking_before_driver_is_assigned_has_no_driver():
    delivery = create_delivery()

    body = client.get(delivery_url(delivery.id), headers=auth(3)).json()

    assert (body["status"], body["driver"]) == ("created", None)


def test_tracking_unknown_delivery_is_404():
    assert client.get(delivery_url(999), headers=auth(1)).status_code == 404


def test_tracking_order_that_does_not_exist_or_has_no_delivery_is_404():
    order = create_order()

    assert client.get(order_delivery_url(999), headers=auth(1)).status_code == 404
    response = client.get(order_delivery_url(order.id), headers=auth(1))
    assert response.status_code == 404
    assert response.json()["detail"] == "Delivery not found"


def test_tracking_needs_sign_in():
    delivery = create_delivery()

    assert client.get(delivery_url(delivery.id)).status_code == 401
    assert client.get(order_delivery_url(delivery.order_id)).status_code == 401


def test_only_the_customer_and_restaurant_owner_can_track():
    delivery = create_delivery()
    stranger = customer_repository.create_customer("Dee Other", "dee@gmail.com", "hash4", "9 Elm St")

    for customer_id in (2, stranger.id):  # owner of a different restaurant, another customer
        assert client.get(delivery_url(delivery.id), headers=auth(customer_id)).status_code == 403
        assert client.get(order_delivery_url(delivery.order_id), headers=auth(customer_id)).status_code == 403


# ---- moving a delivery along ----

def test_owner_moves_confirmed_delivery_out_for_delivery():
    delivery = confirmed_delivery()

    response = client.patch(status_url(delivery.id), json={"status": "out_for_delivery"}, headers=auth(1))

    assert response.status_code == 200
    assert response.json()["status"] == "out_for_delivery"
    assert order_repo.get_order_by_id(delivery.order_id).status == OrderStatus.out_for_delivery


def test_out_for_delivery_without_confirmed_driver_is_409():
    delivery = create_delivery()
    client.post(driver_url(delivery.id), json={"driver_id": 1}, headers=auth(1))

    response = client.patch(status_url(delivery.id), json={"status": "out_for_delivery"}, headers=auth(1))

    assert response.status_code == 409
    assert delivery_repo.get_delivery_by_id(delivery.id).status == DeliveryStatus.driver_assigned
    assert order_repo.get_order_by_id(delivery.order_id).status == OrderStatus.ready


@pytest.mark.parametrize("status", ["created", "driver_assigned", "completed"])
def test_skipping_or_going_backwards_is_409(status):
    delivery = confirmed_delivery()

    assert client.patch(status_url(delivery.id), json={"status": status}, headers=auth(1)).status_code == 409
    assert delivery_repo.get_delivery_by_id(delivery.id).status == DeliveryStatus.driver_confirmed


def test_unknown_step_is_422():
    delivery = confirmed_delivery()

    assert client.patch(status_url(delivery.id), json={"status": "lost"}, headers=auth(1)).status_code == 422
    assert client.patch(status_url(delivery.id), json={}, headers=auth(1)).status_code == 422


def test_order_route_cannot_go_around_the_delivery():
    delivery = confirmed_delivery()

    response = client.patch(f"/order/{delivery.order_id}/status", json={"status": "out_for_delivery"}, headers=auth(1))

    assert response.status_code == 409
    assert order_repo.get_order_by_id(delivery.order_id).status == OrderStatus.ready


def test_owner_completes_delivery_and_order_is_received():
    delivery = confirmed_delivery()
    client.patch(status_url(delivery.id), json={"status": "out_for_delivery"}, headers=auth(1))

    response = client.post(complete_url(delivery.id), headers=auth(1))

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    order = client.get(order_delivery_url(delivery.order_id), headers=auth(3)).json()["order"]
    assert order["status"] == "received"


def test_completing_before_out_for_delivery_is_409():
    delivery = confirmed_delivery()

    assert client.post(complete_url(delivery.id), headers=auth(1)).status_code == 409
    assert order_repo.get_order_by_id(delivery.order_id).status == OrderStatus.ready


def test_progress_routes_unknown_delivery_is_404():
    assert client.patch(status_url(999), json={"status": "out_for_delivery"}, headers=auth(1)).status_code == 404
    assert client.post(complete_url(999), headers=auth(1)).status_code == 404


def test_progress_routes_need_sign_in():
    delivery = confirmed_delivery()

    assert client.patch(status_url(delivery.id), json={"status": "out_for_delivery"}).status_code == 401
    assert client.post(complete_url(delivery.id)).status_code == 401


@pytest.mark.parametrize("customer_id", [2, 3])  # owner of a different restaurant, the order's customer
def test_progress_routes_not_the_owner_is_403(customer_id):
    delivery = confirmed_delivery()

    assert client.patch(status_url(delivery.id), json={"status": "out_for_delivery"}, headers=auth(customer_id)).status_code == 403
    assert client.post(complete_url(delivery.id), headers=auth(customer_id)).status_code == 403
    assert delivery_repo.get_delivery_by_id(delivery.id).status == DeliveryStatus.driver_confirmed


def test_tracking_and_progress_response_codes_are_documented():
    paths = app.openapi()["paths"]

    assert {"200", "401", "403", "404", "422"} <= set(paths[DELIVERIES + "/{delivery_id}"]["get"]["responses"])
    assert {"200", "401", "403", "404", "422"} <= set(paths["/orders/{order_id}/delivery"]["get"]["responses"])
    assert {"200", "401", "403", "404", "409", "422"} <= set(paths[DELIVERIES + "/{delivery_id}/status"]["patch"]["responses"])
    assert {"200", "401", "403", "404", "409", "422"} <= set(paths[DELIVERIES + "/{delivery_id}/complete"]["post"]["responses"])
