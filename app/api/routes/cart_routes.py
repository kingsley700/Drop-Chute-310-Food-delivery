from fastapi import APIRouter, Depends
from app.services.cart_service import *
from app.schemas.cart import *
from app.services.auth_service import require_roles
from app.schemas.customerschema import Customer

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get(
    "",
    response_model=Cart,
    summary="Get customer's active cart",
    description="Returns the signed-in customer's active shopping cart and its contents.",
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer or cart not found"}
    }
)
def get_customer_cart(customer: Customer = Depends(require_roles("customer"))):
    return get_cart(customer.id)


@router.post(
    "",
    response_model=Cart,
    summary="Create or retrieve customer's active cart",
    description="Creates a new active cart if the customer does not already have one. Otherwise, returns the existing active cart.",
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer not found"}
    }
)
def create_customer_cart(customer: Customer = Depends(require_roles("customer"))):
    return get_or_create_cart(customer.id)


@router.post(
    "/items",
    response_model=Cart,
    summary="Add item to cart",
    description="Adds a menu item to the signed-in customer's active cart.",
    responses={
        400: {"description": "Item unavailable or restaurant mismatch"},
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer, restaurant, or menu item not found"},
        422: {"description": "Invalid quantity or request"}
    }
)
def add_cart_item(
    item: CartItemCreate,
    customer: Customer = Depends(require_roles("customer"))
):
    return add_item_to_cart(
        customer.id,
        item.restaurant_id,
        item.item_name,
        item.quantity
    )


@router.patch(
    "/items/{item_name}",
    response_model=Cart,
    summary="Update cart item quantity",
    description="Updates the quantity of an existing item in the signed-in customer's cart.",
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer, cart, or item not found"},
        422: {"description": "Invalid quantity"}
    }
)
def update_cart_item(
    item_name: str,
    item: CartItemUpdate,
    customer: Customer = Depends(require_roles("customer"))
):
    return update_cart_item_quantity(customer.id, item_name, item.quantity)


@router.delete(
    "/items/{item_name}",
    response_model=Cart,
    summary="Remove item from cart",
    description="Removes an item from the signed-in customer's active cart.",
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer, cart, or item not found"}
    }
)
def remove_cart_item_endpoint(
    item_name: str,
    customer: Customer = Depends(require_roles("customer"))
):
    return remove_cart_item(customer.id, item_name)


@router.delete(
    "",
    response_model=Cart,
    summary="Clear cart",
    description="Removes all items from the signed-in customer's active cart.",
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "Customer role required"},
        404: {"description": "Customer or cart not found"}
    }
)
def clear_customer_cart(customer: Customer = Depends(require_roles("customer"))):
    return clear_cart(customer.id)