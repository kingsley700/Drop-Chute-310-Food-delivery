from fastapi import APIRouter, Depends, HTTPException

from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.schemas.customerschema import Customer
from app.schemas.delivery import DeliveryCreate, DeliveryResponse
from app.schemas.driver import AssignDriverRequest
from app.services import delivery_service, restaurant_services
from app.services.auth_service import require_roles

router = APIRouter(prefix="/deliveries", tags=["deliveries"])

NOT_OWNER = {"description": "Restaurant role required, or you do not own the order's restaurant"}


def check_owns_order(order_id: int, customer: Customer):
    """404 if the order is missing, 403 if the signed-in user does not own its restaurant"""
    order = delivery_service.get_order(order_id)
    restaurant = restaurant_services.get_restaurant_by_id(order.restaurant_id)
    if restaurant is None or restaurant.get("owner_id") != customer.id:
        raise HTTPException(status_code=403, detail="You do not have access to this order")


def check_owns_delivery(delivery_id: int, customer: Customer):
    """404 if the delivery is missing, 403 if the signed-in user does not own its order's restaurant"""
    delivery = delivery_service.get_delivery(delivery_id)
    check_owns_order(delivery.order_id, customer)


@router.post(
    "",
    response_model=DeliveryResponse,
    status_code=201,
    summary="Create a delivery for a ready order",
    description="Creates a delivery for an order whose status is ready, so it can be handed to a driver. "
    "The new delivery starts in the created step with no driver. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant. "
    "An order can have at most one active delivery.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Order not found"},
        409: {"description": "The order is not ready, or it already has an active delivery"},
        422: {"description": "order_id is missing or not a whole number"},
    },
) #All show up in /docs
def create_delivery(
    request: DeliveryCreate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    #404 for a missing order and 403 for someone else's, before any 409 rule is checked
    check_owns_order(request.order_id, customer)
    return delivery_service.create_delivery(request.order_id)


@router.post(
    "/{delivery_id}/driver",
    response_model=DeliveryResponse,
    summary="Assign a driver to a delivery",
    description="Assigns one of the stored drivers to a delivery. "
    "Assigning a new driver replaces the old one and clears any earlier confirmation, "
    "so the new driver must be confirmed again. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant. "
    "A completed delivery cannot be given a driver.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Delivery not found, or driver not found"},
        409: {"description": "The delivery is already completed"},
        422: {"description": "delivery_id or driver_id is missing or not a whole number"},
    },
)
def assign_driver(
    delivery_id: int,
    request: AssignDriverRequest,
    customer: Customer = Depends(require_roles("restaurant")),
):
    check_owns_delivery(delivery_id, customer)
    return delivery_service.assign_driver(delivery_id, request.driver_id)


@router.post(
    "/{delivery_id}/driver/confirm",
    response_model=DeliveryResponse,
    summary="Confirm the driver assigned to a delivery",
    description="Confirms the driver currently assigned to a delivery, so it does not go out without one. "
    "Only allowed before the delivery starts. Confirming an already confirmed driver changes nothing. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Delivery not found"},
        409: {"description": "No driver is assigned, or the delivery has already started"},
        422: {"description": "delivery_id is not a whole number"},
    },
)
def confirm_driver(
    delivery_id: int,
    customer: Customer = Depends(require_roles("restaurant")),
):
    check_owns_delivery(delivery_id, customer)
    return delivery_service.confirm_driver(delivery_id)
