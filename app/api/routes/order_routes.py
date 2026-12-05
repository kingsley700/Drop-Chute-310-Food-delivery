from fastapi import APIRouter, Depends

from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.schemas.customerschema import Customer
from app.schemas.order import OrderResponse, OrderStatusUpdate
from app.services import order_service
from app.services.auth_service import require_roles

router = APIRouter()
router = APIRouter(prefix="/order", tags=["order"])


# Create order
@router.post("/customers/{customer_id}/orders", response_model=OrderResponse)
def create_order(customer_id: int):
    return order_service.create_order(customer_id)


# Retrieve order history
@router.get("/customers/{customer_id}/orders", response_model=list[OrderResponse])
def get_order_history(customer_id: int):
    return order_service.get_order_history(customer_id)


# Retrieve individual order
@router.get("/customers/{customer_id}/orders/{order_id}", response_model=OrderResponse)
def get_order(customer_id: int, order_id: int):
    return order_service.get_order_by_id(customer_id, order_id)


# right now its signed in customer (/me)
@router.post(
    "/me/orders/{order_id}/cancel",
    response_model=OrderResponse,
    summary="Cancel one of your orders",
    description="Cancels the signed-in customer's order while it is processing, in progress, ready or out for delivery, closes active delivery."
    "Cancelled orders stay in order history and order details, requires customer role",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Customer role required, or the order belongs to another customer"},
        404: {"description": "Order not found"},
        409: {"description": "The order is already received or cancelled"},
    },
)
def cancel_order(order_id: int, customer: Customer = Depends(require_roles("customer"))):
    return order_service.cancel_order(customer.id, order_id)


#list orders from signed in owners restaurants
@router.get(
    "/restaurant", 
    response_model=list[OrderResponse],
    summary="List orders from your restaurants",
    description="Lists current and completed orders for every restaurant the signed in user owns, newest first",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required"},
    },
)
def get_restaurant_orders(customer: Customer = Depends(require_roles("restaurant"))):
    return order_service.get_owner_orders(customer.id)


# Move an order to its next status
@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Move an order to its next status",
    description="Moves an order one step along processing -> in_progress -> ready -> out_for_delivery -> received. "
    "Skipping a step or going backwards is rejected. "
    "While the order has an active delivery, out_for_delivery and received are set by moving the delivery instead. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required, or you do not own the order's restaurant"},
        404: {"description": "Order not found"},
        409: {"description": "The new status is not the order's next status, "
              "or the order has an active delivery that sets this status"},
        422: {"description": "status is missing or not a known order status"},
    },
)
def change_order_status(
    order_id: int,
    request: OrderStatusUpdate,
    customer: Customer = Depends(require_roles("restaurant")),
):
    order_service.get_owned_order(order_id, customer.id)
    return order_service.change_order_status(order_id, request.status)
