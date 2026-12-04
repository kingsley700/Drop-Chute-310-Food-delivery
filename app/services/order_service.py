from uuid import uuid4

from fastapi import HTTPException

from app.repositories import order_repo, customer_repository
from app.schemas.order import Order, OrderStatus
from app.services import checkout_service, cart_service, restaurant_services
from app.exceptions import ConflictError, NotFoundError



def create_order(customer_id: int):
    cart = checkout_service.validate_checkout(customer_id)
    cart = checkout_service.validate_menu_items(cart)

    if cart is None:
        raise HTTPException(400, "Unable to create order")

    customer = customer_repository.get_customer_by_id(customer_id)
    restaurant = restaurant_services.get_restaurant_by_id(cart.restaurant_id)

    order = Order(
        id=0,
        customer_id=cart.customer_id,
        restaurant_id=cart.restaurant_id,
        items=[item.model_copy() for item in cart.items],
        subtotal=cart.subtotal,
        tax=cart.tax,
        total=cart.total,
        transaction_id=str(uuid4()),
        status=OrderStatus.processing,
        restaurant_name=restaurant["name"],
        delivery_address=customer.delivery_address
    )


    created_order = order_repo.create_order(order)
    cart_service.clear_cart(customer_id)

    return created_order


def get_order_by_id(customer_id: int, order_id: int):
    order = order_repo.get_order_by_id(order_id)

    if order is None:
        raise HTTPException(404, "Order not found")

    if order.customer_id != customer_id:
        raise HTTPException(403, "You cannot access this order")

    return order



def get_owned_order(order_id: int, owner_id: int):
    """Returns the order for its restaurant's owner. 404 if it is missing, 403 if owner_id does not own its restaurant"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")

    restaurant = restaurant_services.get_restaurant_by_id(order.restaurant_id)
    if restaurant is None or restaurant.get("owner_id") != owner_id:
        raise HTTPException(403, "You do not have access to this order")

    return order


def get_order_history(customer_id: int):
    return order_repo.get_orders_by_customer(customer_id)


def change_order_status(order_id: int, new_status: str):
    """Moves an order to its next status. Only place order status is changed"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")

    # if moving to anything that is not next status, reject. (skipping, going backwards)
    if OrderStatus.next_status.get(order.status) != new_status:
        raise ConflictError(f"Cannot change order from {order.status} to {new_status}")

    order.status = new_status
    order_repo.update_order(order)
    return order