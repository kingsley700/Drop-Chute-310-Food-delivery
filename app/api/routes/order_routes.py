from fastapi import APIRouter, Depends
from app.api.routes.restaurant_routes import NOT_SIGNED_IN
from app.schemas.customerschema import Customer
from app.schemas.delivery import TrackedOrderResponse
from app.schemas.order import OrderResponse, OrderStatusUpdate
from app.services import delivery_service, order_service
from app.services.auth_service import require_roles, get_current_customer

router = APIRouter(prefix="/order", tags=["order"])

NOT_YOUR_ACCOUNT = {"description": "customer_id is not the signed-in customer"}


# Create order
@router.post(
    "/customers/{customer_id}/orders",
    response_model=OrderResponse,
    summary="Place an order from your cart",
    description="Validates the signed-in customer's cart against the current menu, saves an order in the "
    "processing status with its own id and transaction id, and then clears the cart. The order keeps a snapshot "
    "of each item's name, price and quantity, the subtotal, tax and total, the restaurant name and the delivery "
    "address, so later changes to the menu, restaurant or address do not change it. If the order cannot be saved "
    "the cart is left unchanged. Submitting again after an order is placed is rejected because the cart is empty.",
    responses={
        400: {"description": "Cart is empty (including a repeated submit), not active or has no restaurant, "
              "or a menu item is unavailable"},
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_ACCOUNT,
        404: {"description": "Cart, restaurant or menu item not found"},
        422: {"description": "A cart item has a quantity that is not a positive whole number"},
        500: {"description": "The order could not be saved. No order is created and the cart is unchanged"},
    },
)
def create_order(
    customer_id: int,
    customer: Customer = Depends(get_current_customer)
):
    return order_service.create_order(customer.id)


# Retrieve order history
@router.get(
    "/customers/{customer_id}/orders",
    response_model=list[TrackedOrderResponse],
    summary="List your orders",
    description="Lists the signed-in customer's orders, newest first, including received and cancelled orders. "
    "Each order includes its delivery (step and driver's account id and name), or null before a driver is assigned.",
    responses={
        401: NOT_SIGNED_IN,
        403: NOT_YOUR_ACCOUNT,
    },
)
def get_order_history(
    customer_id: int,
    customer: Customer = Depends(get_current_customer)
):
    return delivery_service.with_delivery(order_service.get_order_history(customer.id))


# Retrieve individual order
@router.get(
    "/customers/{customer_id}/orders/{order_id}",
    response_model=TrackedOrderResponse,
    summary="Get one of your orders",
    description="Returns one of the signed-in customer's orders as it was saved at checkout, with its delivery "
    "(step and driver's account id and name), or null before a driver is assigned.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "customer_id is not the signed-in customer, or the order belongs to another customer"},
        404: {"description": "Order not found"},
    },
)
def get_order(
    customer_id: int,
    order_id: int,
    customer: Customer = Depends(get_current_customer)
):
    return delivery_service.with_delivery([order_service.get_order_by_id(customer.id, order_id)])[0]


# cancels an order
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
    response_model=list[TrackedOrderResponse],
    summary="List orders from your restaurants",
    description="Lists current and completed orders for every restaurant the signed in user owns, newest first. "
    "Each order includes its delivery (id, step and driver), or null when it has none.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required"},
    },
)
def get_restaurant_orders(customer: Customer = Depends(require_roles("restaurant"))):
    return delivery_service.with_delivery(order_service.get_owner_orders(customer.id))


# Move an order to its next status
@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Move an order to its next status",
    description="Moves an order one step along processing -> in_progress -> ready. "
    "Skipping a step or going backwards is rejected. "
    "out_for_delivery and received cannot be set here: they are set by the order's delivery, "
    "which needs an assigned driver, so an order never goes out without one. "
    "Requires the restaurant role, and the signed-in user must own the order's restaurant.",
    responses={
        401: NOT_SIGNED_IN,
        403: {"description": "Restaurant role required, or you do not own the order's restaurant"},
        404: {"description": "Order not found"},
        409: {"description": "The new status is not the order's next status, "
              "or it is out_for_delivery or received, which only the delivery sets"},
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