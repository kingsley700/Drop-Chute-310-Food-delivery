from app.repositories import customer_repository
from app.schemas.driver import Driver

DRIVER_ROLE = "delivery"


def get_drivers():
    """Returns every active account with the delivery role as a driver, lowest account id first.
    Driver details come from the account, which deliveries link to by driver_id."""
    drivers = []
    for account in customer_repository.get_customers():
        if account.role == DRIVER_ROLE and account.is_active:
            drivers.append(Driver(id=account.id, name=account.name))
    return sorted(drivers, key=lambda driver: driver.id)


def get_driver_by_id(driver_id: int):
    for driver in get_drivers():
        if driver.id == driver_id:
            return driver
    return None
