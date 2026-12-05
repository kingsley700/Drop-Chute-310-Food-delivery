
from uuid import UUID
from app.repositories import restaurant_repository
from app.schemas.restaurantschemas import RestaurantCreate, RestaurantItem
from app.exceptions import ConflictError, NotFoundError, ForbiddenError


def get_restaurants():
    """Returns all restaurants."""
    return restaurant_repository.get_restaurants()


def get_restaurant_by_id(restaurant_id: UUID):
    """Returns a restaurant based on ID."""
    restaurant = restaurant_repository.get_restaurant_by_id(restaurant_id)

    if restaurant is None:
        raise NotFoundError("Restaurant not found")

    return restaurant


def check_restaurant_owner(restaurant: dict, owner_id: int):
    """Checks whether the customer owns the restaurant."""
    if restaurant.get("owner_id") != owner_id:
        raise ForbiddenError("You do not have access to this restaurant")


def get_restaurants_by_owner(owner_id: int):
    """Returns the restaurants created by this customer."""
    return restaurant_repository.get_restaurants_by_owner(owner_id)


def create_restaurant(restaurant: RestaurantCreate, owner_id: int | None = None):
    """Creates a restaurant and assigns a permanent UUID. owner_id is the customer who created it.
    Each account can only own 1 restaurant"""
    data = restaurant.model_dump()
    if owner_id is not None:
        if restaurant_repository.get_restaurants_by_owner(owner_id):
            raise ConflictError("This account already has a restaurant")
        data["owner_id"] = owner_id
    return restaurant_repository.create_restaurant(data)


def update_restaurant(restaurant_id: UUID, name: str | None = None, cuisine: str | None = None):
    """Updates a restaurant and returns the updated restaurant."""
    restaurant = restaurant_repository.update_restaurant(restaurant_id, name, cuisine)

    if restaurant is None:
        raise NotFoundError("Restaurant not found")

    return restaurant


def delete_restaurant(restaurant_id: UUID):
    """Cancels current orders before deleting a restaurant."""
    from app.services import order_service

    get_restaurant_by_id(restaurant_id)
    order_service.cancel_restaurant_orders(restaurant_id)

    result = restaurant_repository.delete_restaurant(restaurant_id)

    if result is False:
        raise NotFoundError("Restaurant not found")

    return result


def add_restaurant_items(restaurant_id: UUID, item: RestaurantItem):
    """Adds a menu item to a restaurant. Item names are unique within restaurant."""
    restaurant = get_restaurant_by_id(restaurant_id)

    new_name = item.name.strip().lower()
    for existing in restaurant.get("items", []):
        if existing["name"].strip().lower() == new_name:
            raise ConflictError(f"{item.name.strip()} is already on the menu")

    result = restaurant_repository.add_restaurant_items(
        restaurant_id, item.model_dump()
    )

    if result is None:
        raise NotFoundError("Restaurant not found")

    return result


def update_restaurant_item(
    restaurant_id: UUID,
    item_name: str,
    new_name: str | None = None,
    price: float | None = None,
    description: str | None = None,
    available: bool | None = None,
):
    """Updates a menu item's name, price, description, or availability.
    New name must not match another item on the same menu."""
    restaurant = get_restaurant_by_id(restaurant_id)

    if new_name is not None:
        wanted = new_name.strip().lower()
        for existing in restaurant.get("items", []):
            if existing["name"] == item_name:
                continue
            if existing["name"].strip().lower() == wanted:
                raise ConflictError(f"{new_name.strip()} is already on the menu")

    result = restaurant_repository.update_restaurant_item(
        restaurant_id, item_name, new_name, price, description, available
    )

    if result is None:
        raise NotFoundError("Restaurant or menu item not found")

    return result


def delete_restaurant_item(restaurant_id: UUID, item_name: str):
    """Deletes a menu item from a restaurant."""
    get_restaurant_by_id(restaurant_id)

    result = restaurant_repository.delete_restaurant_item(restaurant_id, item_name)

    if result is False:
        raise NotFoundError("Restaurant or menu item not found")

    return result


def get_restaurant_by_name(name: str):
    """Returns a restaurant based on name."""
    return restaurant_repository.get_restaurant_by_name(name)
