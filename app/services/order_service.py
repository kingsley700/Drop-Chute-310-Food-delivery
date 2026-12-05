from threading import Lock
from uuid import uuid4
from app.repositories import order_repo, customer_repository, delivery_repo
from app.schemas.delivery import DeliveryStatus
from app.schemas.order import Order, OrderStatus
from app.services import checkout_service, cart_service, restaurant_services
from app.exceptions import ConflictError, NotFoundError, ForbiddenError, BadRequestError


# Only one order is created at a time, so a checkout submitted twice cannot pass
# validation twice before the first one clears the cart.
_create_order_lock = Lock()


def create_order(customer_id: int):
    """Validates and prices the cart, saves an order that snapshots it, then clears the cart.
    The cart is only cleared after the order is saved. If the save fails the cart is untouched,
    and if clearing the cart fails the new order is removed again, so a retry cannot create a second order."""
    with _create_order_lock:
        cart = checkout_service.validate_checkout(customer_id)
        cart = checkout_service.validate_menu_items(cart)

        if cart is None:
            raise BadRequestError("Unable to create order")

        customer = customer_repository.get_customer_by_id(customer_id)
        restaurant = restaurant_services.get_restaurant_by_id(cart.restaurant_id)
        if restaurant is None:
            raise NotFoundError("Restaurant not found")

        # snapshot of the checkout, copied so later menu, restaurant or address changes do not touch it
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

        try:
            cart_service.clear_cart(customer_id)
        except Exception:
            order_repo.delete_order(created_order.id)
            raise

        return created_order


def get_order_by_id(customer_id: int, order_id: int):
    order = order_repo.get_order_by_id(order_id)

    if order is None:
        raise NotFoundError("Order not found")

    if order.customer_id != customer_id:
        raise ForbiddenError("You cannot access this order")

    return order



def get_owned_order(order_id: int, owner_id: int):
    """Returns the order for its restaurant's owner. 404 if it is missing, 403 if owner_id does not own its restaurant"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")

    restaurant = restaurant_services.get_restaurant_by_id(order.restaurant_id)
    if restaurant is None or restaurant.get("owner_id") != owner_id:
        raise ForbiddenError("You do not have access to this order")

    return order


def get_viewable_order(order_id: int, user_id: int):
    """Returns the order for its customer or its restaurant's owner. 404 if it is missing, 403 for anyone else"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")

    if order.customer_id == user_id:
        return order

    restaurant = restaurant_services.get_restaurant_by_id(order.restaurant_id)
    if restaurant is not None and restaurant.get("owner_id") == user_id:
        return order

    raise ForbiddenError("You do not have access to this order")


def get_order_history(customer_id: int):
    return order_repo.get_orders_by_customer(customer_id)


#Set by order's delivery, so they cannot be set directly while it has one
DELIVERY_STATUSES = [OrderStatus.out_for_delivery, OrderStatus.received]


def get_owner_orders(owner_id: int):
    """returns current and completed orders for every restaurant owner_id owns, newest first"""
    # ids of restaurants this user owns. Should be 0-1 but keeping owners with more just incase
    # change if we change in json
    owned_ids = []
    for restaurant in restaurant_services.get_restaurants_by_owner(owner_id):
        owned_ids.append(restaurant["id"])

    #keep only orders from those restaurants. ids saved as text so compare as text.
    owner_orders = []
    for order in order_repo.get_orders():
        if str(order.restaurant_id) in owned_ids:
            owner_orders.append(order)
    owner_orders.sort(key=lambda order: order.created_at, reverse=True)
    return owner_orders


def change_order_status(order_id: int, new_status: str):
    """Moves an order to its next status. While the order has an active delivery,
    going out for delivery and being received are done through the delivery instead"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")

    if new_status in DELIVERY_STATUSES and _has_active_delivery(order_id):
        raise ConflictError(f"Order has a delivery, move the delivery to set the order to {new_status}")

    return move_order_status(order, new_status)


def check_next_status(order, new_status: str):
    """ConflictError unless new_status is the order's next status (no skipping, no going backwards)"""
    if OrderStatus.next_status.get(order.status) != new_status:
        raise ConflictError(f"Cannot change order from {order.status} to {new_status}")


def move_order_status(order, new_status: str):
    """Checks and saves the order's next status. Only place order status is moves forward
    (other than cancel_order)"""
    check_next_status(order, new_status)

    updated = order.model_copy(update={"status": new_status})
    if order_repo.update_order(updated) is None:
        raise ConflictError("Order could not be updated")
    return updated


def cancel_order(customer_id: int, order_id: int):
    """cancels customers order while it still can be, and closes delivery.
    delivery is closed first and put back if the order cannot be saved, so failed cancel means both stay unchanged."""
    order = get_order_by_id(customer_id, order_id)

    if order.status not in OrderStatus.cancellable_status:
        raise ConflictError(f"Cannot cancel an order that is {order.status}")

    delivery = _get_active_delivery(order_id)
    if delivery is not None:
        delivery_repo.update_delivery(delivery.model_copy(update={"status": DeliveryStatus.cancelled}))

    cancelled = order.model_copy(update={"status": OrderStatus.cancelled})
    try:
        if order_repo.update_order(cancelled) is None:
            raise ConflictError("Order could not be cancelled")
    except Exception:
        # put the delivery back so the order and its delivery still agree
        if delivery is not None:
            delivery_repo.update_delivery(delivery)
        raise

    return cancelled


def _get_active_delivery(order_id: int):
    """orders unfinished delivery, or None"""
    for delivery in delivery_repo.get_deliveries_by_order(order_id):
        if delivery.status not in DeliveryStatus.finished_status:
            return delivery
    return None


def _has_active_delivery(order_id: int):
    return _get_active_delivery(order_id) is not None


def cancel_restaurant_orders(restaurant_id):
    """Cancels all active orders belonging to a restaurant."""
    for order in order_repo.get_orders():
        if order.restaurant_id == restaurant_id:
            cancel_order_for_restaurant(order)


def cancel_order_for_restaurant(order):
    """Cancels an order and its active delivery."""
    if order.status not in OrderStatus.cancellable_status:
        return

    delivery = _get_active_delivery(order.id)

    cancelled = order.model_copy(update={"status": OrderStatus.cancelled})

    if order_repo.update_order(cancelled) is None:
        raise ConflictError("Order could not be cancelled")

    if delivery is not None:
        delivery_repo.update_delivery(delivery.model_copy(update={"status": DeliveryStatus.cancelled}))

    return cancelled