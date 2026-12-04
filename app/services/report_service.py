from app.repositories import order_repo, restaurant_repository
from app.schemas.order import OrderStatus

#rid = restuarant_id
def _restaurant_name(order):
    """saved name on order, older orders fall back to current name"""    
    if order.restaurant_name:
        return order.restaurant_name
    restaurant = restaurant_repository.get_restaurant_by_id(order.restaurant_id)
    if restaurant:
        return restaurant["name"]
    else:
        return "Unknown restaurant"
    

# so that the newest orders saved name takes precident
def _sort_oldest_first():
    return sorted(order_repo.get_orders(), key=lambda order: order.created_at)


def get_revenue_by_restaurant():
    """Subtotal of recieved orders, grouped by restaurant, sorted by revenue high to low, restaurant name A-Z"""
    revenue = {}
    names = {}
    for order in _sort_oldest_first():
        if order.status != OrderStatus.received:
            continue
        revenue[order.restaurant_id] = revenue.get(order.restaurant_id, 0) + order.subtotal
        names[order.restaurant_id] = _restaurant_name(order)
    
    #building rows for API
    rows = []
    for rid, total in revenue.items():
        rows.append({
            "restaurant_id": rid, 
            "restaurant_name": names[rid],
            "revenue":  round(total, 2),
        })
    rows.sort(key=lambda row: (-row["revenue"], row["restaurant_name"].lower()))
    return rows


def get_most_ordered_items():
    """Total quantity per menu item per restaurant, sorted by quantity high to low, item name A-Z, restaurant name A-Z"""
    quantities = {}
    names = {}
    for order in _sort_oldest_first():
        if order.status != OrderStatus.received:
            continue
        names[order.restaurant_id] = _restaurant_name(order)
        for item in order.items:
            key = (order.restaurant_id, item.name)
            quantities[key] = quantities.get(key, 0) + item.quantity
            
    #building rows for API
    rows = []
    for (rid, item_name), quantity in quantities.items():
        rows.append({
            "restaurant_id": rid,
            "restaurant_name": names[rid],
            "item_name": item_name,
            "quantity": quantity
        })
    rows.sort(key=lambda row: (-row["quantity"], row["item_name"].lower(), row["restaurant_name"].lower()))
    return rows


def get_order_status_counts():
    """number of orders in each status, from both current and completed orders. 0 when there are none"""
    counts = {}
    for status in OrderStatus.all_order_status:
        counts[status] = 0

    for order in order_repo.get_orders():
        if order.status not in counts:
            continue
        counts[order.status] = counts[order.status] + 1

    #building rows for API
    rows = []
    for status in OrderStatus.all_order_status:
        rows.append({
            "status": status,
            "count": counts[status]
        })
    return rows