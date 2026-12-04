import json

from app.schemas.driver import Driver

filep = "data/drivers.json"


def _read_data():
    with open(filep, "r", encoding="utf-8") as file:
        text = file.read().strip()
    return json.loads(text) if text else []


def get_drivers():
    return [Driver(**record) for record in _read_data()]


def get_driver_by_id(driver_id: int):
    for driver in get_drivers():
        if driver.id == driver_id:
            return driver
    return None
