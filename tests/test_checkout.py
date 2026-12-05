import pytest
from uuid import UUID
from types import SimpleNamespace
from app.exceptions import NotFoundError, BadRequestError, ForbiddenError, InvalidRequestError
from fastapi.testclient import TestClient
from app.main import app
from app.repositories import cart_repo, customer_repository
from app.schemas.cart import Cart, CartItem
from app.services import cart_service, checkout_service, restaurant_services, pricing_service
from app.tokens import create_access_token

RESTAURANT_ID = UUID("b6a58c65-6e0f-4d3d-af12-f95af139573a")
client = TestClient(app)


def auth(customer_id):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


def menu(*items):
    """Returns a get_restaurant_by_id stand-in whose menu holds the given items."""
    return lambda id: {"name": "Test Restaurant", "items": list(items)}


def burger(price=15.0, available=True):
    return {"name": "Burger", "price": price, "active": True, "available": available}


# Setup
@pytest.fixture
def setup(tmp_path, monkeypatch):
    file = tmp_path / "carts.json"
    file.write_text("[]")
    monkeypatch.setattr(cart_repo, "filep", str(file))
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: SimpleNamespace(id=id, is_active=True, role="customer"))
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger()))


def use_cart(monkeypatch, **fields):
    """Makes the repository return a cart built from the given fields."""
    cart = Cart(id=1, customer_id=1, **fields)
    monkeypatch.setattr(cart_repo, "get_cart_by_customer", lambda id: cart)
    return cart


def set_quantity(monkeypatch, quantity):
    """Stores a Burger with any quantity, skipping the cart's own checks."""
    cart = use_cart(monkeypatch, restaurant_id=RESTAURANT_ID, items=[CartItem(name="Burger", price=15.0, quantity=1)])
    cart.items[0].quantity = quantity
    return cart


# Service tests - accepted checkout
def test_validate_checkout(setup):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    assert checkout_service.validate_checkout(1).items[0].name == "Burger"


# Service tests - customer rejections
def test_invalid_customer(setup, monkeypatch):
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: None)
    with pytest.raises(NotFoundError):
        checkout_service.validate_checkout(1)


def test_deactivated_customer(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: SimpleNamespace(id=id, is_active=False))
    with pytest.raises(ForbiddenError):
        checkout_service.validate_checkout(1)


# Service tests - cart rejections
def test_missing_cart(setup):
    with pytest.raises(NotFoundError, match="Cart not found"):
        checkout_service.validate_checkout(1)


def test_inactive_cart(setup, monkeypatch):
    use_cart(monkeypatch, status="ordered", restaurant_id=RESTAURANT_ID,
             items=[CartItem(name="Burger", price=15.0, quantity=1)])
    with pytest.raises(BadRequestError, match="Cart is not active"):
        checkout_service.validate_checkout(1)


def test_empty_cart(setup):
    cart_service.get_or_create_cart(1)
    with pytest.raises(BadRequestError):
        checkout_service.validate_checkout(1)


def test_cart_without_restaurant(setup, monkeypatch):
    use_cart(monkeypatch, restaurant_id=None, items=[CartItem(name="Burger", price=15.0, quantity=1)])
    with pytest.raises(BadRequestError, match="Cart has no restaurant"):
        checkout_service.validate_checkout(1)


@pytest.mark.parametrize("quantity", [0, -1, 2.5, True, "2", None])
def test_invalid_quantity(setup, monkeypatch, quantity):
    set_quantity(monkeypatch, quantity)
    with pytest.raises(InvalidRequestError):
        checkout_service.validate_checkout(1)


# Service tests - restaurant and menu rejections
def test_restaurant_no_longer_exists(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", lambda id: None)
    cart = checkout_service.validate_checkout(1)
    with pytest.raises(NotFoundError, match="Restaurant not found"):
        checkout_service.validate_menu_items(cart)


def test_menu_item_no_longer_exists(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id",
                        menu({"name": "Fries", "price": 5.0, "available": True}))
    cart = checkout_service.validate_checkout(1)
    with pytest.raises(NotFoundError, match="Menu item not found"):
        checkout_service.validate_menu_items(cart)


def test_menu_item_unavailable(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger(available=False)))
    cart = checkout_service.validate_checkout(1)
    with pytest.raises(BadRequestError, match="Menu item unavailable"):
        checkout_service.validate_menu_items(cart)


# Service tests - recalculated totals
def test_price_recalculation(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    cart = cart_repo.get_cart_by_customer(1)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger(price=20.0)))

    result = checkout_service.validate_menu_items(cart)
    assert result.items[0].price == 20.0
    assert result.subtotal == 40.0
    assert result.tax == 4.8
    assert result.total == 44.8


def test_price_goes_down(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    cart = cart_repo.get_cart_by_customer(1)
    assert cart.total == 33.6
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger(price=10.0)))

    result = checkout_service.validate_menu_items(cart)
    assert result.items[0].price == 10.0
    assert result.subtotal == 20.0
    assert result.tax == 2.4
    assert result.total == 22.4


def test_cart_price_is_ignored(setup, monkeypatch):
    cart = use_cart(monkeypatch, restaurant_id=RESTAURANT_ID,
                    items=[CartItem(name="Burger", price=0.01, quantity=2)],
                    subtotal=0.02, tax=0.0, total=0.02)

    result = checkout_service.validate_menu_items(cart)
    assert result.items[0].price == 15.0
    assert result.total == 33.6


def test_totals_rounded_to_two_decimals(setup, monkeypatch):
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id",
                        menu({"name": "Pop", "price": 3.29, "available": True}))
    cart = use_cart(monkeypatch, restaurant_id=RESTAURANT_ID, items=[CartItem(name="Pop", price=3.29, quantity=3)])

    result = checkout_service.validate_menu_items(cart)
    # 9.87 * 0.12 = 1.1844
    assert (result.subtotal, result.tax, result.total) == (9.87, 1.18, 11.05)


def test_cart_and_checkout_totals_match(setup, monkeypatch):
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(
        {"name": "Pop", "price": 2.25, "available": True},
        {"name": "Soup", "price": 10.95, "available": True},
        {"name": "Tea", "price": 3.29, "available": True},
    ))
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Pop", 3)
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Soup", 1)
    cart_after_adding = cart_service.add_item_to_cart(1, RESTAURANT_ID, "Tea", 7)

    checked = checkout_service.validate_menu_items(checkout_service.validate_checkout(1))
    assert (checked.subtotal, checked.tax, checked.total) == (
        cart_after_adding.subtotal, cart_after_adding.tax, cart_after_adding.total)


# Pricing tests
def test_pricing_rounds_half_up():
    # 0.125 tax on a 1.04 subtotal would round down to 0.12 with float banker's rounding
    items = [SimpleNamespace(price=1.04, quantity=1)]
    assert pricing_service.calculate_totals(items) == (1.04, 0.12, 1.16)
    items = [SimpleNamespace(price=0.125, quantity=1)]
    assert pricing_service.calculate_totals(items)[0] == 0.13


def test_pricing_empty_items():
    assert pricing_service.calculate_totals([]) == (0.0, 0.0, 0.0)


# API tests
def test_checkout_endpoint(setup):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    response = client.post("/checkout/validate", headers=auth(1))
    assert response.status_code == 200
    body = response.json()
    assert (body["subtotal"], body["tax"], body["total"]) == (30.0, 3.6, 33.6)


def test_checkout_endpoint_uses_new_price(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger(price=17.5)))
    response = client.post("/checkout/validate", headers=auth(1))
    assert response.status_code == 200
    assert response.json()["items"][0]["price"] == 17.5
    assert response.json()["total"] == 39.2


def test_checkout_endpoint_not_signed_in(setup):
    assert client.post("/checkout/validate").status_code == 401


def test_checkout_endpoint_deactivated_customer(setup, monkeypatch):
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: SimpleNamespace(id=id, is_active=False))
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 401


def test_checkout_endpoint_missing_customer(setup, monkeypatch):
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: None)
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 401


def test_checkout_endpoint_missing_cart(setup):
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 404


def test_checkout_endpoint_empty_cart(setup):
    cart_service.get_or_create_cart(1)
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 400


def test_checkout_endpoint_restaurant_gone(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", lambda id: None)
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 404


def test_checkout_endpoint_menu_item_gone(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu())
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 404


def test_checkout_endpoint_menu_item_unavailable(setup, monkeypatch):
    cart_service.add_item_to_cart(1, RESTAURANT_ID, "Burger", 2)
    monkeypatch.setattr(restaurant_services, "get_restaurant_by_id", menu(burger(available=False)))
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 400


def test_checkout_endpoint_invalid_quantity(setup, monkeypatch):
    set_quantity(monkeypatch, 0)
    assert client.post("/checkout/validate", headers=auth(1)).status_code == 422


def test_checkout_endpoint_documents_response_codes():
    responses = app.openapi()["paths"]["/checkout/validate"]["post"]["responses"]
    assert {"200", "400", "401", "404", "422"} <= set(responses)
