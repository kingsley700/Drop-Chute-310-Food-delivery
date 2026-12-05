from fastapi import APIRouter, Depends

from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.schemas.customerschema import Customer
from app.schemas.delivery import DeliveryCreate, DeliveryDetailsResponse, DeliveryResponse, DeliveryStatusUpdate
from app.schemas.driver import AssignDriverRequest
from app.services import delivery_service, order_service
from app.services.auth_service import get_current_customer, require_roles

router = APIRouter(prefix="/deliveries", tags=["deliveries"])
#GET /orders/{order_id}/delivery, kept here with the other delivery routes
order_delivery_router = APIRouter(prefix="/orders", tags=["deliveries"])

NOT_OWNER = {"description": "Restaurant role required, or you do not own the order's restaurant"}
NOT_VIEWER = {"description": "You are not the order's customer or its restaurant's owner"}
STEPS = "created -> driver_assigned -> driver_confirmed -> out_for_delivery -> completed"
ORDER_STEPS = (
    "The order follows the delivery: it stays ready until the delivery goes out for delivery, "
    "becomes out_for_delivery with it, and becomes received (and moves to the completed orders) when it is completed. "
    "Everything is checked before anything is written, so a rejected update leaves the delivery and its order unchanged."
)


@router.get(
    "/me/current",
    response_model=DeliveryDetailsResponse | None,
    summary="Your current delivery (drivers)",
    description="Returns the signed-in driver's unfinished delivery with its order (items, total, restaurant name "
    "and delivery address), or null when they have none. Requires the delivery role.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Delivery role required"},
    },
)
def get_my_current_delivery(driver: Customer = Depends(require_roles("delivery"))):
    return delivery_service.get_current_delivery_for_driver(driver.id)


@order_delivery_router.post(
    "/{order_id}/delivery/driver",
    response_model=DeliveryDetailsResponse,
    summary="Assign the first available driver to a ready order",
    description="Gives a ready order the available driver with the lowest account id and confirms them, "
    "creating the order's delivery if it has none. A driver is available when their delivery account is active "
    "and they have no unfinished delivery. The delivery ends in the driver_confirmed step, ready to go out for "
    "delivery. Requires the restaurant role, and the signed-in user must own the order's restaurant.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Order not found"},
        409: {"description": "The order is not ready, it already has a driver, or no driver is available"},
        422: {"description": "order_id is not a whole number"},
    },
)
def assign_available_driver(order_id: int, customer: Customer = Depends(require_roles("restaurant"))):
    order_service.get_owned_order(order_id, customer.id)
    return delivery_service.assign_first_available_driver(order_id)


@router.get(
    "/{delivery_id}",
    response_model=DeliveryDetailsResponse,
    summary="Track a delivery",
    description="Returns the delivery with its order, its driver (null until one is assigned) and its current step "
    f"({STEPS}). Only the order's customer and its restaurant's owner can see it.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_VIEWER,
        404: {"description": "Delivery not found"},
        422: {"description": "delivery_id is not a whole number"},
    },
)
def get_delivery(delivery_id: int, customer: Customer = Depends(get_current_customer)):
    delivery = delivery_service.get_delivery(delivery_id)
    order_service.get_viewable_order(delivery.order_id, customer.id)
    return delivery_service.get_delivery_details(delivery)


@order_delivery_router.get(
    "/{order_id}/delivery",
    response_model=DeliveryDetailsResponse,
    summary="Track an order's delivery",
    description="Returns the order's active delivery, or its latest one if all are completed, "
    f"with the order, its driver (null until one is assigned) and its current step ({STEPS}). "
    "Only the order's customer and its restaurant's owner can see it.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_VIEWER,
        404: {"description": "Order not found, or the order has no delivery"},
        422: {"description": "order_id is not a whole number"},
    },
)
def get_order_delivery(order_id: int, customer: Customer = Depends(get_current_customer)):
    order_service.get_viewable_order(order_id, customer.id)
    delivery = delivery_service.get_delivery_for_order(order_id)
    return delivery_service.get_delivery_details(delivery)


def check_owns_delivery(delivery_id: int, customer: Customer):
    """404 if the delivery is missing, 403 if the signed-in user does not own its order's restaurant"""
    delivery = delivery_service.get_delivery(delivery_id)
    order_service.get_owned_order(delivery.order_id, customer.id)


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
    order_service.get_owned_order(request.order_id, customer.id)
    return delivery_service.create_delivery(request.order_id)


@router.post(
    "/{delivery_id}/driver",
    response_model=DeliveryResponse,
    summary="Assign a driver to a delivery",
    description="Assigns one of the stored drivers to a delivery and moves it to the driver_assigned step. "
    "Assigning a new driver replaces the old one and clears any earlier confirmation, "
    "so the new driver must be confirmed again. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant. "
    "A delivery that is out for delivery or completed cannot be given a driver.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Delivery not found, or driver not found"},
        409: {"description": "The delivery is already out for delivery or completed"},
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
    description="Confirms the driver currently assigned to a delivery and moves it to the driver_confirmed step, "
    "so it does not go out without one. "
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


@router.patch(
    "/{delivery_id}/status",
    response_model=DeliveryResponse,
    summary="Move a delivery to its next step",
    description=f"Moves a delivery one step along {STEPS}. Skipping a step or going backwards is rejected. "
    "Moving to driver_assigned needs an assigned driver, and moving to driver_confirmed or out_for_delivery "
    "needs a confirmed driver (assigning and confirming a driver also move the step). " + ORDER_STEPS + " "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_OWNER,
        404: {"description": "Delivery not found, or its order not found"},
        409: {"description": "The new step is not the delivery's next step, the delivery has no confirmed driver "
              "to go out for delivery, or the order cannot move to the matching status"},
        422: {"description": "status is missing or not a known delivery step, or delivery_id is not a whole number"},
    },
)
def update_delivery_status(
    delivery_id: int,
    request: DeliveryStatusUpdate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    check_owns_delivery(delivery_id, customer)
    return delivery_service.update_progress(delivery_id, request.status)


@router.post(
    "/{delivery_id}/complete",
    response_model=DeliveryResponse,
    summary="Complete a delivery",
    description="Marks a delivery that is out for delivery as completed when it arrives. "
    "Its order is marked received, which moves it to the completed orders and counts it in the reports. "
    + ORDER_STEPS + " Can be done by the delivery's driver (delivery role), "
    "or by the owner of the order's restaurant (restaurant role).",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant or delivery role required, you do not own the order's restaurant, "
              "or the delivery is not assigned to you"},
        404: {"description": "Delivery not found, or its order not found"},
        409: {"description": "The delivery is not out for delivery, or the order cannot be marked received"},
        422: {"description": "delivery_id is not a whole number"},
    },
)
def complete_delivery(
    delivery_id: int,
    customer: Customer = Depends(require_roles("restaurant", "delivery")),
):
    if customer.role == "delivery":
        return delivery_service.complete_delivery_as_driver(delivery_id, customer.id)
    check_owns_delivery(delivery_id, customer)
    return delivery_service.complete_delivery(delivery_id)
