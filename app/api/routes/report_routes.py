from fastapi import APIRouter, Depends

from app.schemas.report import MostOrderedItem, RestaurantRevenue, OrderStatusCount
from app.services import report_service
from app.services.auth_service import require_roles

# reporting users and admins only (401 without a token, 403 for other roles)
router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(require_roles("reporting", "admin"))])


@router.get(
    "/revenue",
    response_model=list[RestaurantRevenue],
    summary="Revenue by restaurant",
    description="Read-only. Sum of order subtotals of received orders, grouped by restaurant. "
    "Sorted by revenue high to low, then by restaurant name A-Z. "
    "Requires the reporting or admin role. Returns an empty list when there are no received orders."
)
def revenue_by_restaurant():
    return report_service.get_revenue_by_restaurant()


@router.get(
    "/most-ordered-items",
    response_model=list[MostOrderedItem],
    summary="Most-ordered menu items",
    description="Read-only. Total quantity ordered of each menu item in received orders, "
    "counted separately per restaurant. Sorted by quantity high to low, then item name A-Z, "
    "then restaurant name A-Z. Requires the reporting or admin role. "
    "Returns an empty list when there are no received orders."
)
def most_ordered_items():
    return report_service.get_most_ordered_items()


@router.get(
    "/order-status-counts",
    response_model=list[OrderStatusCount],
    summary="Order counts by status",
    description="Read-only. Number of orders in each status, from both current and competed orders. "
    "Every status (processing, in_progress, ready, out_for_delivery, received, cancelled) listed, 0 when none. "
    "Requires the reporting or admin role."
)
def order_status_counts():
    return report_service.get_order_status_counts()