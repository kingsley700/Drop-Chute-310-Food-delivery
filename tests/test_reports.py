import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories import customer_repository, order_repo, restaurant_repository
from app.tokens import create_access_token
from app.schemas.order import OrderStatus

client = TestClient(app)

PIZZA = "11111111-1111-4111-8111-111111111111"
BURGER = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"
REVENUE = "/reports/revenue"
ITEMS = "/reports/most-ordered-items"
STATUS_COUNTS = "/reports/order-status-counts"


def make_order(order_id, restaurant_id, name, status, items):
    """items: name, price, quantity"""
    subtotal = round(sum(price * qty for _, price, qty in items), 2)
    return {
        "id": order_id, "customer_id": 1, "restaurant_id": restaurant_id,
        "items": [{"name": n, "price": p, "quantity": q} for n, p, q in items],
        "subtotal": subtotal, "tax": round(subtotal * 0.12, 2), "total": round(subtotal * 1.12, 2),
        "transaction_id": f"t{order_id}", "created_at": f"2026-11-0{order_id}T12:00:00",
        "status": status, "restaurant_name": name, "delivery_address": "1 Test St",        
    }


# Pizza Place = 20 + 15 = 35, Burger Place = 24 + 11 = 35
# Order 4 is cancelled, order 5 is processing, order 6 is ready.
SAMPLE_ORDERS = [
    make_order(1, PIZZA, "Pizza Place", "received", [("Pizza", 10.0, 2)]),
    make_order(2, PIZZA, "Pizza Place", "received", [("Pizza", 10.0, 1), ("Pop", 2.5, 2)]),
    make_order(3, BURGER, "Burger Place", "received", [("Burger", 12.0, 2), ("Pop", 5.5, 2)]),
    make_order(4, BURGER, "Burger Place", "cancelled", [("Burger", 12.0, 10)]),
    make_order(5, PIZZA, "Pizza Place", "processing", [("Pizza", 10.0, 5)]),
    make_order(6, PIZZA, "Pizza Place", "ready", [("Pizza", 10.0, 4)]),
]


COMPLETED_STATUSES = ("received", "cancelled")


@pytest.fixture
def orders_file(tmp_path, monkeypatch):
    customers = tmp_path / "customers.json"
    restaurants = tmp_path / "restaurants.json"
    current = tmp_path / "current_orders.json"
    completed = tmp_path / "completed_orders.json"
    customers.write_text("[]", encoding="utf-8")
    restaurants.write_text(json.dumps([
        {"id": PIZZA, "name": "Pizza Place", "cuisine": "Italian", "items": [], "owner_id": 1},
        {"id": BURGER, "name": "Burger Place", "cuisine": "Burgers", "items": [], "owner_id": 1},
        {"id": OTHER, "name": "Other Restaurant", "cuisine": "Other", "items": [], "owner_id": 2}
    ]), encoding="utf-8")

    monkeypatch.setattr(customer_repository, "filep", str(customers))
    monkeypatch.setattr(restaurant_repository, "filep", str(restaurants))
    monkeypatch.setattr(order_repo, "current_filep", str(current))
    monkeypatch.setattr(order_repo, "completed_filep", str(completed))

    files = (current, completed)
    write_orders(files, SAMPLE_ORDERS)
    customer_repository.create_customer("Rita Report", "rita@example.com", "hash", "1 Test St", role="restaurant")
    return files


def auth(customer_id=1):
    return {"Authorization": "Bearer " + create_access_token(customer_id)}


# received/cancelled orders go in the completed file, the rest in current, like the real app
def write_orders(files, orders):
    current, completed = files
    completed.write_text(json.dumps([o for o in orders if o["status"] in COMPLETED_STATUSES]), encoding="utf-8")
    current.write_text(json.dumps([o for o in orders if o["status"] not in COMPLETED_STATUSES]), encoding="utf-8")


# revenue tests
def test_revenue_uses_recieved_only(orders_file):
    response = client.get(REVENUE, headers=auth())

    assert response.status_code == 200
    # since both are $35, sort by name A-Z
    assert response.json() == [
        {"restaurant_id": BURGER, "restaurant_name": "Burger Place", "revenue": 35.0},
        {"restaurant_id": PIZZA, "restaurant_name": "Pizza Place", "revenue": 35.0},
    ]


def test_revenue_sorted_high_to_low(orders_file):
    write_orders(orders_file, SAMPLE_ORDERS + [make_order(7, PIZZA, "Pizza Place", "received", [("Pizza", 10.0, 1)])])

    rows = client.get(REVENUE, headers=auth()).json()

    assert [(r["restaurant_name"], r["revenue"]) for r in rows] == [("Pizza Place", 45.0), ("Burger Place", 35.0)]


# most-ordered items
def test_most_ordered_items_is_recieved_only(orders_file):
    rows = client.get(ITEMS, headers=auth()).json()

    assert [(r["item_name"], r["restaurant_name"], r["quantity"]) for r in rows] == [
        ("Pizza", "Pizza Place", 3),    # 2 + 1; processing order 5 and ready order 6 not counted
        ("Burger", "Burger Place", 2),  # cancelled order 4 not counted; tie at 2 -> item name A-Z
        ("Pop", "Burger Place", 2),     # same item name -> restaurant name A-Z
        ("Pop", "Pizza Place", 2),      # Pop kept separate per restaurant
    ]


# empty data
def test_reports_empty_with_no_orders(orders_file):
    write_orders(orders_file, [])

    assert client.get(REVENUE, headers=auth()).json() == []
    assert client.get(ITEMS, headers=auth()).json() == []


def test_reports_empty_with_no_received_orders(orders_file):
    write_orders(orders_file, [order for order in SAMPLE_ORDERS if order["status"] != "received"])

    assert client.get(REVENUE, headers=auth()).json() == []
    assert client.get(ITEMS, headers=auth()).json() == []


# auth
@pytest.mark.parametrize("path", [REVENUE, ITEMS, STATUS_COUNTS])
def test_reports_need_sign_in(orders_file, path):
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("path", [REVENUE, ITEMS, STATUS_COUNTS])
def test_reports_need_restaurant_role(orders_file, path):
    customer_repository.create_customer("Cal Customer", "cal@example.com", "hash", "2 Test St")  # id 2, plain customer
    assert client.get(path, headers=auth(2)).status_code == 403


# order counts
def test_order_status_counts(orders_file):
    response = client.get(STATUS_COUNTS, headers=auth())

    assert response.status_code == 200
    # both files counted
    assert response.json() == [
        {"status": "processing", "count": 1},
        {"status": "in_progress", "count": 0},
        {"status": "ready", "count": 1},
        {"status": "out_for_delivery", "count": 0},
        {"status": "received", "count": 3},
        {"status": "cancelled", "count": 1},
    ]


def test_order_status_can_do_0(orders_file):
    write_orders(orders_file, [])

    rows = client.get(STATUS_COUNTS, headers=auth()).json()

    #every status still listed
    assert [r["status"] for r in rows] == OrderStatus.all_order_status
    assert [r["count"] for r in rows] == [0] * len(OrderStatus.all_order_status)


def test_reports_are_read_only(orders_file):
    before = [file.read_text(encoding="utf-8") for file in orders_file]

    for path in (REVENUE, ITEMS, STATUS_COUNTS):
        assert client.get(path, headers=auth()).status_code == 200

    assert [file.read_text(encoding="utf-8") for file in orders_file] == before