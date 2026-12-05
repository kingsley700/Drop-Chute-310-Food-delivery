from fastapi import APIRouter, Depends

from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.services import checkout_service
from app.services.auth_service import get_current_customer
from app.schemas.cart import Cart
from app.schemas.customerschema import Customer

router = APIRouter(prefix="/checkout", tags=["checkout"])


# Validate checkout
@router.post(
    "/validate",
    response_model=Cart,
    summary="Validate and price the signed-in customer's cart",
    description="Checks the signed-in customer's active cart against the restaurant's current menu. "
    "Prices are taken from the current menu, not the cart, and the subtotal, tax (12%) and total "
    "are recalculated and rounded to two decimals. The cart itself is not changed.",
    responses={
        400: {"description": "Cart is not active, is empty or has no restaurant, or a menu item is unavailable"},
        401: {"description": NOT_SIGNED_IN["description"] + ", or the account no longer exists or is deactivated"},
        404: {"description": "Cart, restaurant or menu item not found"},
        422: {"description": "A cart item has a quantity that is not a positive whole number"},
    },
)
def validate_checkout(customer: Customer = Depends(get_current_customer)):
    cart = checkout_service.validate_checkout(customer.id)
    cart = checkout_service.validate_menu_items(cart)

    return cart
