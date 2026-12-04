from typing import Literal
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.cart import CartItem

# Order status values
class OrderStatus:
    processing = "processing"
    in_progress = "in_progress"
    ready = "ready"
    out_for_delivery = "out_for_delivery"
    received = "received"
    cancelled = "cancelled"
    all_order_status = [processing, in_progress, ready, out_for_delivery, received, cancelled]
    # status can only move to the next status. recieved and cancelled are 'done' so they have more
    next_status = {processing: in_progress, in_progress: ready, ready: out_for_delivery, out_for_delivery: received}
    # can cancel until order is receieved.
    cancellable_status = [processing, in_progress, ready, out_for_delivery]


# Order status change request, unknown statuses are rejected with 422
class OrderStatusUpdate(BaseModel):
    status: Literal["processing", "in_progress", "ready", "out_for_delivery", "received", "cancelled"]


# Order creation request
class OrderCreate(BaseModel):
    customer_id: int


# Order model
class Order(BaseModel):
    id: int
    customer_id: int
    restaurant_id: UUID
    items: list[CartItem]
    subtotal: float
    tax: float
    total: float
    transaction_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    status: str = OrderStatus.processing
    # snapshot taken at checkout, so changes to restaurant or cust dont rewrite order.
    restaurant_name: str | None = None
    delivery_address: str | None = None


# Order response
class OrderResponse(BaseModel):
    id: int
    customer_id: int
    restaurant_id: UUID
    items: list[CartItem]
    subtotal: float
    tax: float
    total: float
    transaction_id: str
    created_at: datetime
    status: str
    restaurant_name: str | None = None
    delivery_address: str | None = None
