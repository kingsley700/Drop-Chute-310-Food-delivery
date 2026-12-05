import json
import pytest
from uuid import UUID
from fastapi.testclient import TestClient
from app.main import app
from app.tokens import create_access_token
from app.repositories import order_repo, cart_repo, customer_repository, restaurant_repository
from app.services import cart_service, restaurant_services


client = TestClient(app)


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    customers = tmp_path / "customer.json"
    restaurants = tmp_path / "restaurant.json"
    orders = tmp_path / "orders.json"
    carts = tmp_path / "carts.json"
    completed = tmp_path / "completed_orders.json"
    customers.write_text("[]")
    restaurants.write_text("[]")
    orders.write_text("[]")
    carts.write_text("[]")
    completed.write_text("[]")

    monkeypatch.setattr(order_repo, "current_filep", str(orders))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(customer_repository, "filep", str(customers))
    monkeypatch.setattr(restaurant_repository, "filep", str(restaurants))
    monkeypatch.setattr(cart_repo, "filep", str(carts))


    restaurant = restaurant_repository.create_restaurant({"name": "Burger Place", "cuisine": "Fast Food", "items": [
          {"name": "Burger", "price": 10.0, "available": True},
    ]})
    customer = customer_repository.create_customer("Test", "test@example.com", "x", "123 Original St")
    return customer, UUID(restaurant["id"]), orders


def place_order(customer_id, restaurant_id):
    cart_service.add_item_to_cart(customer_id, restaurant_id, "Burger", 2)
    response = client.post(f"/order/customers/{customer_id}/orders", headers=auth(customer_id))
    assert response.status_code == 200
    return response.json()["id"]


def get_order(customer_id, order_id):
    return client.get(f"/order/customers/{customer_id}/orders/{order_id}", headers=auth(customer_id)).json()


def test_new_order_saves_restaurant_name_and_address(setup):
    customer, restaurant_id, orders_file = setup
    order_id = place_order(customer.id, restaurant_id)

    order = get_order(customer.id, order_id)
    assert order["restaurant_name"] == "Burger Place"
    assert order["delivery_address"] == "123 Original St"

    saved = json.loads(orders_file.read_text())
    assert saved[0]["restaurant_name"] == "Burger Place"
    assert saved[0]["delivery_address"] == "123 Original St"


def test_renamed_or_deleted_restaurant_does_not_change_order(setup):
    customer, restaurant_id, _ = setup
    order_id = place_order(customer.id, restaurant_id)
    restaurant_services.update_restaurant(restaurant_id, name="New Name")

    assert get_order(customer.id, order_id)["restaurant_name"] == "Burger Place"
    assert client.get(f"/order/customers/{customer.id}/orders", headers=auth(customer.id)).json()[0]["restaurant_name"] == "Burger Place"

    restaurant_services.delete_restaurant(restaurant_id)

    assert get_order(customer.id, order_id)["restaurant_name"] == "Burger Place"


def test_changed_address_does_not_change_old_order(setup):
    customer, restaurant_id, _ = setup
    first_id = place_order(customer.id, restaurant_id)
    customer_repository.update_customer_address(customer.id, "456 New St")
    second_id = place_order(customer.id, restaurant_id)

    assert get_order(customer.id, first_id)["delivery_address"] == "123 Original St"
    assert get_order(customer.id, second_id)["delivery_address"] == "456 New St"


def test_changed_menu_item_does_not_change_old_order(setup):
    customer, restaurant_id, _ = setup
    order_id = place_order(customer.id, restaurant_id)
    restaurant_services.update_restaurant_item(restaurant_id, "Burger", new_name="Cheeseburger", price=15.0)

    order = get_order(customer.id, order_id)
    assert order["items"][0]["name"] == "Burger"
    assert order["items"][0]["price"] == 10.0
    assert order["total"] == 22.4


# order is saved before restaurant_name and delivery_address exist
def test_order_without_saved_details_still_loads(setup):
    customer, restaurant_id, orders_file = setup
    orders_file.write_text(json.dumps([{
          "id": 1, "customer_id": customer.id, "restaurant_id": str(restaurant_id),
          "items": [{"name": "Burger", "price": 10.0, "quantity": 1}],
          "subtotal": 10.0, "tax": 1.2, "total": 11.2, "transaction_id": "abc",
          "created_at": "2026-01-01T12:00:00", "status": "received"
    }]))

    order = get_order(customer.id, 1)
    assert order["restaurant_name"] is None
    assert order["delivery_address"] is None
    assert client.get(f"/order/customers/{customer.id}/orders", headers=auth(customer.id)).status_code == 200