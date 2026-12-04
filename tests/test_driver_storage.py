import json

import pytest

from app.repositories import driver_repo
from app.schemas.driver import Driver

SAMPLE_DRIVERS = [
    {"id": 1, "name": "Dana Lee", "phone_number": "250-555-0101"},
    {"id": 2, "name": "Marcus Bell", "phone_number": "250-555-0102"},
]


@pytest.fixture
def drivers_file(tmp_path, monkeypatch):
    path = tmp_path / "drivers.json"
    path.write_text(json.dumps(SAMPLE_DRIVERS))
    monkeypatch.setattr(driver_repo, "filep", str(path))
    return path


def test_get_drivers_reads_all_from_file(drivers_file):
    drivers = driver_repo.get_drivers()

    assert [driver.id for driver in drivers] == [1, 2]
    assert all(isinstance(driver, Driver) for driver in drivers)


def test_get_driver_by_id_returns_driver(drivers_file):
    driver = driver_repo.get_driver_by_id(2)

    assert driver.name == "Marcus Bell"
    assert driver.phone_number == "250-555-0102"


def test_get_driver_by_id_unknown_returns_none(drivers_file):
    assert driver_repo.get_driver_by_id(99) is None


def test_empty_file_returns_no_drivers(drivers_file):
    drivers_file.write_text("")

    assert driver_repo.get_drivers() == []


def test_sample_drivers_file_has_drivers_to_assign():
    # Real data file ships with a few drivers so one can be assigned
    drivers = driver_repo.get_drivers()

    assert len(drivers) >= 3
    assert len({driver.id for driver in drivers}) == len(drivers)
