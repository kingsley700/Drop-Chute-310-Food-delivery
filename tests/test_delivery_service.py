from uuid import uuid4

import pytest

from app.exceptions import ConflictError, NotFoundError
from app.repositories import delivery_repo, order_repo
from app.schemas.delivery import DeliveryStatus
from app.schemas.order import Order, OrderStatus
from app.services import delivery_service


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


def create_order(status=OrderStatus.ready):
    """saves a new order, then sets its status for the test"""
    order = order_repo.create_order(Order(
        id=0, customer_id=1, restaurant_id=uuid4(), items=[],
        subtotal=10.0, tax=1.2, total=11.2, transaction_id="abc"
    ))
    order.status = status
    order_repo.update_order(order)
    return order


def test_delivery_created_for_ready_order(files):
    order = create_order()

    delivery = delivery_service.create_delivery(order.id)

    assert delivery.order_id == order.id
    assert delivery.status == DeliveryStatus.created
    assert delivery.driver_id is None
    assert delivery_repo.get_deliveries_by_order(order.id) == [delivery]


@pytest.mark.parametrize("status", [
    OrderStatus.processing,
    OrderStatus.in_progress,
    OrderStatus.out_for_delivery,
    OrderStatus.received,
    OrderStatus.cancelled,
])
def test_order_not_ready_is_rejected(files, status):
    order = create_order(status)

    with pytest.raises(ConflictError):
        delivery_service.create_delivery(order.id)

    assert delivery_repo.get_deliveries() == []


def test_second_active_delivery_is_rejected(files):
    order = create_order()
    first = delivery_service.create_delivery(order.id)

    with pytest.raises(ConflictError):
        delivery_service.create_delivery(order.id)

    assert delivery_repo.get_deliveries() == [first]


def test_finished_delivery_does_not_block_a_new_one(files, monkeypatch):
    order = create_order()
    delivery_service.create_delivery(order.id)
    #Pretend "created" is a finished status, until later stories add real ones
    monkeypatch.setattr(DeliveryStatus, "finished_status", [DeliveryStatus.created])

    assert delivery_service.create_delivery(order.id).order_id == order.id


def test_missing_order_is_not_found(files):
    with pytest.raises(NotFoundError):
        delivery_service.create_delivery(999)

    assert delivery_repo.get_deliveries() == []
