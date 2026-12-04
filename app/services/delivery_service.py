from app.exceptions import ConflictError, NotFoundError
from app.repositories import delivery_repo, driver_repo, order_repo
from app.schemas.delivery import Delivery, DeliveryStatus
from app.schemas.order import OrderStatus


def get_order(order_id: int):
    """Returns the order a delivery would be for, NotFoundError if it does not exist"""
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    return order


def get_delivery(delivery_id: int):
    """Returns the delivery, NotFoundError if it does not exist"""
    delivery = delivery_repo.get_delivery_by_id(delivery_id)
    if delivery is None:
        raise NotFoundError("Delivery not found")
    return delivery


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


def assign_driver(delivery_id: int, driver_id: int):
    """Assigns a stored driver to a delivery that is not completed.
    A newly assigned driver has not confirmed yet"""
    delivery = get_delivery(delivery_id)

    if driver_repo.get_driver_by_id(driver_id) is None:
        raise NotFoundError("Driver not found")

    if delivery.status in DeliveryStatus.finished_status:
        raise ConflictError(f"Cannot assign a driver to a delivery that is {delivery.status}")

    delivery = delivery.model_copy(update={"driver_id": driver_id, "driver_confirmed": False})
    return delivery_repo.update_delivery(delivery)


def confirm_driver(delivery_id: int):
    """Confirms the delivery's assigned driver. Only allowed before the delivery starts"""
    delivery = get_delivery(delivery_id)

    if delivery.driver_id is None:
        raise ConflictError("Delivery has no driver assigned to confirm")

    if delivery.status in DeliveryStatus.started_status:
        raise ConflictError(f"Cannot confirm a driver for a delivery that is {delivery.status}")

    delivery = delivery.model_copy(update={"driver_confirmed": True})
    return delivery_repo.update_delivery(delivery)
