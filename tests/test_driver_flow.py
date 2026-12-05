import json
import threading
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.exceptions import ConflictError
from app.main import app
from app.repositories import customer_repository, delivery_repo, order_repo, restaurant_repository
from app.schemas.order import Order, OrderStatus
from app.services import delivery_service
from app.tokens import create_access_token

client = TestClient(app)
RESTAURANT_ID = "11111111-1111-4111-8111-111111111111"
OWNER, OTHER_OWNER, CUSTOMER, DANA, MARCUS = 1, 2, 3, 4, 5


def auth(account_id):
    return {"Authorization": "Bearer " + create_access_token(account_id)}


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    for repo, attr, name in [
        (customer_repository, "filep", "customers"),
        (restaurant_repository, "filep", "restaurants"),
        (delivery_repo, "filep", "deliveries"),
        (order_repo, "current_filep", "current"),
        (order_repo, "completed_filep", "completed"),
    ]:
        path = tmp_path / f"{name}.json"
        path.write_text("[]")
        monkeypatch.setattr(repo, attr, str(path))
    (tmp_path / "restaurants.json").write_text(json.dumps([
        {"id": RESTAURANT_ID, "name": "Pizza Place", "cuisine": "Italian", "items": [], "owner_id": OWNER}
    ]))

    customer_repository.create_customer("Sam Owner", "sam@example.com", "x", "1 St", role="restaurant")
    customer_repository.create_customer("Alex Owner", "alex@example.com", "x", "2 St", role="restaurant")
    customer_repository.create_customer("Cal Customer", "cal@example.com", "x", "3 Home St")
    customer_repository.create_customer("Dana Driver", "dana@example.com", "x", "4 St", role="delivery")
    customer_repository.create_customer("Marcus Driver", "marcus@example.com", "x", "5 St", role="delivery")


def ready_order():
    order = order_repo.create_order(Order(
        id=0, customer_id=CUSTOMER, restaurant_id=UUID(RESTAURANT_ID), items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc",
        restaurant_name="Pizza Place", delivery_address="3 Home St",
    ))
    ready = order.model_copy(update={"status": OrderStatus.ready})
    order_repo.update_order(ready)
    return ready


def assign(order_id, account=OWNER):
    return client.post(f"/orders/{order_id}/delivery/driver", headers=auth(account))


def send_out(delivery_id):
    return client.patch(f"/deliveries/{delivery_id}/status", json={"status": "out_for_delivery"}, headers=auth(OWNER))


def current(driver_id):
    return client.get("/deliveries/me/current", headers=auth(driver_id))


def order_status(order_id):
    return order_repo.get_order_by_id(order_id).status


# Restaurant assigns a driver
def test_assign_picks_first_available_driver_and_confirms(setup):
    order = ready_order()

    response = assign(order.id)

    assert response.status_code == 200
    body = response.json()
    assert body["driver"] == {"id": DANA, "name": "Dana Driver"}
    assert (body["status"], body["driver_confirmed"]) == ("driver_confirmed", True)
    assert order_status(order.id) == OrderStatus.ready


def test_busy_driver_is_skipped(setup):
    assign(ready_order().id)

    assert assign(ready_order().id).json()["driver"]["id"] == MARCUS


def test_deactivated_driver_is_skipped(setup):
    customer_repository.deactivate_customer(DANA)

    assert assign(ready_order().id).json()["driver"]["id"] == MARCUS


def test_no_available_driver_leaves_no_delivery(setup):
    assign(ready_order().id)
    assign(ready_order().id)
    order = ready_order()

    response = assign(order.id)

    assert response.status_code == 409
    assert "No drivers" in response.json()["detail"]
    assert delivery_repo.get_deliveries_by_order(order.id) == []


def test_driver_is_available_again_after_delivering(setup):
    first = assign(ready_order().id).json()
    assign(ready_order().id)
    send_out(first["id"])
    client.post(f"/deliveries/{first['id']}/complete", headers=auth(DANA))

    assert assign(ready_order().id).json()["driver"]["id"] == DANA


def test_order_must_be_ready(setup):
    order = ready_order()
    order_repo.update_order(order.model_copy(update={"status": OrderStatus.in_progress}))

    response = assign(order.id)

    assert response.status_code == 409
    assert delivery_repo.get_deliveries_by_order(order.id) == []


def test_order_with_a_driver_cannot_get_another(setup):
    order = ready_order()
    assign(order.id)

    assert assign(order.id).status_code == 409


def test_assign_uses_an_existing_delivery_without_a_driver(setup):
    order = ready_order()
    delivery = delivery_service.create_delivery(order.id)

    body = assign(order.id).json()

    assert body["id"] == delivery.id
    assert len(delivery_repo.get_deliveries_by_order(order.id)) == 1


@pytest.mark.parametrize("account, code", [(OTHER_OWNER, 403), (CUSTOMER, 403), (DANA, 403)])
def test_only_the_owner_can_assign(setup, account, code):
    order = ready_order()

    assert assign(order.id, account).status_code == code
    assert delivery_repo.get_deliveries_by_order(order.id) == []


def test_assign_missing_order_and_not_signed_in(setup):
    assert assign(999).status_code == 404
    assert client.post(f"/orders/{ready_order().id}/delivery/driver").status_code == 401


def test_manual_assign_of_busy_driver_is_rejected(setup):
    assign(ready_order().id)
    order = ready_order()
    delivery = delivery_service.create_delivery(order.id)

    response = client.post(f"/deliveries/{delivery.id}/driver", json={"driver_id": DANA}, headers=auth(OWNER))

    assert response.status_code == 409
    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_two_assigns_at_once_never_share_a_driver(setup, monkeypatch):
    customer_repository.deactivate_customer(MARCUS)  # only Dana is left
    orders = [ready_order(), ready_order()]
    real_assign = delivery_service.assign_driver

    def slow_assign(delivery_id, driver_id):
        threading.Event().wait(0.2)  # without the lock, both picks see Dana as free during this wait
        return real_assign(delivery_id, driver_id)

    monkeypatch.setattr(delivery_service, "assign_driver", slow_assign)
    results = []

    def run(order_id):
        try:
            results.append(delivery_service.assign_first_available_driver(order_id))
        except ConflictError as error:
            results.append(error)

    threads = [threading.Thread(target=run, args=(order.id,)) for order in orders]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sum(isinstance(result, ConflictError) for result in results) == 1
    assert [d.driver_id for d in delivery_repo.get_deliveries() if d.driver_id is not None] == [DANA]


# Restaurant sends the order out
def test_order_cannot_go_out_without_a_driver(setup):
    order = ready_order()

    response = client.patch(f"/order/{order.id}/status", json={"status": "out_for_delivery"}, headers=auth(OWNER))

    assert response.status_code == 409
    assert order_status(order.id) == OrderStatus.ready
    assert delivery_repo.get_deliveries_by_order(order.id) == []


def test_owner_sends_order_out_for_delivery(setup):
    order = ready_order()
    delivery = assign(order.id).json()

    response = send_out(delivery["id"])

    assert response.status_code == 200
    assert order_status(order.id) == OrderStatus.out_for_delivery


# Driver page
def test_driver_with_no_delivery_gets_null(setup):
    response = current(DANA)

    assert response.status_code == 200
    assert response.json() is None


def test_driver_sees_their_current_order(setup):
    order = ready_order()
    delivery = assign(order.id).json()

    body = current(DANA).json()

    assert body["id"] == delivery["id"]
    assert body["status"] == "driver_confirmed"
    assert body["order"]["id"] == order.id
    assert body["order"]["delivery_address"] == "3 Home St"
    assert body["order"]["restaurant_name"] == "Pizza Place"
    assert current(MARCUS).json() is None


@pytest.mark.parametrize("account", [OWNER, CUSTOMER])
def test_driver_page_needs_delivery_role(setup, account):
    assert current(account).status_code == 403
    assert client.get("/deliveries/me/current").status_code == 401


def test_driver_marks_order_received(setup):
    order = ready_order()
    delivery = assign(order.id).json()
    send_out(delivery["id"])

    response = client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(DANA))

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert order_status(order.id) == OrderStatus.received
    assert current(DANA).json() is None


def test_driver_cannot_deliver_before_it_is_sent_out(setup):
    order = ready_order()
    delivery = assign(order.id).json()

    response = client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(DANA))

    assert response.status_code == 409
    assert order_status(order.id) == OrderStatus.ready


def test_driver_cannot_complete_someone_elses_delivery(setup):
    order = ready_order()
    delivery = assign(order.id).json()
    send_out(delivery["id"])

    assert client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(MARCUS)).status_code == 403
    assert client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(CUSTOMER)).status_code == 403
    assert order_status(order.id) == OrderStatus.out_for_delivery


def test_owner_can_still_complete(setup):
    order = ready_order()
    delivery = assign(order.id).json()
    send_out(delivery["id"])

    assert client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(OWNER)).status_code == 200


# Customer tracks the driver
def test_customer_sees_no_driver_before_one_is_assigned(setup):
    order = ready_order()

    details = client.get(f"/order/customers/{CUSTOMER}/orders/{order.id}", headers=auth(CUSTOMER)).json()

    assert details["delivery"] is None


def test_customer_sees_driver_id_and_name(setup):
    order = ready_order()
    delivery = assign(order.id).json()

    details = client.get(f"/order/customers/{CUSTOMER}/orders/{order.id}", headers=auth(CUSTOMER)).json()
    history = client.get(f"/order/customers/{CUSTOMER}/orders", headers=auth(CUSTOMER)).json()

    expected = {"id": delivery["id"], "status": "driver_confirmed", "driver": {"id": DANA, "name": "Dana Driver"}}
    assert details["delivery"] == expected
    assert history[0]["delivery"] == expected


def test_customer_still_sees_driver_after_delivery(setup):
    order = ready_order()
    delivery = assign(order.id).json()
    send_out(delivery["id"])
    client.post(f"/deliveries/{delivery['id']}/complete", headers=auth(DANA))

    details = client.get(f"/order/customers/{CUSTOMER}/orders/{order.id}", headers=auth(CUSTOMER)).json()

    assert details["status"] == "received"
    assert details["delivery"]["driver"] == {"id": DANA, "name": "Dana Driver"}


def test_cancelled_delivery_hides_driver(setup):
    order = ready_order()
    assign(order.id)
    client.post(f"/order/me/orders/{order.id}/cancel", headers=auth(CUSTOMER))

    details = client.get(f"/order/customers/{CUSTOMER}/orders/{order.id}", headers=auth(CUSTOMER)).json()

    assert details["status"] == "cancelled"
    assert details["delivery"] is None
    assert current(DANA).json() is None


def test_restaurant_order_list_includes_delivery(setup):
    waiting = ready_order()
    assigned = ready_order()
    delivery = assign(assigned.id).json()

    orders = {o["id"]: o for o in client.get("/order/restaurant", headers=auth(OWNER)).json()}

    assert orders[waiting.id]["delivery"] is None
    assert orders[assigned.id]["delivery"]["id"] == delivery["id"]
    assert orders[assigned.id]["delivery"]["driver"]["name"] == "Dana Driver"


# API documentation
@pytest.mark.parametrize("method, url, codes", [
    ("post", "/orders/{order_id}/delivery/driver", {"200", "401", "403", "404", "409", "422"}),
    ("get", "/deliveries/me/current", {"200", "401", "403"}),
    ("post", "/deliveries/{delivery_id}/complete", {"200", "401", "403", "404", "409"}),
])
def test_driver_response_codes_are_documented(method, url, codes):
    assert codes <= set(app.openapi()["paths"][url][method]["responses"])
