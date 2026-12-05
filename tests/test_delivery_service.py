import json
from uuid import uuid4

import pytest

from app.exceptions import ConflictError, NotFoundError
from app.repositories import customer_repository, delivery_repo, order_repo
from app.schemas.delivery import DeliveryStatus
from app.schemas.order import Order, OrderStatus
from app.services import delivery_service


#Drivers are accounts with the delivery role
ACCOUNTS = [
    {"id": 1, "name": "Vassi", "email": "vassi@gmail.com", "hashed_password": "x", "delivery_address": "1 St", "role": "delivery"},
    {"id": 2, "name": "Teppei", "email": "teppei@gmail.com", "hashed_password": "x", "delivery_address": "2 St", "role": "delivery"},
    {"id": 3, "name": "Cal Customer", "email": "cal@gmail.com", "hashed_password": "x", "delivery_address": "3 St", "role": "customer"},
]


@pytest.fixture
def files(tmp_path, monkeypatch):
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    deliveries = tmp_path / "deliveries.json"
    customers = tmp_path / "customers.json"
    for path in (current, completed, deliveries):
        path.write_text("[]")
    customers.write_text(json.dumps(ACCOUNTS))

    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries))
    monkeypatch.setattr(customer_repository, "filep", str(customers))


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


def test_finished_delivery_does_not_block_a_new_one(files):
    order = create_order()
    first = delivery_service.create_delivery(order.id)
    delivery_repo.update_delivery(first.model_copy(update={"status": DeliveryStatus.completed}))

    assert delivery_service.create_delivery(order.id).order_id == order.id


def test_missing_order_is_not_found(files):
    with pytest.raises(NotFoundError):
        delivery_service.create_delivery(999)

    assert delivery_repo.get_deliveries() == []


def create_delivery(status=DeliveryStatus.created):
    """creates a delivery for a ready order, then sets its status for the test"""
    delivery = delivery_service.create_delivery(create_order().id)
    if status != DeliveryStatus.created:
        delivery = delivery_repo.update_delivery(delivery.model_copy(update={"status": status}))
    return delivery


def test_driver_is_assigned_to_delivery(files):
    delivery = create_delivery()

    assigned = delivery_service.assign_driver(delivery.id, 2)

    assert assigned.driver_id == 2
    assert assigned.driver_confirmed is False
    # saved, not just returned
    assert delivery_repo.get_delivery_by_id(delivery.id) == assigned


def test_unknown_driver_is_not_found(files):
    delivery = create_delivery()

    with pytest.raises(NotFoundError):
        delivery_service.assign_driver(delivery.id, 999)

    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_account_without_delivery_role_is_not_a_driver(files):
    delivery = create_delivery()

    with pytest.raises(NotFoundError):
        delivery_service.assign_driver(delivery.id, 3)

    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_assign_to_unknown_delivery_is_not_found(files):
    with pytest.raises(NotFoundError):
        delivery_service.assign_driver(999, 1)


def test_assign_to_completed_delivery_is_rejected(files):
    delivery = create_delivery(DeliveryStatus.completed)

    with pytest.raises(ConflictError):
        delivery_service.assign_driver(delivery.id, 1)

    assert delivery_repo.get_delivery_by_id(delivery.id).driver_id is None


def test_reassigning_driver_resets_confirmation(files):
    delivery = create_delivery()
    delivery_service.assign_driver(delivery.id, 1)
    delivery_repo.update_delivery(delivery_repo.get_delivery_by_id(delivery.id).model_copy(update={"driver_confirmed": True}))

    reassigned = delivery_service.assign_driver(delivery.id, 2)

    assert reassigned.driver_id == 2
    assert reassigned.driver_confirmed is False


def test_get_delivery_unknown_is_not_found(files):
    with pytest.raises(NotFoundError):
        delivery_service.get_delivery(999)


def test_assigned_driver_is_confirmed(files):
    delivery = create_delivery()
    delivery_service.assign_driver(delivery.id, 1)

    confirmed = delivery_service.confirm_driver(delivery.id)

    assert confirmed.driver_id == 1
    assert confirmed.driver_confirmed is True
    assert delivery_repo.get_delivery_by_id(delivery.id) == confirmed


def test_confirm_without_driver_is_rejected(files):
    delivery = create_delivery()

    with pytest.raises(ConflictError):
        delivery_service.confirm_driver(delivery.id)

    assert delivery_repo.get_delivery_by_id(delivery.id).driver_confirmed is False


@pytest.mark.parametrize("status", [DeliveryStatus.out_for_delivery, DeliveryStatus.completed])
def test_confirm_after_delivery_started_is_rejected(files, status):
    delivery = create_delivery()
    delivery_service.assign_driver(delivery.id, 1)
    delivery_repo.update_delivery(delivery_repo.get_delivery_by_id(delivery.id).model_copy(update={"status": status}))

    with pytest.raises(ConflictError):
        delivery_service.confirm_driver(delivery.id)

    assert delivery_repo.get_delivery_by_id(delivery.id).driver_confirmed is False


def test_confirm_unknown_delivery_is_not_found(files):
    with pytest.raises(NotFoundError):
        delivery_service.confirm_driver(999)
