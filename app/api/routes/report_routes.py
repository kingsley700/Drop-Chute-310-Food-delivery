from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordBearer
from app.schemas.report import MostOrderedItem, RestaurantRevenue, OrderStatusCount
from app.services import report_service
from app.services.auth_service import require_roles
from app.tokens import decode_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# reporting for restaurants only
router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(require_roles("restaurant"))])


def get_owner_id(token: str = Depends(oauth2_scheme)):
    return decode_token(token)


@router.get(
    "/revenue",
    response_model=list[RestaurantRevenue],
    summary="Revenue by restaurant",
    description="Read-only. Sum of order subtotals of received orders for the signed-in restaurant."
)
def revenue_by_restaurant(owner_id: int = Depends(get_owner_id)):
    return report_service.get_revenue_by_restaurant(owner_id)


@router.get(
    "/most-ordered-items",
    response_model=list[MostOrderedItem],
    summary="Most-ordered menu items",
    description="Read-only. Total quantity ordered of each menu item in received orders for the signed-in restaurant."
)
def most_ordered_items(owner_id: int = Depends(get_owner_id)):
    return report_service.get_most_ordered_items(owner_id)


@router.get(
    "/order-status-counts",
    response_model=list[OrderStatusCount],
    summary="Order counts by status",
    description="Read-only. Number of orders in each status for the signed-in restaurant."
)
def order_status_counts(owner_id: int = Depends(get_owner_id)):
    return report_service.get_order_status_counts(owner_id)
