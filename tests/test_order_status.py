import json
from uuid import uuid4

import pytest

from app.exceptions import ConflictError, NotFoundError
from app.repositories import order_repo
from app.schemas.order import Order, OrderStatus
from app.services import order_service


@pytest.fixture
def files(tmp_path, monkeypatch):
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    current.write_text("[]")
    completed.write_text("[]")

    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    return current, completed


def create_order(status=OrderStatus.processing):
    """saves a new order, then sets its starting status for the test"""
    order = order_repo.create_order(Order(
        id=0, customer_id=1, restaurant_id=uuid4(), items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc"
    ))
    if status != OrderStatus.processing:
        order.status = status
        order_repo.update_order(order)
    return order


def saved_status(order_id):
    return order_repo.get_order_by_id(order_id).status


# valid changes
def test_order_moves_through_every_status(files):
    current, completed = files
    order = create_order()

    for status in (OrderStatus.in_progress, OrderStatus.ready):
        assert order_service.change_order_status(order.id, status).status == status
        assert saved_status(order.id) == status

    # the delivery moves it the rest of the way
    for status in (OrderStatus.out_for_delivery, OrderStatus.received):
        order = order_service.move_order_status(order_repo.get_order_by_id(order.id), status)
        assert saved_status(order.id) == status

    # received orders are moved to the completed file
    assert json.loads(current.read_text()) == []
    assert [record["id"] for record in json.loads(completed.read_text())] == [order.id]


def test_in_progress_order_can_be_moved_to_ready(files):
    order = create_order(OrderStatus.in_progress)

    assert order_service.change_order_status(order.id, OrderStatus.ready).status == OrderStatus.ready
    assert saved_status(order.id) == OrderStatus.ready


# invalid changes
@pytest.mark.parametrize("start, new_status", [
    (OrderStatus.processing, OrderStatus.out_for_delivery),   # skips a step
    (OrderStatus.processing, OrderStatus.received),           # skips three steps
    (OrderStatus.processing, OrderStatus.ready),              # skips a step
    (OrderStatus.in_progress, OrderStatus.out_for_delivery),  # skips ready
    (OrderStatus.ready, OrderStatus.received),                # skips a step
    (OrderStatus.in_progress, OrderStatus.processing),        # backwards
    (OrderStatus.ready, OrderStatus.in_progress),             # backwards
    (OrderStatus.out_for_delivery, OrderStatus.ready),        # backwards
    (OrderStatus.processing, OrderStatus.processing),         # same status
    (OrderStatus.received, OrderStatus.processing),           # finished order
    (OrderStatus.cancelled, OrderStatus.processing),          # finished order
    (OrderStatus.processing, OrderStatus.cancelled),          # cancelling has its own rule (US 6.3)
    (OrderStatus.processing, "lost"),                         # unknown status
])
def test_invalid_change_is_rejected_and_order_unchanged(files, start, new_status):
    order = create_order(start)

    with pytest.raises(ConflictError):
        order_service.change_order_status(order.id, new_status)

    assert saved_status(order.id) == start


def test_missing_order_is_not_found(files):
    with pytest.raises(NotFoundError):
        order_service.change_order_status(999, OrderStatus.in_progress)