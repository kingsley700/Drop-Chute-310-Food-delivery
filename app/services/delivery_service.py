from threading import Lock

from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.repositories import delivery_repo, driver_repo, order_repo
from app.schemas.delivery import Delivery, DeliveryStatus
from app.schemas.order import OrderStatus
from app.services import order_service


#Order by id, 404 if missing
def get_order(order_id: int):
    order = order_repo.get_order_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    return order


#Delivery by id, 404 if missing
def get_delivery(delivery_id: int):
    delivery = delivery_repo.get_delivery_by_id(delivery_id)
    if delivery is None:
        raise NotFoundError("Delivery not found")
    return delivery


#Order's unfinished delivery, or None
def get_active_delivery(order_id: int):
    for delivery in delivery_repo.get_deliveries_by_order(order_id):
        if delivery.status not in DeliveryStatus.finished_status:
            return delivery
    return None


#Order's active delivery, else latest, 404 if none
def get_delivery_for_order(order_id: int):
    active = get_active_delivery(order_id)
    if active is not None:
        return active

    deliveries = delivery_repo.get_deliveries_by_order(order_id)
    if not deliveries:
        raise NotFoundError("Delivery not found")
    return max(deliveries, key=lambda delivery: delivery.id)


#Delivery with its order and driver
def get_delivery_details(delivery: Delivery):
    driver = None
    if delivery.driver_id is not None:
        driver = driver_repo.get_driver_by_id(delivery.driver_id)
    return {**delivery.model_dump(), "order": get_order(delivery.order_id), "driver": driver}


#New delivery for a ready order, one active per order
def create_delivery(order_id: int):
    order = get_order(order_id)

    if order.status != OrderStatus.ready:
        raise ConflictError(f"Order must be ready to create a delivery, it is {order.status}")

    if get_active_delivery(order_id) is not None:
        raise ConflictError("Order already has an active delivery")

    return delivery_repo.create_delivery(Delivery(id=0, order_id=order_id, status=DeliveryStatus.created))


#Driver's unfinished delivery, or None. A driver has at most one
def get_driver_active_delivery(driver_id: int):
    for delivery in delivery_repo.get_deliveries():
        if delivery.driver_id == driver_id and delivery.status not in DeliveryStatus.finished_status:
            return delivery
    return None


#Drivers with no unfinished delivery, lowest account id first
def get_available_drivers():
    busy = {
        delivery.driver_id for delivery in delivery_repo.get_deliveries()
        if delivery.driver_id is not None and delivery.status not in DeliveryStatus.finished_status
    }
    return [driver for driver in driver_repo.get_drivers() if driver.id not in busy]


#Signed-in driver's current delivery with its order, or None
def get_current_delivery_for_driver(driver_id: int):
    delivery = get_driver_active_delivery(driver_id)
    if delivery is None:
        return None
    return get_delivery_details(delivery)


#Picking a driver and saving them happen together, so two restaurants cannot get the same driver
_assign_lock = Lock()


def assign_first_available_driver(order_id: int):
    """Gives a ready order the first available driver (lowest account id) and confirms them,
    creating the order's delivery if it has none. Returns the delivery with its order and driver."""
    with _assign_lock:
        delivery = get_active_delivery(order_id)
        if delivery is not None and delivery.driver_confirmed:
            raise ConflictError("Order already has a driver")

        order = get_order(order_id)
        if order.status != OrderStatus.ready:
            raise ConflictError(f"Order must be ready to assign a driver, it is {order.status}")

        # checked before creating the delivery, so no empty delivery is left behind
        available = get_available_drivers()
        if not available:
            raise ConflictError("No drivers are available right now, try again soon")

        if delivery is None:
            delivery = create_delivery(order_id)

        assign_driver(delivery.id, available[0].id)
        return get_delivery_details(confirm_driver(delivery.id))


#Delivery to show with an order: its active one, else its completed one. None if it has neither
def _delivery_to_show(deliveries):
    active = [d for d in deliveries if d.status not in DeliveryStatus.finished_status]
    completed = [d for d in deliveries if d.status == DeliveryStatus.completed]
    for group in (active, completed):
        if group:
            return max(group, key=lambda delivery: delivery.id)
    return None


def with_delivery(orders):
    """Returns each order with its delivery's id, step and driver (delivery is None when it has none)."""
    deliveries_by_order = {}
    for delivery in delivery_repo.get_deliveries():
        deliveries_by_order.setdefault(delivery.order_id, []).append(delivery)
    drivers = {driver.id: driver for driver in driver_repo.get_drivers()}

    tracked = []
    for order in orders:
        delivery = _delivery_to_show(deliveries_by_order.get(order.id, []))
        info = None
        if delivery is not None:
            info = {"id": delivery.id, "status": delivery.status, "driver": drivers.get(delivery.driver_id)}
        tracked.append({**order.model_dump(), "delivery": info})
    return tracked


#Sets an unconfirmed driver, step back to driver_assigned
def assign_driver(delivery_id: int, driver_id: int):
    delivery = get_delivery(delivery_id)

    if driver_repo.get_driver_by_id(driver_id) is None:
        raise NotFoundError("Driver not found")

    if delivery.status in DeliveryStatus.started_status:
        raise ConflictError(f"Cannot assign a driver to a delivery that is {delivery.status}")

    busy_with = get_driver_active_delivery(driver_id)
    if busy_with is not None and busy_with.id != delivery_id:
        raise ConflictError("Driver is already on another delivery")

    updated = delivery.model_copy(update={
        "driver_id": driver_id,
        "driver_confirmed": False,
        "status": DeliveryStatus.driver_assigned,
    })
    return _save_progress(delivery, updated)


#Confirms assigned driver before delivery starts
def confirm_driver(delivery_id: int):
    delivery = get_delivery(delivery_id)

    if delivery.driver_id is None:
        raise ConflictError("Delivery has no driver assigned to confirm")

    if delivery.status in DeliveryStatus.started_status:
        raise ConflictError(f"Cannot confirm a driver for a delivery that is {delivery.status}")

    if delivery.driver_confirmed and delivery.status == DeliveryStatus.driver_confirmed:
        return delivery

    updated = delivery.model_copy(update={"driver_confirmed": True, "status": DeliveryStatus.driver_confirmed})
    return _save_progress(delivery, updated)


#Moves delivery one step forward
def update_progress(delivery_id: int, new_status: str):
    delivery = get_delivery(delivery_id)

    if DeliveryStatus.next_status.get(delivery.status) != new_status:
        raise ConflictError(f"Cannot change delivery from {delivery.status} to {new_status}")

    _check_step_requirements(delivery, new_status)

    return _save_progress(delivery, delivery.model_copy(update={"status": new_status}))


#Completes delivery, order becomes received
def complete_delivery(delivery_id: int):
    return update_progress(delivery_id, DeliveryStatus.completed)


#Driver marks their own delivery delivered, 403 for anyone else's
def complete_delivery_as_driver(delivery_id: int, driver_id: int):
    delivery = get_delivery(delivery_id)
    if delivery.driver_id != driver_id:
        raise ForbiddenError("This delivery is not assigned to you")
    return complete_delivery(delivery_id)


#409 if the delivery lacks what the next step needs
def _check_step_requirements(delivery: Delivery, new_status: str):
    if new_status == DeliveryStatus.driver_assigned and delivery.driver_id is None:
        raise ConflictError("Delivery needs an assigned driver, assign one first")

    if new_status in (DeliveryStatus.driver_confirmed, DeliveryStatus.out_for_delivery):
        if delivery.driver_id is None or not delivery.driver_confirmed:
            raise ConflictError(f"Delivery needs a confirmed driver to move to {new_status}")


#Saves delivery and moves its order to match
def _save_progress(current: Delivery, updated: Delivery):
    """Saves the delivery and moves its order to the matching status.
    Everything is checked before writing, and if the order cannot be saved the delivery is put back,
    so a failed update leaves both unchanged"""
    order = get_order(current.order_id)

    if order.status != DeliveryStatus.order_status[current.status]:
        raise ConflictError(f"Delivery is {current.status} but its order is {order.status}")

    new_order_status = DeliveryStatus.order_status[updated.status]
    order_changes = new_order_status != order.status
    if order_changes:
        order_service.check_next_status(order, new_order_status)

    if delivery_repo.update_delivery(updated) is None:
        raise NotFoundError("Delivery not found")

    if order_changes:
        try:
            order_service.move_order_status(order, new_order_status)
        except Exception:
            delivery_repo.update_delivery(current)
            raise

    return updated
