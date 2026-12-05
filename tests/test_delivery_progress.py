import json
from uuid import uuid4

import pytest

from app.exceptions import ConflictError
from app.repositories import customer_repository, delivery_repo, order_repo
from app.schemas.delivery import DeliveryStatus
from app.schemas.order import Order, OrderStatus
from app.services import delivery_service

DRIVERS = [{"id": 1, "name": "Vassi", "email": "vassi@gmail.com", "hashed_password": "x", "delivery_address": "1 St", "role": "delivery"}]


@pytest.fixture(autouse=True)
def files(tmp_path, monkeypatch):
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    deliveries = tmp_path / "deliveries.json"
    customers = tmp_path / "customers.json"
    for path in (current, completed, deliveries):
        path.write_text("[]")
    customers.write_text(json.dumps(DRIVERS))

    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries))
    monkeypatch.setattr(customer_repository, "filep", str(customers))
    return {"current": current, "completed": completed}


def create_delivery():
    """a new delivery for a ready order"""
    order = order_repo.create_order(
        Order(
            id=0,
            customer_id=1,
            restaurant_id=uuid4(),
            items=[],
            subtotal=10.0,
            tax=1.2,
            total=11.2,
            transaction_id="abc",
        )
    )
    order.status = OrderStatus.ready
    order_repo.update_order(order)
    return delivery_service.create_delivery(order.id)


def out_for_delivery():
    delivery = create_delivery()
    delivery_service.assign_driver(delivery.id, 1)
    delivery_service.confirm_driver(delivery.id)
    return delivery_service.update_progress(
        delivery.id, DeliveryStatus.out_for_delivery
    )


def saved(delivery):
    """the saved delivery and the saved status of its order"""
    delivery = delivery_repo.get_delivery_by_id(delivery.id)
    return delivery, order_repo.get_order_by_id(delivery.order_id).status


def test_order_follows_the_delivery_through_every_step(files):
    delivery = create_delivery()
    steps = [
        (
            lambda: delivery_service.assign_driver(delivery.id, 1),
            DeliveryStatus.driver_assigned,
        ),
        (
            lambda: delivery_service.confirm_driver(delivery.id),
            DeliveryStatus.driver_confirmed,
        ),
        (
            lambda: delivery_service.update_progress(
                delivery.id, DeliveryStatus.out_for_delivery
            ),
            DeliveryStatus.out_for_delivery,
        ),
        (
            lambda: delivery_service.complete_delivery(delivery.id),
            DeliveryStatus.completed,
        ),
    ]

    for step, expected in steps:
        assert step().status == expected
        current, order_status = saved(delivery)
        assert order_status == DeliveryStatus.order_status[current.status]

    # Received order moves to completed orders
    assert [o["id"] for o in json.loads(files["completed"].read_text())] == [
        delivery.order_id
    ]
    assert json.loads(files["current"].read_text()) == []


def test_order_out_of_step_with_its_delivery_is_rejected_without_writing():
    delivery = create_delivery()
    delivery_service.assign_driver(delivery.id, 1)
    delivery_service.confirm_driver(delivery.id)
    # someone else already moved the order
    order = order_repo.get_order_by_id(delivery.order_id)
    order_repo.update_order(
        order.model_copy(update={"status": OrderStatus.out_for_delivery})
    )

    with pytest.raises(ConflictError):
        delivery_service.update_progress(delivery.id, DeliveryStatus.out_for_delivery)

    assert saved(delivery)[0].status == DeliveryStatus.driver_confirmed


def test_failed_order_write_puts_the_delivery_back(monkeypatch, files):
    delivery = out_for_delivery()
    before = saved(delivery)

    def broken_write(order):
        raise OSError("disk full")

    monkeypatch.setattr(order_repo, "update_order", broken_write)

    with pytest.raises(OSError):
        delivery_service.complete_delivery(delivery.id)

    assert saved(delivery) == before
    assert json.loads(files["completed"].read_text()) == []


def test_delivery_for_order_is_the_active_one_then_the_latest():
    delivery = out_for_delivery()
    assert delivery_service.get_delivery_for_order(delivery.order_id).id == delivery.id

    delivery_service.complete_delivery(delivery.id)
    assert (
        delivery_service.get_delivery_for_order(delivery.order_id).status
        == DeliveryStatus.completed
    )
