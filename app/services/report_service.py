from app.repositories import order_repo, restaurant_repository
from app.schemas.order import OrderStatus

#rid = restuarant_id
def _get_restaurants(owner_id):
    return restaurant_repository.get_restaurants_by_owner(owner_id)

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
def _sort_oldest_first(restaurant_ids):
    orders = []
    for order in order_repo.get_orders():
        if str(order.restaurant_id) in restaurant_ids:
            orders.append(order)
    return sorted(orders, key=lambda order: order.created_at)


def get_revenue_by_restaurant(owner_id):
    """Subtotal of recieved orders, grouped by restaurant, sorted by revenue high to low, restaurant name A-Z"""
    restaurants = _get_restaurants(owner_id)
    restaurant_ids = {}
    revenue = {}
    names = {}

    for restaurant in restaurants:
        rid = str(restaurant["id"])
        restaurant_ids[rid] = restaurant["id"]
        revenue[rid] = 0
        names[rid] = restaurant["name"]

    for order in _sort_oldest_first(restaurant_ids):
        if order.status != OrderStatus.received:
            continue
        rid = str(order.restaurant_id)
        revenue[rid] = revenue.get(rid, 0) + order.subtotal
        names[rid] = _restaurant_name(order)

    #building rows for API
    rows = []
    for rid, total in revenue.items():
        rows.append({
            "restaurant_id": restaurant_ids[rid], 
            "restaurant_name": names[rid],
            "revenue": round(total, 2),
        })
    rows.sort(key=lambda row: (-row["revenue"], row["restaurant_name"].lower()))
    return rows


def get_most_ordered_items(owner_id):
    """Total quantity per menu item per restaurant, sorted by quantity high to low, item name A-Z, restaurant name A-Z"""
    restaurants = _get_restaurants(owner_id)
    restaurant_ids = {}
    quantities = {}
    names = {}

    for restaurant in restaurants:
        rid = str(restaurant["id"])
        restaurant_ids[rid] = restaurant["id"]

    for order in _sort_oldest_first(restaurant_ids):
        if order.status != OrderStatus.received:
            continue
        rid = str(order.restaurant_id)
        names[rid] = _restaurant_name(order)
        for item in order.items:
            key = (rid, item.name)
            quantities[key] = quantities.get(key, 0) + item.quantity

    #building rows for API
    rows = []
    for (rid, item_name), quantity in quantities.items():
        rows.append({
            "restaurant_id": restaurant_ids[rid],
            "restaurant_name": names[rid],
            "item_name": item_name,
            "quantity": quantity
        })
    rows.sort(key=lambda row: (-row["quantity"], row["item_name"].lower(), row["restaurant_name"].lower()))
    return rows


def get_order_status_counts(owner_id):
    """number of orders in each status for the owner's restaurants, from both current and completed orders. 0 when there are none"""
    restaurants = _get_restaurants(owner_id)
    restaurant_ids = {}

    for restaurant in restaurants:
        restaurant_ids[str(restaurant["id"])] = restaurant["id"]

    counts = {}
    for status in OrderStatus.all_order_status:
        counts[status] = 0

    for order in _sort_oldest_first(restaurant_ids):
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