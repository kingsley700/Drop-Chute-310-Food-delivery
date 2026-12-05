from uuid import UUID
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, restaurant_repository, cart_repo, order_repo
from app.security import hash_password
from app.services import cart_service
from app.tokens import create_access_token

client = TestClient(app)


#shared setup
@pytest.fixture
def setup(tmp_path, monkeypatch):
    for repo, name in [(customer_repository, "customers"), (restaurant_repository, "restaurants"), (cart_repo, "carts")]:
        file = tmp_path / f"{name}.json"
        file.write_text("[]")
        monkeypatch.setattr(repo, "filep", str(file))
    for name in ["current_filep", "completed_filep"]:
        file = tmp_path / f"{name}.json"
        file.write_text("[]")
        monkeypatch.setattr(order_repo, name, str(file))
    #test customer
    return customer_repository.create_customer("Test", "test@example.com", hash_password("Password123"), "123 Street")


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def sign_in(email):
    response = client.post("/auth/token", data={"username": email, "password": "Password123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_owner():
    return customer_repository.create_customer("Owner", "owner@example.com", hash_password("Password123"), "456 Street", role="restaurant")


#regression test req fufillment - done by vassili
#bug found during dev of epic issue#84, fixed in pull request#178
#178
def test_order_from_different_restaurant_after_clearing_cart(setup):
    customer = setup
    first = restaurant_repository.create_restaurant({"name": "Burger Place", "cuisine": "Burgers", "items": [{"name": "Burger", "price": 10.0}]})
    second = restaurant_repository.create_restaurant({"name": "Pizza Place", "cuisine": "Pizza", "items": [{"name": "Pizza", "price": 12.0}]})
    cart_service.add_item_to_cart(customer.id, UUID(first["id"]), "Burger", 1)
    cart_service.clear_cart(customer.id)
    cart = cart_service.add_item_to_cart(customer.id, UUID(second["id"]), "Pizza", 2)
    assert str(cart.restaurant_id) == second["id"]

    response = client.post(f"/order/customers/{customer.id}/orders", headers=auth(customer.id))
    assert response.status_code == 200
    assert response.json()["restaurant_id"] == second["id"]


#vassili
#tests menu creation, customer actions like cart checkout and order
#added extra comments to walk through what parts were being done here
def test_order_flow(setup):
    #setup user
    customer = setup
    owner = create_owner()
    restaurant = client.post("/restaurants", json={"name": "Test", "cuisine": "greek"}, headers=auth(owner.id))
    assert restaurant.status_code == 201
    restaurant_id = restaurant.json()["id"]

    # make yeeero
    assert client.post(f"/restaurants/{restaurant_id}/items", json={"name": "gyro", "price": 15}, headers=auth(owner.id)).status_code == 201
    # customer can add to cart
    assert client.post(f"/cart/items", json={"restaurant_id": restaurant_id, "item_name": "gyro", "quantity": 2}, headers=auth(customer.id)).status_code == 200
    #customer can checkout
    assert client.post(f"/checkout/validate", headers=auth(customer.id)).status_code == 200
    #customer has order
    assert client.post(f"/order/customers/{customer.id}/orders", headers=auth(customer.id)).status_code == 200


#teppei
def test_unavailable_item_workflow(setup):
    customer = setup
    owner = create_owner()
    orders_url=f"/order/customers/{customer.id}/orders"

# Sign in and get an access token.
    customer_headers = sign_in(customer.email)
    owner_headers = sign_in(owner.email)

# Create a restaurant.
    restaurant = client.post("/restaurants", json={"name": "McDonalds", "cuisine": "Burger"}, headers=owner_headers)
    assert restaurant.status_code == 201

# Create an item.
    restaurant_id = restaurant.json()["id"]
    menu_item = client.post(f"/restaurants/{restaurant_id}/items", json={"name": "French Fries", "price": 5}, headers=owner_headers)
    assert menu_item.status_code == 201

# Add two servings of French Fries to the cart.
    added=client.post(f"/cart/items", json={"restaurant_id": restaurant_id, "item_name": "French Fries", "quantity": 2}, headers=customer_headers)
    assert added.status_code == 200

# Mark French Fries as unavailable.
    updated_item = restaurant_repository.update_restaurant_item(UUID(restaurant_id), "French Fries", available=False)
    assert updated_item["available"] is False

# Verify adding more French Fries is rejected
    rejected = client.post(f"/cart/items", json={"restaurant_id": restaurant_id, "item_name": "French Fries", "quantity": 2}, headers=customer_headers)
    assert rejected.status_code == 400
    assert rejected.json()["detail"] == "Menu item is unavailable"

# Verify checkout is rejected.
    checkout = client.post(f"/checkout/validate", headers=customer_headers)
    assert checkout.status_code == 400
    assert checkout.json()["detail"] == "Menu item unavailable"

# Verify order creation is rejected.
    order = client.post(orders_url, headers=customer_headers)
    assert order.status_code == 400
    assert order.json()["detail"] == "Menu item unavailable"

# Verify order history is empty
    history = client.get(orders_url, headers=customer_headers)
    assert history.status_code == 200
    assert history.json() == []

# Verify cart still contains two servings.
    cart=client.get("/cart", headers=customer_headers)
    assert cart.status_code == 200
    assert cart.json()["items"] == added.json()["items"]


#rayan
#orders from the menu the customer sees and checks the totals, the saved order and the emptied cart
def test_menu_to_order_totals(setup):
    customer = setup
    restaurant_repository.create_restaurant({"name": "Golden Island", "cuisine": "Chinese", "items": [
        {"name": "Burger", "price": 10.0},
        {"name": "Fries", "price": 4.0},
    ]})

    #sign in
    headers = sign_in(customer.email)

    #read the menu from the API, so the cart uses the restaurant's real id
    restaurant = client.get("/restaurants").json()[0]
    assert restaurant["items"][0]["name"] == "Burger"

    #add 2 burgers and 1 fries to the cart
    for name, quantity in [("Burger", 2), ("Fries", 1)]:
        response = client.post("/cart/items", json={"restaurant_id": restaurant["id"], "item_name": name, "quantity": quantity}, headers=headers)
        assert response.status_code == 200

    #the last response is the whole cart: 2 x 10 + 1 x 4 = 24, tax is 12% so 2.88
    cart = response.json()
    assert cart["subtotal"] == 24.0
    assert cart["tax"] == 2.88
    assert cart["total"] == 26.88

    #checkout re-reads the menu prices, so its total must match the cart
    checkout = client.post(f"/checkout/validate", headers=headers)
    assert checkout.status_code == 200
    assert checkout.json()["total"] == 26.88

    #the order is built from the cart
    order = client.post(f"/order/customers/{customer.id}/orders", headers=headers)
    assert order.status_code == 200
    assert order.json()["total"] == 26.88
    assert len(order.json()["items"]) == 2

    #the order was saved to the orders file, and the cart was emptied
    assert order_repo.get_orders()[0].id == order.json()["id"]
    assert client.get(f"/cart", headers=headers).json()["items"] == []