from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.services.auth_service import require_roles
from app.schemas.customerschema import Customer
from app.services.restaurant_services import *
from app.schemas.restaurantschemas import *


router = APIRouter(prefix="/restaurants", tags=["restaurants"])

NOT_SIGNED_IN = {
    "description": "Not signed in, or the token is invalid or expired"
}

NOT_YOUR_RESTAURANT = {
    "description": "You do not have access to this restaurant"
}


def get_own_restaurant(restaurant_id: UUID, customer: Customer):
    """404 if restaurant does not exist, 403 if user is not its owner."""

    restaurant = get_restaurant_by_id(restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    if restaurant.get("owner_id") != customer.id:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this restaurant",
        )

    return restaurant


@router.get(
    "",
    response_model=list[Restaurant],
    summary="List all restaurants",
    description="Returns every restaurant with its cuisine and menu items.",
    responses={
        500: {"description": "The restaurant data file could not be read"}
    },
)
def restaurant_list():
    return get_restaurants()


@router.get(
    "/mine",
    response_model=list[Restaurant],
    summary="List my restaurants",
    description="Returns restaurants owned by the signed-in restaurant account.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required"},
    },
)
def my_restaurants(
    customer: Customer = Depends(require_roles("restaurant")),
):
    return get_restaurants_by_owner(customer.id)


@router.post(
    "",
    response_model=Restaurant,
    summary="Create a new restaurant",
    status_code=201,
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def create_new_restaurant(
    restaurant: RestaurantCreate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    return create_restaurant(restaurant, customer.id)


@router.post(
    "/{restaurant_id}/items",
    summary="Create a new menu item",
    status_code=201,
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_RESTAURANT,
        404: {"description": "Restaurant not found"},
        409: {"description": "An item with this name is already on the menu"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def create_new_item(
    restaurant_id: UUID,
    item: RestaurantItem,
    customer: Customer = Depends(require_roles("restaurant")),
):
    get_own_restaurant(restaurant_id, customer)

    try:
        return add_restaurant_items(restaurant_id, item)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


@router.patch(
    "/{restaurant_id}",
    summary="Update a restaurant",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_RESTAURANT,
        404: {"description": "Restaurant not found"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def update_restaurant(
    restaurant_id: UUID,
    updates: RestaurantUpdate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    get_own_restaurant(restaurant_id, customer)

    try:
        if updates.name is not None:
            update_restaurant_name(restaurant_id, updates.name)

        if updates.cuisine is not None:
            update_restaurant_cuisine(restaurant_id, updates.cuisine)

        return get_restaurant_by_id(restaurant_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


@router.patch(
    "/{restaurant_id}/items/{item_name}",
    summary="Update a menu item",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_RESTAURANT,
        404: {"description": "Restaurant or menu item not found"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def update_item(
    restaurant_id: UUID,
    item_name: str,
    updates: RestaurantItemUpdate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    get_own_restaurant(restaurant_id, customer)

    try:
        return update_restaurant_item(
            restaurant_id,
            item_name,
            new_name=updates.name,
            price=updates.price,
            description=updates.description,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


@router.delete(
    "/{restaurant_id}/items/{item_name}",
    status_code=204,
    summary="Delete a menu item",
    description="Removes one item from the menu of a restaurant you own.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_RESTAURANT,
        404: {"description": "Restaurant or menu item not found"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def delete_item(
    restaurant_id: UUID,
    item_name: str,
    customer: Customer = Depends(require_roles("restaurant")),
):
    restaurant = get_own_restaurant(restaurant_id, customer)

    if not any(item["name"] == item_name for item in restaurant.get("items", [])):
        raise HTTPException(
            status_code=404,
            detail="Menu item not found",
        )

    delete_restaurant_item(restaurant_id, item_name)


@router.delete(
    "/{restaurant_id}",
    status_code=204,
    summary="Delete a restaurant",
    description=(
        "Deletes a restaurant you own, along with its menu. "
        "Past orders keep the restaurant name they were placed with."
    ),
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_RESTAURANT,
        404: {"description": "Restaurant not found"},
        500: {"description": "The restaurant data file could not be written"},
    },
)
def delete_own_restaurant(
    restaurant_id: UUID,
    customer: Customer = Depends(require_roles("restaurant")),
):
    get_own_restaurant(restaurant_id, customer)
    delete_restaurant(restaurant_id)
