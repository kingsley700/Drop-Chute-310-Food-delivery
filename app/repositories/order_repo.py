import json
import os

from app.schemas.order import Order, OrderStatus

completed_filep = "data/orders/completed_orders.json"
current_filep = "data/orders/current_orders.json"

completed_status = [OrderStatus.received, OrderStatus.cancelled]

def _read_data(path):
    """Reads and returns JSON data from a file."""
    with open(path, "r", encoding="utf-8") as file:
        text = file.read().strip()
    return json.loads(text) if text else []


def _write_data(path, orders):
    """Writes orders to a JSON file. Writes to a temporary file first and then swaps it in,
    so a failed write leaves the old file untouched instead of a half-written one."""
    temp_path = path + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(orders, file, indent=2)
        os.replace(temp_path, path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def get_orders():
    """Returns all orders, prioritizing completed records when IDs overlap."""
    completed = []
    completed_ids = []
    for record in _read_data(completed_filep):
        completed.append(Order(**record))
        completed_ids.append(record["id"])
    current = []
    for record in _read_data(current_filep):
        if record["id"] not in completed_ids:
            current.append(Order(**record))
    return current + completed


def get_order_by_id(order_id: int):
    """Returns an order by ID, or None if it does not exist."""
    for order in get_orders():
        if order.id == order_id:
            return order
    return None



def get_orders_by_customer(customer_id: int):
    """Returns a customer's orders sorted from newest to oldest."""
    orders = [order for order in get_orders() if order.customer_id == customer_id]
    return sorted(orders, key=lambda order: order.created_at, reverse=True)


def create_order(order):
    """Creates an order with a unique ID and saves it to current orders."""
    records = _read_data(current_filep)
    all_records = records + _read_data(completed_filep)
    order_id = max((record["id"] for record in all_records), default=0) + 1

    order = Order(id=order_id, **order.model_dump(exclude={"id"}))
    records.append(order.model_dump(mode="json"))
    _write_data(current_filep, records)

    return order


def delete_order(order_id: int):
    """Removes an order from current orders. Only used to undo an order that was just created.
    Returns True if it was removed."""
    records = _read_data(current_filep)
    remaining = [record for record in records if record["id"] != order_id]
    if len(remaining) == len(records):
        return False
    _write_data(current_filep, remaining)
    return True


def update_order(order):
    """Updates an order, moving completed orders to the completed file.
    Returns None if the order does not exist or cannot be updated.
    """
    current = _read_data(current_filep)
    completed = _read_data(completed_filep)
    record = order.model_dump(mode="json")

    # copy each file excluding this specific order, note which file its found in
    current_without_order = []
    in_current = False
    for existing_record in current:
        if existing_record["id"] == order.id:
            in_current = True
        else:
            current_without_order.append(existing_record)

    completed_without_order = []
    in_completed = False
    for existing_record in completed:
        if existing_record["id"] == order.id:
            in_completed = True
        else:
            completed_without_order.append(existing_record)

    if not in_current and not in_completed:
        return None

    # write to completed, then remove from current so the order is never missing
    if order.status in completed_status:
        completed_without_order.append(record)
        _write_data(completed_filep, completed_without_order)
        if in_current:
            _write_data(current_filep, current_without_order)
        return order

    # stilll active so it can only be updated in the current file
    if not in_current:
        return None
    current_without_order.append(record)
    _write_data(current_filep, current_without_order)
    return order