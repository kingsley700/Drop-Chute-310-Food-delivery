import importlib
import json

import pytest

from app.repositories import delivery_repo
from app.schemas.delivery import Delivery, DeliveryStatus


@pytest.fixture
def deliveries_file(tmp_path, monkeypatch):
    path = tmp_path / "deliveries.json"
    path.write_text("[]")
    monkeypatch.setattr(delivery_repo, "filep", str(path))
    return path


def new_delivery(order_id):
    return Delivery(id=0, order_id=order_id)


def test_create_delivery_saves_to_file(deliveries_file):
    delivery = delivery_repo.create_delivery(new_delivery(5))

    assert delivery.id == 1
    assert delivery.order_id == 5
    assert delivery.status == DeliveryStatus.created
    assert delivery.driver_id is None
    assert [record["id"] for record in json.loads(deliveries_file.read_text())] == [1]


def test_ids_are_unique_and_increase(deliveries_file):
    first = delivery_repo.create_delivery(new_delivery(1))
    second = delivery_repo.create_delivery(new_delivery(2))

    assert (first.id, second.id) == (1, 2)


def test_ids_continue_from_highest_saved_id(deliveries_file):
    deliveries_file.write_text(json.dumps([new_delivery(1).model_copy(update={"id": 7}).model_dump(mode="json")]))

    assert delivery_repo.create_delivery(new_delivery(2)).id == 8


def test_empty_file_is_treated_as_no_deliveries(deliveries_file):
    deliveries_file.write_text("")

    assert delivery_repo.get_deliveries() == []
    assert delivery_repo.create_delivery(new_delivery(1)).id == 1


def test_get_delivery_by_id(deliveries_file):
    delivery_repo.create_delivery(new_delivery(1))
    second = delivery_repo.create_delivery(new_delivery(2))

    assert delivery_repo.get_delivery_by_id(second.id) == second
    assert delivery_repo.get_delivery_by_id(999) is None


def test_get_deliveries_by_order(deliveries_file):
    first = delivery_repo.create_delivery(new_delivery(1))
    delivery_repo.create_delivery(new_delivery(2))

    assert delivery_repo.get_deliveries_by_order(1) == [first]
    assert delivery_repo.get_deliveries_by_order(999) == []


def test_deliveries_can_be_retrieved_after_restart(deliveries_file, monkeypatch):
    created = delivery_repo.create_delivery(new_delivery(3))

    # reloading the module drops anything held in memory, like restarting the app
    importlib.reload(delivery_repo)
    monkeypatch.setattr(delivery_repo, "filep", str(deliveries_file))

    assert delivery_repo.get_delivery_by_id(created.id) == created
