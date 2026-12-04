import json

from app.schemas.delivery import Delivery

filep = "data/deliveries.json"


def _read_data():
    with open(filep, "r", encoding="utf-8") as file:
        text = file.read().strip()
    return json.loads(text) if text else []


def _write_data(deliveries):
    with open(filep, "w", encoding="utf-8") as file:
        json.dump(deliveries, file, indent=2)


def get_deliveries():
    return [Delivery(**record) for record in _read_data()]


def get_delivery_by_id(delivery_id: int):
    for delivery in get_deliveries():
        if delivery.id == delivery_id:
            return delivery
    return None


def get_deliveries_by_order(order_id: int):
    return [delivery for delivery in get_deliveries() if delivery.order_id == order_id]


#New id is one more than highest saved id, ids stay stable after restart
def create_delivery(delivery):
    records = _read_data()
    delivery_id = max((record["id"] for record in records), default=0) + 1

    delivery = Delivery(id=delivery_id, **delivery.model_dump(exclude={"id"}))
    records.append(delivery.model_dump(mode="json"))
    _write_data(records)

    return delivery


#Replaces saved record with the same id, returns None if none
def update_delivery(delivery):
    records = _read_data()
    for index, record in enumerate(records):
        if record["id"] == delivery.id:
            records[index] = delivery.model_dump(mode="json")
            _write_data(records)
            return delivery
    return None
