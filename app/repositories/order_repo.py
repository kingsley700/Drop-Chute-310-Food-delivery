import json

from app.schemas.order import Order, OrderStatus

completed_filep = "data/orders/completed_orders.json"
current_filep = "data/orders/current_orders.json"

completed_status = [OrderStatus.received, OrderStatus.cancelled]

def _read_data(path):
    with open(path, "r", encoding="utf-8") as file:
        text = file.read().strip()
    return json.loads(text) if text else []


def _write_data(path, orders):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(orders, file, indent=2)


# Get orders, now from completed_orders and current_orders
# if an order is in both, then orders from completed take priority.
def get_orders():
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
    for order in get_orders():
        if order.id == order_id:
            return order
    return None



def get_orders_by_customer(customer_id: int):
    orders = [order for order in get_orders() if order.customer_id == customer_id]
    return sorted(orders, key=lambda order: order.created_at, reverse=True)


# new orders go into current_orders, makes sure all ids are unique
def create_order(order):
    records = _read_data(current_filep)
    all_records = records + _read_data(completed_filep)
    order_id = max((record["id"] for record in all_records), default=0) + 1

    order = Order(id=order_id, **order.model_dump(exclude={"id"}))
    records.append(order.model_dump(mode="json"))
    _write_data(current_filep, records)

    return order


# saves a changed order, finished ones are moved to completed file, returns None if order does not exist
def update_order(order):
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