import json
import threading
import time
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import order_repo, cart_repo, customer_repository, restaurant_repository
from app.services import cart_service, order_service, restaurant_services
from app.exceptions import BadRequestError
from app.tokens import create_access_token


client = TestClient(app)


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def orders_url(customer_id, order_id=None):
    url = f"/order/customers/{customer_id}/orders"
    return url if order_id is None else f"{url}/{order_id}"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    files = {}
    for name in ("customers", "restaurants", "orders", "completed", "carts"):
        files[name] = tmp_path / f"{name}.json"
        files[name].write_text("[]")

    monkeypatch.setattr(customer_repository, "filep", str(files["customers"]))
    monkeypatch.setattr(restaurant_repository, "filep", str(files["restaurants"]))
    monkeypatch.setattr(order_repo, "current_filep", str(files["orders"]))
    monkeypatch.setattr(order_repo, "completed_filep", str(files["completed"]))
    monkeypatch.setattr(cart_repo, "filep", str(files["carts"]))

    restaurant = restaurant_repository.create_restaurant({"name": "Burger Place", "cuisine": "Fast Food", "items": [
        {"name": "Burger", "price": 10.0, "available": True},
        {"name": "Fries", "price": 3.25, "available": True},
    ]})
    alice = customer_repository.create_customer("Alice", "alice@example.com", "x", "1 Alice St")
    bob = customer_repository.create_customer("Bob", "bob@example.com", "x", "2 Bob St")

    return SimpleSetup(alice, bob, UUID(restaurant["id"]), files)


class SimpleSetup:
    def __init__(self, alice, bob, restaurant_id, files):
        self.alice = alice
        self.bob = bob
        self.restaurant_id = restaurant_id
        self.files = files

    def fill_cart(self, customer):
        cart_service.add_item_to_cart(customer.id, self.restaurant_id, "Burger", 2)
        return cart_service.add_item_to_cart(customer.id, self.restaurant_id, "Fries", 1)

    def saved_orders(self):
        return json.loads(self.files["orders"].read_text())


# Creating an order
def test_checkout_creates_one_saved_processing_order(setup):
    setup.fill_cart(setup.alice)

    response = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id))

    assert response.status_code == 200
    order = response.json()
    assert order["id"] >= 1
    assert UUID(order["transaction_id"])
    assert order["status"] == "processing"
    assert order["customer_id"] == setup.alice.id
    saved = setup.saved_orders()
    assert len(saved) == 1
    assert saved[0]["id"] == order["id"]
    assert saved[0]["transaction_id"] == order["transaction_id"]


def test_each_order_gets_its_own_id_and_transaction_id(setup):
    setup.fill_cart(setup.alice)
    first = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json()
    setup.fill_cart(setup.alice)
    second = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json()

    assert first["id"] != second["id"]
    assert first["transaction_id"] != second["transaction_id"]


def test_created_order_can_be_retrieved_by_id_and_in_history(setup):
    setup.fill_cart(setup.alice)
    created = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json()

    details = client.get(orders_url(setup.alice.id, created["id"]), headers=auth(setup.alice.id))
    history = client.get(orders_url(setup.alice.id), headers=auth(setup.alice.id))

    assert details.status_code == 200
    assert details.json() == {**created, "delivery": None}
    assert history.json() == [{**created, "delivery": None}]


# Snapshot
def test_order_keeps_full_snapshot_of_checkout(setup):
    setup.fill_cart(setup.alice)

    order = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json()

    assert [(i["name"], i["price"], i["quantity"]) for i in order["items"]] == [("Burger", 10.0, 2), ("Fries", 3.25, 1)]
    assert (order["subtotal"], order["tax"], order["total"]) == (23.25, 2.79, 26.04)
    assert order["restaurant_name"] == "Burger Place"
    assert order["delivery_address"] == "1 Alice St"
    assert order["created_at"]


def test_price_change_after_checkout_uses_current_price_then_never_changes(setup):
    setup.fill_cart(setup.alice)
    client.post("/checkout/validate", headers=auth(setup.alice.id))

    # price goes up between reviewing checkout and placing the order
    restaurant_services.update_restaurant_item(setup.restaurant_id, "Burger", price=12.0)
    order = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json()
    assert order["items"][0]["price"] == 12.0
    assert order["subtotal"] == 27.25

    # later changes to the menu, restaurant and address leave the saved order alone
    restaurant_services.update_restaurant_item(setup.restaurant_id, "Burger", price=99.0)
    restaurant_services.update_restaurant(setup.restaurant_id, name="Renamed")
    customer_repository.update_customer_address(setup.alice.id, "9 New St")

    assert client.get(orders_url(setup.alice.id, order["id"]), headers=auth(setup.alice.id)).json() == {**order, "delivery": None}


# Cart clearing and failed saves
def test_cart_is_cleared_only_after_order_is_saved(setup, monkeypatch):
    setup.fill_cart(setup.alice)
    real_clear = cart_service.clear_cart
    orders_saved_when_cleared = []

    def clear_and_record(customer_id):
        orders_saved_when_cleared.append(len(setup.saved_orders()))
        return real_clear(customer_id)

    monkeypatch.setattr(cart_service, "clear_cart", clear_and_record)
    order_service.create_order(setup.alice.id)

    assert orders_saved_when_cleared == [1]
    assert cart_service.get_cart(setup.alice.id).items == []


def test_failed_save_leaves_cart_and_orders_unchanged(setup, monkeypatch):
    # an earlier order is already saved
    setup.fill_cart(setup.alice)
    order_service.create_order(setup.alice.id)
    orders_before = setup.files["orders"].read_text()
    cart_before = setup.fill_cart(setup.alice)

    # the write dies half way through the file
    def broken_dump(data, file, **kwargs):
        file.write('[{"id": ')
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(order_repo.json, "dump", broken_dump)
        with pytest.raises(OSError):
            order_service.create_order(setup.alice.id)

    assert setup.files["orders"].read_text() == orders_before
    assert not (setup.files["orders"].parent / "orders.json.tmp").exists()
    assert cart_service.get_cart(setup.alice.id) == cart_before


def test_failed_cart_clear_removes_the_new_order(setup, monkeypatch):
    cart_before = setup.fill_cart(setup.alice)
    monkeypatch.setattr(cart_service, "clear_cart", lambda id: (_ for _ in ()).throw(OSError("disk full")))

    with pytest.raises(OSError):
        order_service.create_order(setup.alice.id)

    assert setup.saved_orders() == []
    assert cart_service.get_cart(setup.alice.id) == cart_before


# A failed save through the API returns an error, and no order is created
@pytest.mark.parametrize("failing", ["order_save", "cart_clear"])
def test_failed_save_returns_error_and_creates_no_order(setup, monkeypatch, failing):
    cart_before = setup.fill_cart(setup.alice)

    def broken(*args, **kwargs):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        if failing == "order_save":
            patch.setattr(order_repo.json, "dump", broken)
        else:
            patch.setattr(cart_service, "clear_cart", broken)
        response = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id))

    assert response.status_code == 500
    assert response.json() == {"detail": "Data could not be saved, please try again"}
    assert setup.saved_orders() == []
    assert client.get(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json() == []
    assert cart_service.get_cart(setup.alice.id) == cart_before


# Double submit
def test_submitting_twice_creates_one_order(setup):
    setup.fill_cart(setup.alice)

    first = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id))
    second = client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id))

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == "Cart is empty"
    assert len(setup.saved_orders()) == 1


def test_two_submits_at_the_same_time_create_one_order(setup, monkeypatch):
    setup.fill_cart(setup.alice)
    real_create = order_repo.create_order

    def slow_create(order):
        time.sleep(0.2)  # without the lock, the second submit passes validation during this wait
        return real_create(order)

    monkeypatch.setattr(order_repo, "create_order", slow_create)
    results = []

    def submit():
        try:
            results.append(order_service.create_order(setup.alice.id))
        except BadRequestError as error:
            results.append(error)

    threads = [threading.Thread(target=submit) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(setup.saved_orders()) == 1
    assert sum(isinstance(result, BadRequestError) for result in results) == 1


# Access control
@pytest.mark.parametrize("method, url", [
    ("post", "/order/customers/1/orders"),
    ("get", "/order/customers/1/orders"),
    ("get", "/order/customers/1/orders/1"),
])
def test_order_endpoints_require_sign_in(setup, method, url):
    assert getattr(client, method)(url).status_code == 401


def test_cannot_place_order_for_another_customer(setup):
    cart_before = setup.fill_cart(setup.bob)

    response = client.post(orders_url(setup.bob.id), headers=auth(setup.alice.id))

    assert response.status_code == 403
    assert setup.saved_orders() == []
    assert cart_service.get_cart(setup.bob.id) == cart_before


def test_cannot_view_another_customers_history(setup):
    setup.fill_cart(setup.bob)
    client.post(orders_url(setup.bob.id), headers=auth(setup.bob.id))

    assert client.get(orders_url(setup.bob.id), headers=auth(setup.alice.id)).status_code == 403


def test_cannot_view_another_customers_order(setup):
    setup.fill_cart(setup.bob)
    bob_order = client.post(orders_url(setup.bob.id), headers=auth(setup.bob.id)).json()

    # through Bob's path, and through Alice's own path with Bob's order id
    assert client.get(orders_url(setup.bob.id, bob_order["id"]), headers=auth(setup.alice.id)).status_code == 403
    assert client.get(orders_url(setup.alice.id, bob_order["id"]), headers=auth(setup.alice.id)).status_code == 403
    assert client.get(orders_url(setup.alice.id), headers=auth(setup.alice.id)).json() == []


def test_deactivated_customer_cannot_order(setup):
    setup.fill_cart(setup.alice)
    customer_repository.deactivate_customer(setup.alice.id)

    assert client.post(orders_url(setup.alice.id), headers=auth(setup.alice.id)).status_code == 401
    assert setup.saved_orders() == []


def test_missing_order_returns_404(setup):
    assert client.get(orders_url(setup.alice.id, 999), headers=auth(setup.alice.id)).status_code == 404


# API documentation
@pytest.mark.parametrize("method, url, codes", [
    ("post", "/order/customers/{customer_id}/orders", {"200", "400", "401", "403", "404", "422", "500"}),
    ("get", "/order/customers/{customer_id}/orders", {"200", "401", "403"}),
    ("get", "/order/customers/{customer_id}/orders/{order_id}", {"200", "401", "403", "404"}),
])
def test_order_response_codes_are_documented(method, url, codes):
    assert codes <= set(app.openapi()["paths"][url][method]["responses"])
