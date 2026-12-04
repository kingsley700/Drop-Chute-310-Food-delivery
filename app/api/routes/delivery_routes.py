from fastapi import APIRouter, Depends, HTTPException

from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.schemas.customerschema import Customer
from app.schemas.delivery import DeliveryCreate, DeliveryResponse
from app.services import delivery_service, restaurant_services
from app.services.auth_service import require_roles

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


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
        403: {"description": "Restaurant role required, or you do not own the order's restaurant"},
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
    order = delivery_service.get_order(request.order_id)
    restaurant = restaurant_services.get_restaurant_by_id(order.restaurant_id)
    if restaurant is None or restaurant.get("owner_id") != customer.id:
        raise HTTPException(status_code=403, detail="You do not have access to this order")

    return delivery_service.create_delivery(request.order_id)
