from app.exceptions import ConflictError, NotFoundError
from app.repositories import customer_repository, delivery_repo, order_repo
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


#Account with the delivery role, or None
def get_driver(driver_id: int):
    account = customer_repository.get_customer_by_id(driver_id)
    if account is None or account.role != "delivery":
        return None
    return account


#Delivery with its order and driver
def get_delivery_details(delivery: Delivery):
    driver = None
    if delivery.driver_id is not None:
        account = get_driver(delivery.driver_id)
        if account is not None:
            driver = {"id": account.id, "name": account.name}
    return {**delivery.model_dump(), "order": get_order(delivery.order_id), "driver": driver}


#New delivery for a ready order, one active per order
def create_delivery(order_id: int):
    order = get_order(order_id)

    if order.status != OrderStatus.ready:
        raise ConflictError(f"Order must be ready to create a delivery, it is {order.status}")

    if get_active_delivery(order_id) is not None:
        raise ConflictError("Order already has an active delivery")

    return delivery_repo.create_delivery(Delivery(id=0, order_id=order_id, status=DeliveryStatus.created))


#Sets an unconfirmed driver, step back to driver_assigned
def assign_driver(delivery_id: int, driver_id: int):
    delivery = get_delivery(delivery_id)

    if get_driver(driver_id) is None:
        raise NotFoundError("Driver not found")

    if delivery.status in DeliveryStatus.started_status:
        raise ConflictError(f"Cannot assign a driver to a delivery that is {delivery.status}")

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
