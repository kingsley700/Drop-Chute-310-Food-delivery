from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.driver import DriverResponse
from app.schemas.order import OrderResponse, OrderStatus


#Delivery steps, in order. A delivery moves forward one step at a time
class DeliveryStatus:
    created = "created"
    driver_assigned = "driver_assigned"
    driver_confirmed = "driver_confirmed"
    out_for_delivery = "out_for_delivery"
    completed = "completed"
    # set when its order is cancelled
    cancelled = "cancelled"
    all_delivery_status = [created, driver_assigned, driver_confirmed, out_for_delivery, completed, cancelled]
    next_status = {
        created: driver_assigned,
        driver_assigned: driver_confirmed,
        driver_confirmed: out_for_delivery,
        out_for_delivery: completed,
    }
    #The order status that matches each step. A delivery and its order always agree on this
    order_status = {
        created: OrderStatus.ready,
        driver_assigned: OrderStatus.ready,
        driver_confirmed: OrderStatus.ready,
        out_for_delivery: OrderStatus.out_for_delivery,
        completed: OrderStatus.received,
        cancelled: OrderStatus.cancelled,
    }
    #A delivery in one is done and doesn't block new one for its order
    finished_status = [completed, cancelled]
    #Once delivery reaches one of these, the driver can no longer be changed or confirmed
    started_status = [out_for_delivery, completed, cancelled]


#Delivery creation request
class DeliveryCreate(BaseModel):
    order_id: int


#Delivery progress request, unknown steps are rejected with 422
class DeliveryStatusUpdate(BaseModel):
    status: Literal["created", "driver_assigned", "driver_confirmed", "out_for_delivery", "completed"]


#Delivery model
class Delivery(BaseModel):
    id: int
    order_id: int
    #No driver until one is assigned
    driver_id: int | None = None
    #Set when assigned driver confirms, reset when new driver is assigned
    driver_confirmed: bool = False
    status: str = DeliveryStatus.created
    created_at: datetime = Field(default_factory=datetime.now)


#Delivery response
class DeliveryResponse(BaseModel):
    id: int
    order_id: int
    driver_id: int | None = None
    driver_confirmed: bool
    status: str
    created_at: datetime


#Delivery with its order and driver, for tracking
class DeliveryDetailsResponse(DeliveryResponse):
    order: OrderResponse
    driver: DriverResponse | None = None


#An order's delivery step and driver, shown with the order to its customer and restaurant
class OrderDeliveryInfo(BaseModel):
    id: int
    status: str
    driver: DriverResponse | None = None


#Order with its current delivery (null when it has none)
class TrackedOrderResponse(OrderResponse):
    delivery: OrderDeliveryInfo | None = None
