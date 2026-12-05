# Drop Chute
>Food delivery project for COSC 310. \
Team Name: Drop Chute


Lab Section:
>L02 - Tuesday 2-4pm \
This repository contains Drop Chute's submission for Milestone 2. The application allows customers to register, sign in, discover restaurants, browse menus, build a shopping cart, and validate it for checkout. It also supports restaurant and menu management for restaurant users and administrators.\
Implemented so far: a FastAPI backend with a layered architecture (Route → Service → Repository → JSON) and a plain HTML/JavaScript frontend that talks to the REST API. Customers can register, sign in with a token, view and update their account and delivery address, and deactivate their account. Account and cart routes are protected by a shared sign-in check that returns 401 for a missing, invalid or expired token and 403 for another customer's account or cart. Carts hold items from one restaurant, with subtotal, tax and total calculated by the backend, and checkout validation re-checks the customer, cart and current menu prices.\

# Running with Docker (Milestone 3)
Everything needed is in `docs/milestone3`: the two images (`backend.tar`, `frontend.tar`), their Dockerfiles, `docker-compose.yml` (with all configuration and environment variables) and the demonstration data (`data/`, built into the backend image). Only Docker (with Docker Compose) is required. Nothing has to be edited or installed.

## 1. Load the images
From `docs/milestone3`:
```bash
docker load -i backend.tar
docker load -i frontend.tar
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

Ports 5500 and 8000 must be free.\
Stop with `docker compose down`. This also resets all data to the demonstration data, so every run starts the same.

## 3. Log in
Log in at **http://localhost:5500/auth/login.html**. Every account uses the password **`Password123`**.\nAfter logging in, the customer lands on the customer page. The other roles land on the home page with a "no permission" message, and use **Restaurant side** from there.

| Role | Email | Can |
|---|---|---|
| customer | `customer@dropchute.com` | Browse restaurants, cart, checkout, order history, track deliveries |
| restaurant | `restaurant@dropchute.com` | Owns **Golden Island**: menu, orders, deliveries |
| delivery (drivers) | `vassi@dropchute.com`, `teppei@dropchute.com`, `rayan@dropchute.com` | Can be assigned to deliveries (driver ids 5, 6, 7). Sign in only, no driver pages yet |
| reporting | `reporting@dropchute.com` | Reports |
| admin | `admin@dropchute.com` | Reports |

The demonstration data includes 3 restaurants with menus, 3 drivers (the delivery accounts above), and 4 orders from the customer at Golden Island: 2 delivered (`received`, counted in the reports), 1 `ready` for delivery, and 1 new (`processing`).

## 4. Demonstration scenarios
1. **Customer orders food:** log in as the customer, open a restaurant, add items to the cart, go to checkout and place the order. Open **Order history** to see it with the earlier orders.
2. **Restaurant manages its menu and orders:** log in as the restaurant, then open **Restaurant side** from the home page. Edit Golden Island's menu, then open **Orders** and move order 4 from `processing` to `in_progress` to `ready`.
3. **Delivery is tracked and completed** (API only, at http://localhost:8000/docs). Click **Authorize**, sign in with the restaurant account (email as the username), then:
   1. `POST /deliveries` with `{"order_id": 3}`
   2. `POST /deliveries/{delivery_id}/driver` with `{"driver_id": 5}` (Vassi)
   3. `POST /deliveries/{delivery_id}/driver/confirm`
   4. `PATCH /deliveries/{delivery_id}/status` with `{"status": "out_for_delivery"}`
   5. Log out, authorize as the customer, and track it with `GET /orders/3/delivery`.
   6. Authorize as the restaurant again and run `POST /deliveries/{delivery_id}/complete`. Order 3 becomes `received`.
4. **Reports:** log in as the reporting (or admin) account, then open **Restaurant side** and **Reports** to see revenue, most ordered items and order status counts. Completed deliveries from scenario 3 are counted.

## Rebuilding the images (developers)
From `docs/milestone3`, after code changes:
```bash
docker compose build
docker save -o backend.tar drop-chute-backend:milestone3
docker save -o frontend.tar drop-chute-frontend:milestone3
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
```bash
uvicorn app.main:app --reload
```

>The API will be available at **http://127.0.0.1:8000**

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
| POST | `/auth/login`                                       | Sign in and return an access token                           |
| POST | `/customers`                                        | Register a new customer                                      |
| GET | `/customers/{customer_id}`                           | View your account details                                    |
| PATCH | `/customers/{customer_id}`                         | Update your delivery address                                 |
| POST | `/customers/{customer_id}/deactivate`               | Deactivate your account                                      |
| GET | `/restaurants`                                       | List all restaurants and their menus                         |
| GET | `/restaurants/mine`                                  | List restaurants owned by the signed-in customer             |
| POST | `/CreateRestaurant`                                 | Create a restaurant owned by the signed-in customer          |
| POST | `/restaurants/{restaurant_id}/items`                | Add a menu item to a restaurant you own                      |
| PATCH | `/restaurants/{restaurant_id}`                     | Update a restaurant you own                                  |
| PATCH | `/restaurants/{restaurant_id}/items/{item_name}`   | Update a menu item at a restaurant you own                   |
| GET | `/customers/{customer_id}/cart`                      | Get the customer's active cart                               |
| POST | `/customers/{customer_id}/cart`                     | Create or retrieve the customer's active cart                |
| DELETE | `/customers/{customer_id}/cart`                   | Clear the customer's active cart                             |
| POST | `/customers/{customer_id}/cart/items`               | Add an item to the active cart                               |
| PATCH | `/customers/{customer_id}/cart/items/{item_name}`  | Update a cart item's quantity                                |
| DELETE | `/customers/{customer_id}/cart/items/{item_name}` | Remove an item from the active cart                          |
| POST | `/customers/{customer_id}/checkout/validate`        | Validate the active cart against the current menu and prices |
| POST | `/customers/{customer_id}/orders`                   | Place an order from the active cart                          |
| GET | `/customers/{customer_id}/orders`                    | List the customer's orders                                   |
| GET | `/customers/{customer_id}/orders/{order_id}`         | Get details for a specific order                             |
| POST | `/deliveries`                                       | Create a delivery for a ready order at a restaurant you own  |
| POST | `/deliveries/{delivery_id}/driver`                  | Assign a driver to a delivery (moves it to driver_assigned)  |
| POST | `/deliveries/{delivery_id}/driver/confirm`          | Confirm the assigned driver (moves it to driver_confirmed)   |
| GET | `/deliveries/{delivery_id}`                          | Track a delivery: its order, driver and current step         |
| GET | `/orders/{order_id}/delivery`                        | Track an order's delivery                                    |
| PATCH | `/deliveries/{delivery_id}/status`                 | Move a delivery to its next step, keeping its order in step  |
| POST | `/deliveries/{delivery_id}/complete`                | Complete a delivery and mark its order received              |

### Delivery steps
A delivery moves one step at a time, and its order always has the matching status. Skipping a step or going backwards returns 409, and a rejected update leaves both the delivery and the order unchanged.

| Delivery step      | Order status       | How it is reached                                                |
|--------------------|--------------------|------------------------------------------------------------------|
| `created`          | `ready`            | `POST /deliveries`                                               |
| `driver_assigned`  | `ready`            | `POST /deliveries/{delivery_id}/driver`                          |
| `driver_confirmed` | `ready`            | `POST /deliveries/{delivery_id}/driver/confirm`                  |
| `out_for_delivery` | `out_for_delivery` | `PATCH /deliveries/{delivery_id}/status`, needs a confirmed driver |
| `completed`        | `received`         | `POST /deliveries/{delivery_id}/complete`, order moves to completed orders and is counted in the reports |


### Interactive docs
FastAPI provides auto-generated interactive API documentation at: 
**http://127.0.0.1:8000/docs**

### Representative Data
Cart, Customer, Delivery, Order, and Restaurant data lives at: 
```bash
data/carts.json
data/customers.json
data/deliveries.json
data/orders.json
data/restaurants.json
```

# Repository Structure
```bash
Drop-Chute-310-Food-delivery/
├── .github\workflows
│   └── python-app.yaml
├── app/
│   ├── exceptions.py
│   ├── main.py
│   ├── security.py
│   ├── tokens.py
│   ├── api\routes/
│   │   ├── auth_routes.py
│   │   ├── cart.py
│   │   ├── checkout_routes.py
│   │   ├── dependencies.py
│   │   ├── order_routes.py
│   │   └── restaurants.py
│   ├── repositories/
│   │   ├── cart_repo.py
│   │   ├── customer_repository.py
│   │   ├── order_repo.py
│   │   └── restaurant_repository.py
│   ├── schemas/
│   │   ├── authschema.py
│   │   ├── cart.py
│   │   ├── customerschema.py
│   │   ├── health.py
│   │   ├── home.py
│   │   ├── order.py 
│   │   └── restaurantschemas.py
│   └── services/
│       ├── auth_service.py
│       ├── cart_service.py
│       ├── checkout_service.py
│       ├── customer_services.py
│       ├── order_service.py
│       └── restaurant_services.py
├── data/
│   ├── carts.json
│   ├── customers.json
│   ├── orders.json
│   └── restaurants.json
├── docs/
│   ├── .gitignore
│   ├── PROVENANCE.md
│   ├── README.md
│   ├── requirements.txt
│   └── team-agreement.md
├── frontEnd/
│   ├── Account.html
│   ├── Account.js
│   ├── api.js
│   ├── app.js
│   ├── cart.js
│   ├── checkout.html
│   ├── checkout.js
│   ├── customer.html
│   ├── customer.js
│   ├── index.html
│   ├── login.html
│   ├── login.js
│   ├── order-details.html
│   ├── order-details.js
│   ├── order-history.html
│   ├── order-history.js
│   ├── register.html
│   ├── register.js
│   ├── restaurant-account.html
│   ├── restaurant-account.js
│   ├── restaurant.html
│   ├── restaurant.js
│   └── styles.css
└── tests/
    ├── __pycache__/
    ├── test_auth_routes.py
    ├── Test_cart.py
    ├── test_checkout.py
    ├── test_customer_account_routes.py
    ├── test_customers.py
    ├── test_health.py
    ├── test_orders.py
    ├── test_password_hashing.py
    ├── test_restaurant_ownership.py
    ├── test_resturaunts.py
    ├── test_tokens.py
    └── tests_multiple_sub_tests.py
```
