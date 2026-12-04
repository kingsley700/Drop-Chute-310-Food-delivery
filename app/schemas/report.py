from uuid import UUID

from pydantic import BaseModel


class RestaurantRevenue(BaseModel):
    restaurant_id: UUID
    restaurant_name: str
    revenue: float
    

class MostOrderedItem(BaseModel):
    restaurant_id: UUID
    restaurant_name: str
    item_name: str
    quantity: int


class OrderStatusCount(BaseModel):
    status: str
    count: int