from datetime import datetime

from pydantic import BaseModel, Field


#Delivery status values
class DeliveryStatus:
    created = "created"
    in_progress = "in_progress"
    completed = "completed"
    all_delivery_status = [created, in_progress, completed]
    #A delivery in one is done and doesn't block new one for its order
    finished_status = [completed]
    #When delivery reaches one of these, driver can no longer be confirmed
    started_status = [in_progress, completed]


#Delivery creation request
class DeliveryCreate(BaseModel):
    order_id: int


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
