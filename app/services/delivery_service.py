from app.exceptions import ConflictError, NotFoundError
from app.repositories import delivery_repo, order_repo
from app.schemas.delivery import Delivery, DeliveryStatus
from app.schemas.order import OrderStatus


def get_order(order_id: int):
    """Returns the order a delivery would be for, NotFoundError if it does not exist"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    return order


def get_active_delivery(order_id: int):
    """Returns the order's delivery that is not finished yet, or None"""
    for delivery in delivery_repo.get_deliveries_by_order(order_id):
        if delivery.status not in DeliveryStatus.finished_status:
            return delivery
    return None


def create_delivery(order_id: int):
    """Creates a delivery for a ready order. An order can only have one active delivery"""
    order = get_order(order_id)

    if order.status != OrderStatus.ready:
        raise ConflictError(f"Order must be ready to create a delivery, it is {order.status}")

    if get_active_delivery(order_id) is not None:
        raise ConflictError("Order already has an active delivery")

    return delivery_repo.create_delivery(Delivery(id=0, order_id=order_id, status=DeliveryStatus.created))
