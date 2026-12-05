import json
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import cart_repo, customer_repository, order_repo, restaurant_repository
from app.tokens import create_access_token

client = TestClient(app)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    for repo, name in [(customer_repository, "customers"), (restaurant_repository, "restaurants"), (cart_repo, "carts")]:
        file = tmp_path / f"{name}.json"
        file.write_text("[]")
        monkeypatch.setattr(repo, "filep", str(file))
        
    order_files = []
    for name in ["current_filep", "completed_filep"]:
        file = tmp_path / f"{name}.json"
        file.write_text("[]")
        monkeypatch.setattr(order_repo, name, str(file))
        order_files.append(file)

    customer = customer_repository.create_customer("Cal Customer", "cal@example.com", "hash", "1 Test St")
    restaurant = restaurant_repository.create_restaurant({"name": "Burger Place", "cuisine": "Fast Food", "items": [
        {"name": "Burger", "price": 10.0, "available": True},
        {"name": "Fries", "price": 4.0, "available": True},
    ]})
    return customer, restaurant["id"], order_files


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def set_available(restaurant_id, item_name, available):
    # the API has no field for availability yet, so it is changed through the repository
    restaurant_repository.update_restaurant_item(UUID(restaurant_id), item_name, available=available)


def add_to_cart(customer_id, restaurant_id, item_name, quantity):
    return client.post("/cart/items", json={"restaurant_id": restaurant_id, "item_name": item_name, "quantity": quantity}, headers=auth(customer_id))


def orders_url(customer_id):
    return f"/order/customers/{customer_id}/orders"


#placing orders with unavailable items
def test_order_with_unavailable_item_is_rejected_and_nothing_is_saved(setup):
    customer, restaurant_id, order_files = setup
    cart_before = add_to_cart(customer.id, restaurant_id, "Burger", 2).json()
    set_available(restaurant_id, "Burger", False)

    response = client.post(orders_url(customer.id), headers=auth(customer.id))

    assert response.status_code == 400
    assert response.json()["detail"] == "Menu item unavailable"
    # no order in either order file, and none in the customers history
    assert [json.loads(file.read_text()) for file in order_files] == [[], []]
    assert client.get(orders_url(customer.id), headers=auth(customer.id)).json() == []
    #cart is unchanged
    assert client.get("/cart", headers=auth(customer.id)).json()["items"] == cart_before["items"]


def test_one_unavailable_item_blocks_the_whole_order(setup):
    customer, restaurant_id, order_files = setup
    add_to_cart(customer.id, restaurant_id, "Burger", 2)
    add_to_cart(customer.id, restaurant_id, "Fries", 1)
    set_available(restaurant_id, "Fries", False)

    response = client.post(orders_url(customer.id), headers=auth(customer.id))

    assert response.status_code == 400
    assert response.json()["detail"] == "Menu item unavailable"
    assert [json.loads(file.read_text()) for file in order_files] == [[], []]
    assert [item["name"] for item in client.get("/cart", headers=auth(customer.id)).json()["items"]] == ["Burger", "Fries"]


# item unavailable after it was put into cart, checkout gives correct msg
def test_item_made_unavailable_after_adding_blocks_checkout(setup):
    customer, restaurant_id, _ = setup
    assert add_to_cart(customer.id, restaurant_id, "Burger", 2).status_code == 200
    assert client.post("/checkout/validate", headers=auth(customer.id)).status_code == 200

    set_available(restaurant_id, "Burger", False)
    response = client.post("/checkout/validate", headers=auth(customer.id))

    assert response.status_code == 400
    assert response.json()["detail"] == "Menu item unavailable"