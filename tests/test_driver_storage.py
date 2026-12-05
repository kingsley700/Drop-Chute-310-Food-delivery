import pytest

from app.repositories import customer_repository, driver_repo
from app.schemas.driver import Driver


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    path = tmp_path / "customers.json"
    path.write_text("[]")
    monkeypatch.setattr(customer_repository, "filep", str(path))
    customer_repository.create_customer("Cal Customer", "cal@example.com", "x", "1 St")                    # 1
    customer_repository.create_customer("Dana Lee", "dana@example.com", "x", "2 St", role="delivery")      # 2
    customer_repository.create_customer("Sam Owner", "sam@example.com", "x", "3 St", role="restaurant")   # 3
    customer_repository.create_customer("Marcus Bell", "marcus@example.com", "x", "4 St", role="delivery")  # 4
    return path


def test_drivers_are_delivery_accounts(accounts):
    drivers = driver_repo.get_drivers()

    assert drivers == [Driver(id=2, name="Dana Lee"), Driver(id=4, name="Marcus Bell")]


def test_deactivated_delivery_account_is_not_a_driver(accounts):
    customer_repository.deactivate_customer(2)

    assert [driver.id for driver in driver_repo.get_drivers()] == [4]
    assert driver_repo.get_driver_by_id(2) is None


def test_get_driver_by_id_returns_driver(accounts):
    assert driver_repo.get_driver_by_id(4) == Driver(id=4, name="Marcus Bell")


def test_non_driver_account_is_not_a_driver(accounts):
    assert driver_repo.get_driver_by_id(1) is None
    assert driver_repo.get_driver_by_id(3) is None
    assert driver_repo.get_driver_by_id(99) is None


def test_no_delivery_accounts_means_no_drivers(accounts):
    accounts.write_text("[]")

    assert driver_repo.get_drivers() == []
