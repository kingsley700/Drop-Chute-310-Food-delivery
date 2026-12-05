const customerId = getCustomerId();
const orderId = new URLSearchParams(window.location.search).get("order_id");

const status = document.getElementById("order-status");
const details = document.getElementById("order-details");
const items = document.getElementById("order-items");
const cancelButton = document.getElementById("cancel-button");
const cancelError = document.getElementById("cancel-error")

// statuses a customer can still cancel. Same list as OrderStatus.cancellable_status in app/schemas/order.py
const CANCELLABLE_STATUS = ["processing", "in_progress", "ready", "out_for_delivery"];

async function loadOrder() {
    if (customerId === null) {
        window.location.href = "../auth/login.html";
        return;
    }

    if (!orderId) {
        status.textContent = "No order ID provided.";
        return;
    }

    try {
        const response = await apiFetch(
            `/order/customers/${customerId}/orders/${orderId}`
        );

        const order = await response.json();

        if (!response.ok) {
            status.textContent = order.detail || "Could not load order.";
            return;
        }

        const restaurantResponse = await apiFetch("/restaurants");
        const restaurants = await restaurantResponse.json();

        const restaurant = restaurants.find(
            r => r.id === order.restaurant_id
        );

        displayOrder(order, restaurant);

    } catch (error) {
        console.error(error);
        status.textContent = "Unable to load order.";
    }
}


function displayOrder(order, restaurant) {
    status.textContent = "Order loaded successfully.";

    //use name saved on order, old orders without name fall back to current restaurant
    document.getElementById("restaurant-name").textContent =
        order.restaurant_name || (restaurant ? restaurant.name : "Restaurant unavailable");

    //use address saved on order, old orders without address show 'not recorded'
    document.getElementById("order-address").textContent =
        `Delivery address: ${order.delivery_address || "Not recorded"}`;

    document.getElementById("order-driver").textContent = formatDriver(order.delivery);

    document.getElementById("order-status-label").textContent =
        `Status: ${formatStatus(order.status)}`;

    // only show cancel button while the order can be cancelled
    cancelButton.hidden = !CANCELLABLE_STATUS.includes(order.status);

    items.replaceChildren();

    for (const item of order.items) {
        const li = document.createElement("li");
        li.textContent = `${item.name} - ${formatPrice(item.price)} x ${item.quantity}`;
        items.appendChild(li);
    }

    document.getElementById("order-subtotal").textContent =
        `Subtotal: ${formatPrice(order.subtotal)}`;

    document.getElementById("order-tax").textContent =
        `Tax: ${formatPrice(order.tax)}`;

    document.getElementById("order-total").textContent =
        `Total: ${formatPrice(order.total)}`;

    document.getElementById("order-date").textContent =
        `Date: ${new Date(order.created_at).toLocaleString()}`;

    document.getElementById("order-number").textContent =
        `Order ID: ${order.id}`;

    details.hidden = false;
}


function formatPrice(price) {
    return Number(price).toLocaleString("en-CA", {
        style: "currency",
        currency: "CAD"
    });
}


// Cancel the order, after the customer confirms
cancelButton.addEventListener("click", async () => {
    if (!confirm(`Cancel order #${orderId}? This cannot be undone.`)) {
        return;
    }

    cancelError.textContent = "";
    cancelButton.disabled = true; // stops a double click

    try {
        const response = await apiFetch(`/order/me/orders/${orderId}/cancel`, {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok) {
            cancelError.textContent = data.detail || "Could not cancel the order.";
        }

        // reload so the page shows the real status. After an error (e.g. 409 because the order
        // was received meanwhile) this also hides the button if it can no longer be cancelled
        cancelButton.disabled = false;
        await loadOrder();

        if (response.ok) {
            status.textContent = "Order cancelled.";
        }

    } catch (error) {
        console.error(error);
        cancelError.textContent = "Unable to cancel the order.";
        cancelButton.disabled = false;
    }
});


// Return to shopping
document.getElementById("back-button").addEventListener("click", () => {
    window.location.href = "../customer/customer.html";
});

loadOrder();