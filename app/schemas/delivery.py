from datetime import datetime

from pydantic import BaseModel, Field


#Delivery status values
class DeliveryStatus:
    created = "created"
    all_delivery_status = [created]


#Delivery creation request
class DeliveryCreate(BaseModel):
    order_id: int


#Delivery model
class Delivery(BaseModel):
    id: int
    order_id: int
    # no driver until one is assigned
    driver_id: int | None = None
    status: str = DeliveryStatus.created
    created_at: datetime = Field(default_factory=datetime.now)


#Delivery response
class DeliveryResponse(BaseModel):
    id: int
    order_id: int
    driver_id: int | None = None
    status: str
    created_at: datetime
