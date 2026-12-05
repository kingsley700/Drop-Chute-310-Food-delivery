import json
from uuid import uuid4

import pytest

from app.exceptions import ConflictError, ForbiddenError
from app.repositories import delivery_repo, order_repo
from app.schemas.delivery import Delivery, DeliveryStatus
from app.schemas.order import Order, OrderStatus
from app.services import delivery_service, order_service


@pytest.fixture
def files(tmp_path, monkeypatch):
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    deliveries = tmp_path / "deliveries.json"
    for path in (current, completed, deliveries):
        path.write_text("[]")

    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries))
    return current, completed


def create_order(status=OrderStatus.processing):
    """saves a new order for customer 1, then sets its status for the test"""
    order = order_repo.create_order(Order(
        id=0, customer_id=1, restaurant_id=uuid4(), items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc"
    ))
    if status != OrderStatus.processing:
        order.status = status
        order_repo.update_order(order)
    return order


def create_delivery(order, status=DeliveryStatus.out_for_delivery):
    """saves a delivery for the order with a confirmed driver"""
    return delivery_repo.create_delivery(Delivery(
        id=0, order_id=order.id, driver_id=1, driver_confirmed=True, status=status
    ))


def saved_status(order_id):
    return order_repo.get_order_by_id(order_id).status


@pytest.mark.parametrize("status", OrderStatus.cancellable_status)
def test_eligible_order_is_cancelled_and_moved_to_completed(files, status):
    current, completed = files
    order = create_order(status)

    assert order_service.cancel_order(1, order.id).status == OrderStatus.cancelled

    assert saved_status(order.id) == OrderStatus.cancelled
    assert json.loads(current.read_text()) == []
    assert [record["id"] for record in json.loads(completed.read_text())] == [order.id]


@pytest.mark.parametrize("status", [OrderStatus.received, OrderStatus.cancelled])
def test_finished_order_cannot_be_cancelled(files, status):
    order = create_order(status)

    with pytest.raises(ConflictError):
        order_service.cancel_order(1, order.id)

    assert saved_status(order.id) == status


def test_another_customers_order_is_rejected(files):
    order = create_order()

    with pytest.raises(ForbiddenError):
        order_service.cancel_order(2, order.id)

    assert saved_status(order.id) == OrderStatus.processing


def test_active_delivery_is_closed_and_cannot_move_again(files):
    order = create_order(OrderStatus.out_for_delivery)
    delivery = create_delivery(order)

    order_service.cancel_order(1, order.id)

    assert delivery_repo.get_delivery_by_id(delivery.id).status == DeliveryStatus.cancelled
    assert delivery_service.get_active_delivery(order.id) is None
    # a cancelled delivery is finished: no more steps, and its driver cannot be changed
    with pytest.raises(ConflictError):
        delivery_service.complete_delivery(delivery.id)
    with pytest.raises(ConflictError):
        delivery_service.confirm_driver(delivery.id)


def test_failed_save_leaves_order_and_delivery_unchanged(files, monkeypatch):
    order = create_order(OrderStatus.out_for_delivery)
    delivery = create_delivery(order)
    monkeypatch.setattr(order_repo, "update_order", lambda order: None)

    with pytest.raises(ConflictError):
        order_service.cancel_order(1, order.id)

    assert saved_status(order.id) == OrderStatus.out_for_delivery
    assert delivery_repo.get_delivery_by_id(delivery.id).status == DeliveryStatus.out_for_delivery
