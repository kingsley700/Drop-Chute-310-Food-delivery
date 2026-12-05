from app.exceptions import NotFoundError, BadRequestError, InvalidRequestError
from app.repositories import cart_repo
from app.services import cart_service, restaurant_services, pricing_service


# Validate checkout
def validate_checkout(customer_id: int):
    """Checks the customer and their active cart. Raises 404/403 for the customer,
    404/400 for the cart and 422 for an invalid quantity."""
    cart_service.validate_customer(customer_id)

    cart = cart_repo.get_cart_by_customer(customer_id)

    if cart is None:
        raise NotFoundError("Cart not found")
    if cart.status != "active":
        raise BadRequestError("Cart is not active")
    if not cart.items:
        raise BadRequestError("Cart is empty")
    if cart.restaurant_id is None:
        raise BadRequestError("Cart has no restaurant")

    for item in cart.items:
        if not pricing_service.is_valid_quantity(item.quantity):
            raise InvalidRequestError("Invalid quantity")

    return cart


# Validate menu items and update prices
def validate_menu_items(cart):
    """Checks every cart item against the restaurant's current menu, replaces the
    cart prices with the menu prices and recalculates the subtotal, tax and total."""
    restaurant = restaurant_services.get_restaurant_by_id(cart.restaurant_id)

    if restaurant is None:
        raise NotFoundError("Restaurant not found")

    for item in cart.items:
        menu_item = next(
            (menu for menu in restaurant.get("items", []) if menu["name"] == item.name),
            None
        )

        if menu_item is None:
            raise NotFoundError("Menu item not found")
        if not menu_item.get("available", True):
            raise BadRequestError("Menu item unavailable")

        item.price = menu_item["price"]

    return pricing_service.apply_totals(cart)
