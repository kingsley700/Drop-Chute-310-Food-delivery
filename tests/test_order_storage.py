import json
import pytest
from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.order import Order, OrderStatus
from types import SimpleNamespace
from app.repositories import order_repo, customer_repository
from app.tokens import create_access_token

client = TestClient(app)
AUTH = {"Authorization": "Bearer " + create_access_token(1)}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    current.write_text("[]")
    completed.write_text("[]")

    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))
    monkeypatch.setattr(customer_repository, "get_customer_by_id", lambda id: SimpleNamespace(id=id, is_active=True))
    return current, completed


def create_order():
    return order_repo.create_order(Order(
        id=0, customer_id=1, restaurant_id=uuid4(), items=[],
        subtotal=10.0, tax=1.12, total=11.2, transaction_id="abc"
    ))


def saved_ids(file):
    return [record["id"] for record in json.loads(file.read_text())]


def test_finished_order_moves_to_completed(setup):
    current, completed = setup
    order = create_order()
    assert saved_ids(current) == [order.id]

    order.status = OrderStatus.in_progress
    order_repo.update_order(order)
    assert saved_ids(current) == [order.id]
    assert saved_ids(completed) == []

    order.status = OrderStatus.received
    order_repo.update_order(order)
    assert saved_ids(current) == []
    assert saved_ids(completed) == [order.id]

    assert client.get(f"/order/customers/1/orders/{order.id}", headers=AUTH).json()["status"] == OrderStatus.received
    assert len(client.get("/order/customers/1/orders", headers=AUTH).json()) == 1
    assert create_order().id == order.id + 1


def test_failed_move_keeps_in_current(setup, monkeypatch):
    current, completed = setup
    order = create_order()
    write_data = order_repo._write_data

    def failed_write(path, orders):
        if path == str(completed):
            raise OSError("Save failed")
        write_data(path, orders)

    monkeypatch.setattr(order_repo, "_write_data", failed_write)
    order.status = OrderStatus.cancelled

    with pytest.raises(OSError):
        order_repo.update_order(order)

    assert saved_ids(current) == [order.id]
    assert saved_ids(completed) == []


def test_order_in_both_files_is_returned_once(setup):
    current, completed = setup
    order = {
        "id": 1, "customer_id": 1, "restaurant_id": str(uuid4()),
        "items": [{"name": "Burger", "price": 10.0, "quantity": 1}],
        "subtotal": 10.0, "tax": 1.2, "total": 11.2, "transaction_id": "abc",
        "created_at": "2026-01-01T12:00:00", "status": "out_for_delivery"
    }
    current.write_text(json.dumps([order]))
    completed.write_text(json.dumps([{**order, "status": "cancelled"}]))

    orders = order_repo.get_orders()
    assert len(orders) == 1
    assert orders[0].status == OrderStatus.cancelled
    assert order_repo.update_order(Order(**{**order, "id": 999})) is None