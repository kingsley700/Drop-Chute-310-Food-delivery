from fastapi import APIRouter, Depends

from app.api.routes.dependencies import get_signed_in_customer
from app.schemas.report import MostOrderedItem, RestaurantRevenue
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(get_signed_in_customer)])


@router.get(
    "/revenue",
    response_model=list[RestaurantRevenue],
    summary="Revenue by restaurant",
    description="Read-only. Sum of order subtotals of recieved orders, grouped by restaurant."
    "Sorted by revenue high to low. Then by restaurant name A-Z"
    "Requires sign in, returns empty list when there are no orders."
)
def revenue_by_restaurant():
    return report_service.get_revenue_by_restaurant()


@router.get(
    "/most-ordered-items",
    response_model=list[MostOrderedItem],
    summary="Most-ordered menu items",
    description="Read-only. Total quantity ordered of each menu item in recieved orders."
    "Sorted by quantity high to low. Then item name A-Z."
    "Requires sign in, returns empty list when there are no orders."
)
def most_ordered_items():
    return report_service.get_most_ordered_items()

