import json
import pytest
from uuid import uuid4
from types import SimpleNamespace
from app.exceptions import BadRequestError
from fastapi.testclient import TestClient
from app.main import app
from app.tokens import create_access_token
from app.schemas.cart import Cart, CartItem
from app.schemas.order import OrderStatus
from app.repositories import order_repo, cart_repo, customer_repository
from app.services import checkout_service, cart_service, restaurant_services, order_service


client = TestClient(app)
AUTH = {"Authorization": "Bearer " + create_access_token(1)}


# Setup
@pytest.fixture
def setup(tmp_path, monkeypatch):
    orders = tmp_path / "orders.json"
    carts = tmp_path / "carts.json"
    completed = tmp_path / "completed_orders.json"
    orders.write_text("[]")
    carts.write_text("[]")
    completed.write_text("[]")

    monkeypatch.setattr(order_repo, "current_filep", str(orders))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(cart_repo, "filep", str(carts))
    monkeypatch.setattr(customer_repository, "get_customer_by_id",
                        lambda id: SimpleNamespace(id=id, is_active=True, delivery_address="123 Test St"))
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id",
                        lambda id: {"name": "Burger Shop", "items": [{"name": "Burger", "price": 10.0, "available": True}]})

    return orders



def test_create_order(setup, monkeypatch):
    cart = Cart(
        id=1, customer_id=1, restaurant_id=uuid4(),
        items=[CartItem(name="Burger", price=10, quantity=2)],
        subtotal=20, tax=2.4, total=22.4
    )

    monkeypatch.setattr(checkout_service, "validate_checkout", lambda id: cart)
    monkeypatch.setattr(checkout_service, "validate_menu_items", lambda cart: cart)
    monkeypatch.setattr(cart_service, "clear_cart", lambda id: None)

    response = client.post("/order/customers/1/orders", headers=AUTH)

    assert response.status_code == 200
    assert response.json()["customer_id"] == 1
    assert response.json()["total"] == 22.4

    saved = json.loads(setup.read_text())
    assert len(saved) == 1
    assert saved[0]["items"][0]["name"] == "Burger"


def test_create_order_invalid_checkout(setup, monkeypatch):
    monkeypatch.setattr(checkout_service, "validate_checkout",lambda id: (_ for _ in ()).throw(BadRequestError("Cart is empty")))

    response = client.post("/order/customers/1/orders", headers=AUTH)

    assert response.status_code == 400
    assert json.loads(setup.read_text()) == []


# Cart clearing tests
def test_successful_order_clears_cart(setup):
    cart_service.add_item_to_cart(1, uuid4(), "Burger", 2)

    response = client.post("/order/customers/1/orders", headers=AUTH)

    assert response.status_code == 200
    assert cart_service.get_cart(1).items == []


def test_failed_order_preserves_cart(setup, monkeypatch):
    cart_service.add_item_to_cart(1, uuid4(), "Burger", 2)
    monkeypatch.setattr(order_repo, "create_order",
                        lambda order: (_ for _ in ()).throw(Exception("Save failed")))

    with pytest.raises(Exception):
        order_service.create_order(1)

    cart = cart_service.get_cart(1)
    assert cart.items[0].name == "Burger"
    assert cart.items[0].quantity == 2
    assert cart.total == 22.4


def test_failed_checkout_preserves_cart(setup, monkeypatch):
    cart_service.add_item_to_cart(1, uuid4(), "Burger", 2)
    monkeypatch.setattr(checkout_service, "validate_checkout",lambda id: (_ for _ in ()).throw(BadRequestError("Checkout failed")))

    response = client.post("/order/customers/1/orders", headers=AUTH)

    assert response.status_code == 400
    cart = cart_service.get_cart(1)
    assert cart.items[0].name == "Burger"
    assert cart.items[0].quantity == 2


# order status tests
def test_new_order_saved_as_processing(setup):
    cart_service.add_item_to_cart(1, uuid4(), "Burger", 2)

    response = client.post("/order/customers/1/orders", headers=AUTH)

    assert response.status_code == 200
    assert response.json()["status"] == OrderStatus.processing
    saved = json.loads(setup.read_text())
    assert saved[0]["status"] == OrderStatus.processing
    assert saved[0]["status"] in OrderStatus.all_order_status


def test_history_and_details_include_status(setup):
    cart_service.add_item_to_cart(1, uuid4(), "Burger", 2)

    order_id = client.post("/order/customers/1/orders", headers=AUTH).json()["id"]
    history = client.get("/order/customers/1/orders", headers=AUTH)
    details = client.get(f"/order/customers/1/orders/{order_id}", headers=AUTH)

    assert history.json()[0]["status"] == OrderStatus.processing
    assert details.json()["status"] == OrderStatus.processing


def test_old_order_without_status_loads_as_processing(setup):
    setup.write_text(json.dumps([{
        "id": 1, "customer_id": 1, "restaurant_id": str(uuid4()),
        "items": [{"name": "Burger", "price": 10.0, "quantity": 1}],
        "subtotal": 10.0, "tax": 1.2, "total": 11.2, "transaction_id": "abc", "created_at": "2026-01-01T12:00:00"
    }]))

    response = client.get("/order/customers/1/orders/1", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["status"] == OrderStatus.processing

    history = client.get("/order/customers/1/orders", headers=AUTH)
    assert history.json()[0]["status"] == OrderStatus.processing