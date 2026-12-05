# Drop Chute
>Food delivery project for COSC 310. \
Team Name: Drop Chute


Lab Section:
>L02 - Tuesday 2-4pm \
This repository contains Drop Chute's submission for Milestone 3. The application allows customers to register, sign in, discover restaurants, browse menus, build a shopping cart, and validate it for checkout. It also supports restaurant and menu management for restaurant users, delivery drivers, and customers
Implemented so far: a FastAPI backend with a layered architecture (Route → Service → Repository → JSON) and a plain HTML/JavaScript frontend that talks to the REST API. Customers can register, sign in with a token, view and update their account and delivery address, and deactivate their account. Account and cart routes are protected by a shared sign-in check that returns 401 for a missing, invalid or expired token and 403 for another customer's account or cart. Carts hold items from one restaurant, with subtotal, tax and total calculated by the backend, and checkout validation re-checks the customer, cart and current menu prices.\

# Running with Docker (Milestone 3)
Only Docker (with Docker Compose) is needed. Nothing has to be installed, edited or rebuilt.

`docs/milestone3` holds the release files: `backend.Dockerfile`, `frontend.Dockerfile`, `docker-compose.yml` (all configuration and environment variables are in it) and `data/` (the demonstration data, built into the backend image). The two images, `backend-m3.tar` and `frontend-m3.tar`, are attached to the `m3-release` GitHub release because they are too large for git.

## 1. Load the images
Put `backend-m3.tar` and `frontend-m3.tar` in the same folder as `docker-compose.yml`, then from that folder:
```bash
docker load -i backend-m3.tar
docker load -i frontend-m3.tar
```

## 2. Start the application
```bash
docker compose up -d
```
| What | URL |
|---|---|
| Frontend | http://localhost:5500 |
| Backend API | http://localhost:8000 |
| Interactive API docs | http://localhost:8000/docs |

Ports 5500 and 8000 must be free. The frontend starts once the backend is ready (a few seconds).\
Stop with `docker compose down`. This also resets all data to the demonstration data, so every run starts the same.

## 3. Sign in
Sign in at **http://localhost:5500/auth/login.html**. Every account uses the password **`Password123`**. Each role lands on its own page.

| Role | Email | Lands on | Can |
|---|---|---|---|
| Customer | `customer@dropchute.com` | Customer page | Browse restaurants, cart, checkout, order history and details (with the driver), cancel orders, My account |
| Restaurant | `restaurant@dropchute.com` | Restaurant page | Owns all three restaurants: menus, **Orders** (move orders along, assign a driver, send out for delivery) and **Reports** |
| Delivery (drivers) | `vassi@dropchute.com` (user #5), `teppei@dropchute.com` (#6), `rayan@dropchute.com` (#7) | Driver page | See the current delivery and mark it delivered |

**Assign Driver** picks the free driver with the lowest user number, so Vassi gets the first delivery.

The demonstration data has 3 restaurants (Golden Island and Bamboo Chopsticks with menus, Tossings with an empty menu) and 4 orders from the customer at Golden Island: orders 1 and 2 `received` (delivered, counted in the reports), order 3 `ready` (no driver yet) and order 4 `processing`. Order times use Kelowna's time zone.

## 4. Demonstration scenarios
1. **Standard fulfillment**
   1. Customer: open **Golden Island**, **Add to Cart** on an item, **Proceed to Checkout**, **Place Order**. The order opens as Processing.
   2. Restaurant: **Orders**, then on the new order **Move to In Progress**, **Move to Ready**, **Assign Driver** (shows "Driver: Vassi (user #5)") and **Send Out for Delivery**.
   3. Driver `vassi@dropchute.com`: **Refresh** shows the order. **Mark as Delivered**.
   4. Customer: **Order History**, **View Details** shows Received and the driver. Restaurant: **Reports** shows the higher revenue.
2. **Item becomes unavailable before checkout**
   1. Customer: add **Juice** from Golden Island to the cart.
   2. Restaurant: on the restaurant page under **Manage Menu Items**, choose Golden Island and Juice, then **Delete Menu Item**.
   3. Customer: **Proceed to Checkout** shows "Menu item not found" and **Place Order** stays disabled. No order is created and the cart is unchanged.
3. **Menu price change**
   1. Customer: clear the cart, then add **Can Pop** ($2.25).
   2. Restaurant: under **Manage Menu Items** choose Golden Island and Can Pop, set the price to 3.00, **Edit Menu Item**.
   3. Customer: checkout shows Can Pop at $3.00. Order 1 (in **Order History**) still shows Can Pop at $2.25.
4. **Delivery address change**
   1. Customer: **My account**, change the delivery address, **Save address**.
   2. Place a new order: its details show the new address. Orders 1 to 4 keep "100 Demo Street, Kelowna".
5. **Cancellation and invalid transitions**
   1. Customer: open order 4 (Processing), **Cancel Order**. It becomes Cancelled and Reports count it as cancelled, not as revenue.
   2. Order 1 (Received) has no **Cancel Order** button. At http://localhost:8000/docs (**Authorize** with the customer email and password), `POST /order/me/orders/1/cancel` returns 409.
   3. The Orders page only offers each order's next step. At `/docs` as the restaurant, `PATCH /order/{order_id}/status` that skips a step (for example `processing` to `ready`) returns 409.

## Rebuilding the images (developers)
From `docs/milestone3`, after code changes:
```bash
docker compose build
docker save -o backend-m3.tar drop-chute-backend:milestone3
docker save -o frontend-m3.tar drop-chute-frontend:milestone3
```

# Setup
## Prerequisites
- Python [Version [3.11.9](https://www.python.org/downloads/)]
- pip
- git


## Installation
1. Clone the repository
```bash
git clone <repo-url>
cd <repo-folder>
```

2. Create and activate a virtual environment
```bash
# Create
python -m venv .venv

# Activate (macOS/Linux)
source .venv/bin/activate

# Activate (Windows)
.venv\Scripts\activate
```

3. Install dependencies
```bash
pip install -r docs/requirements.txt
```


# Running the Application
The backend needs a signing key for sign-in tokens. Create a `.env` file in the repository root containing `JWT_SECRET_KEY=<any long random string>`, then:
```bash
uvicorn app.main:app --reload
```

>The API will be available at **http://127.0.0.1:8000**

Serve the frontend on port 5500 (the only origin the backend accepts), for example with VS Code Live Server or:
```bash
python -m http.server 5500 --directory frontEnd
```
>Then open **http://localhost:5500/auth/login.html**

### Running Tests
```bash
python -m pytest -v
```
>Note: Use **python -m pytest -v** , not **pytest -v** , to ensure the app package resolves correctly on all setups

### Continuous Integration
GitHub Actions runs the test suite automatically every push and pull request (see .github\workflows)

# API Endpoints

| Method | Path                                              | Description                                                  |
|--------|---------------------------------------------------|--------------------------------------------------------------|
| GET | `/`                                                  | Return the API welcome message                               |
| GET | `/health`                                            | Return the API health status                                 |
| POST | `/auth/token`                                       | Sign in and return an access token                           |
| GET | `/auth/me`                                           | The signed-in account, including its role                    |
| POST | `/customers`                                        | Register a new account (customer, restaurant or delivery role) |
| GET | `/customers/me`                                      | View your account details (customer or delivery)             |
| PATCH | `/customers/me`                                    | Update your delivery address (customer or delivery)          |
| POST | `/customers/me/deactivate`                          | Deactivate your account (customer or delivery)               |
| GET | `/restaurants`                                       | List all restaurants and their menus                         |
| GET | `/restaurants/mine`                                  | List restaurants owned by the signed-in restaurant account   |
| POST | `/restaurants`                                      | Create a restaurant owned by the signed-in restaurant account |
| POST | `/restaurants/{restaurant_id}/items`                | Add a menu item to a restaurant you own                      |
| PATCH | `/restaurants/{restaurant_id}`                     | Update a restaurant you own                                  |
| DELETE | `/restaurants/{restaurant_id}`                    | Delete a restaurant you own (its open orders are cancelled)  |
| PATCH | `/restaurants/{restaurant_id}/items/{item_name}`   | Update a menu item at a restaurant you own                   |
| DELETE | `/restaurants/{restaurant_id}/items/{item_name}`  | Delete a menu item at a restaurant you own                   |
| GET | `/cart`                                              | Get your active cart                                         |
| POST | `/cart`                                             | Create or retrieve your active cart                          |
| DELETE | `/cart`                                           | Clear your active cart                                       |
| POST | `/cart/items`                                       | Add an item to your active cart                              |
| PATCH | `/cart/items/{item_name}`                          | Update a cart item's quantity                                |
| DELETE | `/cart/items/{item_name}`                         | Remove an item from your active cart                         |
| POST | `/checkout/validate`                                | Validate the signed-in customer's cart and reprice it from the current menu |
| POST | `/order/customers/{customer_id}/orders`             | Place an order from your cart (signed-in customer only)      |
| GET | `/order/customers/{customer_id}/orders`              | List your orders (signed-in customer only)                   |
| GET | `/order/customers/{customer_id}/orders/{order_id}`   | Get one of your orders (signed-in customer only)             |
| POST | `/order/me/orders/{order_id}/cancel`                | Cancel one of your orders while it can still be cancelled    |
| GET | `/order/restaurant`                                  | List orders from your restaurants (restaurant role)          |
| PATCH | `/order/{order_id}/status`                         | Move an order to its next status (restaurant owner; 409 if a step is skipped) |
| GET | `/reports/revenue`                                   | Revenue of delivered orders by restaurant (restaurant role)  |
| GET | `/reports/most-ordered-items`                        | Most-ordered menu items from delivered orders (restaurant role) |
| GET | `/reports/order-status-counts`                       | Order counts by status (restaurant role)                     |
| POST | `/deliveries`                                       | Create a delivery for a ready order at a restaurant you own  |
| POST | `/deliveries/{delivery_id}/driver`                  | Assign a driver to a delivery (moves it to driver_assigned)  |
| POST | `/deliveries/{delivery_id}/driver/confirm`          | Confirm the assigned driver (moves it to driver_confirmed)   |
| GET | `/deliveries/{delivery_id}`                          | Track a delivery: its order, driver and current step         |
| GET | `/orders/{order_id}/delivery`                        | Track an order's delivery                                    |
| PATCH | `/deliveries/{delivery_id}/status`                 | Move a delivery to its next step, keeping its order in step  |
| POST | `/deliveries/{delivery_id}/complete`                | Complete a delivery and mark its order received              |
| POST | `/orders/{order_id}/delivery/driver`                | Assign the first available driver to a ready order you own   |
| GET | `/deliveries/me/current`                             | The signed-in driver's current delivery, or null             |

### Checkout validation
`POST /checkout/validate` checks the signed-in customer's active cart and returns it with prices taken from the current menu (not the cart). The subtotal, tax (12%) and total are recalculated and rounded to two decimals, using the same calculation as the cart. The cart itself is not changed.

| Code | When                                                                                   |
|------|----------------------------------------------------------------------------------------|
| 200  | The cart is valid; returns it with current prices and recalculated totals              |
| 400  | The cart is not active, is empty or has no restaurant, or a menu item is unavailable   |
| 401  | Not signed in, the token is invalid or expired, or the account no longer exists or is deactivated |
| 404  | No active cart, the restaurant no longer exists, or a menu item is no longer on the menu |
| 422  | A cart item's quantity is not a positive whole number                                  |

### Placing and viewing orders
Placing an order runs the same checks as checkout validation, saves the order in the `processing` status with its own id and transaction id, and only then clears the cart. The order keeps a snapshot of each item's name, price and quantity, the subtotal, tax and total, the restaurant name and the delivery address, so later changes to the menu, the restaurant or the customer's address do not change it. If the order cannot be saved, the cart is left unchanged and no order is kept. Submitting the same checkout twice creates one order; the second submit is rejected because the cart is already empty.

All three order endpoints need sign-in, and `customer_id` must be the signed-in customer.

| Code | `POST .../orders`                                    | `GET .../orders` | `GET .../orders/{order_id}`                 |
|------|------------------------------------------------------|------------------|---------------------------------------------|
| 200  | Order placed and returned                            | Your orders, newest first | The order as saved at checkout     |
| 400  | Cart is empty (including a second submit), not active or has no restaurant, or a menu item is unavailable | | |
| 401  | Not signed in, the token is invalid or expired, or the account is deactivated | Same | Same |
| 403  | `customer_id` is not you                             | `customer_id` is not you | `customer_id` is not you, or the order belongs to another customer |
| 404  | Cart, restaurant or menu item not found              |                  | Order not found                             |
| 422  | A cart item's quantity is not a positive whole number |                 |                                             |

### Delivery steps
A delivery moves one step at a time, and its order always has the matching status. Skipping a step or going backwards returns 409, and a rejected update leaves both the delivery and the order unchanged.

| Delivery step      | Order status       | How it is reached                                                |
|--------------------|--------------------|------------------------------------------------------------------|
| `created`          | `ready`            | `POST /deliveries`                                               |
| `driver_assigned`  | `ready`            | `POST /deliveries/{delivery_id}/driver`                          |
| `driver_confirmed` | `ready`            | `POST /deliveries/{delivery_id}/driver/confirm`                  |
| `out_for_delivery` | `out_for_delivery` | `PATCH /deliveries/{delivery_id}/status`, needs a confirmed driver |
| `completed`        | `received`         | `POST /deliveries/{delivery_id}/complete` by the driver or the restaurant owner, order moves to completed orders and is counted in the reports |

`POST /orders/{order_id}/delivery/driver` does the first three steps in one go: it creates the delivery if needed, assigns the first available driver and confirms them.

### Drivers
A driver is any active account registered with the **Delivery** role, and the driver's id is their account id. There is no separate drivers file: `data/deliveries.json` records which driver has which order.

- **Available driver:** an active delivery account with no unfinished delivery. A driver has at most one unfinished delivery at a time.
- **Restaurant (Orders page):** a ready order shows **Assign Driver**, which picks the available driver with the lowest account id (409 if none is free). Then **Send Out for Delivery** moves it out for delivery.
- **Driver (driver page, `driver/driver.html`):** shows the current order (pick-up restaurant, delivery address, items, total), or "no current delivery". Once the order is out for delivery, **Mark as Delivered** sets it to received. The page checks again every 30 seconds.
- **Customer (order history and order details):** each order shows its driver's name and user number (account id) once one is assigned.
- **Sign-in:** customers land on the customer page, restaurant accounts on the restaurant page, and delivery accounts on the driver page.

| Code | `POST /orders/{order_id}/delivery/driver`          | `GET /deliveries/me/current` | `POST /deliveries/{delivery_id}/complete` |
|------|----------------------------------------------------|------------------------------|-------------------------------------------|
| 200  | Driver assigned and confirmed                      | Current delivery, or null    | Delivered, order is received              |
| 401  | Not signed in                                      | Not signed in                | Not signed in                             |
| 403  | Not the restaurant owner                           | Not a delivery account       | Not the delivery's driver or restaurant owner |
| 404  | Order not found                                    |                              | Delivery not found                        |
| 409  | Order not ready, already has a driver, or no driver is available | | Delivery is not out for delivery |


### Interactive docs
FastAPI provides auto-generated interactive API documentation at: 
**http://127.0.0.1:8000/docs**

### Representative Data
Cart, Customer, Delivery, Order, and Restaurant data lives at: 
```bash
data/carts.json
data/customers.json
data/deliveries.json
data/orders/current_orders.json
data/orders/completed_orders.json
data/restaurants.json
```
The Docker release uses its own copy of this data, `docs/milestone3/data/`, with the demonstration accounts above.

# Repository Structure
```bash
Drop-Chute-310-Food-delivery/
├── app/
│   ├── api/
│   │   └── routes/
│   │       ├── auth_routes.py
│   │       ├── cart_routes.py
│   │       ├── checkout_routes.py
│   │       ├── customer_routes.py
│   │       ├── delivery_routes.py
│   │       ├── order_routes.py
│   │       ├── report_routes.py
│   │       └── restaurant_routes.py
│   ├── repositories/
│   │   ├── cart_repo.py
│   │   ├── customer_repository.py
│   │   ├── delivery_repo.py
│   │   ├── driver_repo.py
│   │   ├── order_repo.py
│   │   └── restaurant_repository.py
│   ├── schemas/
│   │   ├── auth_schema.py
│   │   ├── cart.py
│   │   ├── customerschema.py
│   │   ├── delivery.py
│   │   ├── driver.py
│   │   ├── health.py
│   │   ├── home.py
│   │   ├── order.py
│   │   ├── report.py
│   │   └── restaurantschemas.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── cart_service.py
│   │   ├── checkout_service.py
│   │   ├── customer_services.py
│   │   ├── delivery_service.py
│   │   ├── order_service.py
│   │   ├── pricing_service.py
│   │   ├── report_service.py
│   │   └── restaurant_services.py
│   ├── exceptions.py
│   ├── main.py
│   ├── security.py
│   └── tokens.py
├── data/
│   ├── orders/
│   │   ├── completed_orders.json
│   │   └── current_orders.json
│   ├── carts.json
│   ├── customers.json
│   ├── deliveries.json
│   └── restaurants.json
├── docs/
│   ├── milestone3/
│   │   ├── data/
│   │   ├── .gitignore
│   │   ├── backend.Dockerfile
│   │   ├── docker-compose.yml
│   │   └── frontend.Dockerfile
│   ├── .gitignore
│   ├── PROVENANCE.md
│   ├── README.md
│   ├── requirements.txt
│   └── team-agreement.md
├── frontEnd/
│   ├── auth/
│   │   ├── login.html
│   │   ├── login.js
│   │   ├── register.html
│   │   └── register.js
│   ├── customer/
│   │   ├── Account.js
│   │   ├── cart.js
│   │   ├── checkout.html
│   │   ├── checkout.js
│   │   ├── customer.html
│   │   └── customer.js
│   ├── driver/
│   │   ├── driver.html
│   │   └── driver.js
│   ├── orders/
│   │   ├── order-details.html
│   │   ├── order-details.js
│   │   ├── order-history.html
│   │   ├── order-history.js
│   │   ├── order-management.html
│   │   └── order-management.js
│   ├── reports/
│   │   ├── reports.html
│   │   └── reports.js
│   ├── restaurant/
│   │   ├── restaurant-account.html
│   │   ├── restaurant-account.js
│   │   ├── restaurant.html
│   │   └── restaurant.js
│   ├── shared/
│   │   ├── Account.html
│   │   ├── api.js
│   │   ├── app.js
│   │   ├── format.js
│   │   └── styles.css
│   └── index.html
└── tests/
    ├── conftest.py
    ├── test_auth_routes.py
    ├── Test_cart.py
    ├── test_checkout.py
    ├── test_customers.py
    ├── test_customer_account_routes.py
    ├── test_delivery_end_to_end.py
    ├── test_delivery_progress.py
    ├── test_delivery_routes.py
    ├── test_delivery_service.py
    ├── test_delivery_storage.py
    ├── test_driver_flow.py
    ├── test_driver_storage.py
    ├── test_health.py
    ├── test_multiple_sub_tests.py
    ├── test_orders.py
    ├── test_order_cancel.py
    ├── test_order_creation.py
    ├── test_order_history_integrity.py
    ├── test_order_status.py
    ├── test_order_status_routes.py
    ├── test_order_storage.py
    ├── test_password_hashing.py
    ├── test_reports.py
    ├── test_restaurant_ownership.py
    ├── test_resturaunts.py
    ├── test_tokens.py
    └── test_unavailable_item.py
```
