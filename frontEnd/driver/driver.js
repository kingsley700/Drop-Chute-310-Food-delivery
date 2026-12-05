// Driver page: shows the signed-in driver's current delivery (or none),
// and lets them mark it delivered once the restaurant has sent it out.

const statusElement = document.getElementById("driver-status");
const errorElement = document.getElementById("driver-error");
const detailsElement = document.getElementById("delivery-details");
const deliveredButton = document.getElementById("delivered-button");
const noteElement = document.getElementById("delivery-note");

// checks again every 30 seconds, so a newly assigned order shows up without reloading
const REFRESH_MS = 30000;

let currentDelivery = null;


async function loadCurrentDelivery() {
    if (!getToken()) {
        window.location.href = "../auth/login.html";
        return;
    }

    try {
        const response = await apiFetch("/deliveries/me/current");
        const data = await response.json();

        if (response.status === 403) {
            statusElement.textContent = "Only delivery accounts can use the driver page.";
            detailsElement.hidden = true;
            return;
        }

        if (!response.ok) {
            statusElement.textContent = data.detail || "Could not load your delivery.";
            return;
        }

        displayDelivery(data);

    } catch (error) {
        console.error(error);
        statusElement.textContent = "Could not reach the server. Please try again.";
    }
}


function displayDelivery(delivery) {
    currentDelivery = delivery;

    if (delivery === null) {
        statusElement.textContent = "You have no current delivery.";
        detailsElement.hidden = true;
        return;
    }

    const order = delivery.order;
    statusElement.textContent = "";

    document.getElementById("delivery-order-number").textContent = `Order #${order.id}`;
    document.getElementById("delivery-restaurant").textContent =
        `Pick up from: ${order.restaurant_name || "Restaurant unavailable"}`;
    document.getElementById("delivery-address").textContent =
        `Deliver to: ${order.delivery_address || "Not recorded"}`;
    document.getElementById("delivery-step").textContent = `Status: ${formatStatus(order.status)}`;

    const items = document.getElementById("delivery-items");
    items.replaceChildren();
    for (const item of order.items) {
        const li = document.createElement("li");
        li.textContent = `${item.name} x ${item.quantity}`;
        items.appendChild(li);
    }

    document.getElementById("delivery-total").textContent = `Total: ${formatPrice(order.total)}`;

    // can only be delivered once the restaurant has sent it out
    const outForDelivery = delivery.status === "out_for_delivery";
    deliveredButton.hidden = !outForDelivery;
    deliveredButton.disabled = false;
    noteElement.textContent = outForDelivery
        ? ""
        : "Waiting for the restaurant to send the order out for delivery.";

    detailsElement.hidden = false;
}


deliveredButton.addEventListener("click", async () => {
    if (currentDelivery === null) {
        return;
    }
    if (!confirm(`Mark order #${currentDelivery.order.id} as delivered?`)) {
        return;
    }

    errorElement.textContent = "";
    deliveredButton.disabled = true; //stops a double click

    try {
        const response = await apiFetch(`/deliveries/${currentDelivery.id}/complete`, { method: "POST" });
        const data = await response.json();

        if (!response.ok) {
            errorElement.textContent = data.detail || "Could not mark the order as delivered.";
        }

        await loadCurrentDelivery();

    } catch (error) {
        console.error(error);
        errorElement.textContent = "Could not reach the server. Please try again.";
        deliveredButton.disabled = false;
    }
});


function formatPrice(price) {
    return Number(price).toLocaleString("en-CA", {
        style: "currency",
        currency: "CAD"
    });
}


document.getElementById("refresh-button").addEventListener("click", loadCurrentDelivery);

document.getElementById("sign-out-button").addEventListener("click", () => {
    clearToken();
    window.location.href = "../auth/login.html";
});

requireRole("delivery").then(user => {
    if (!user) {
        return;
    }
    loadCurrentDelivery();
    setInterval(loadCurrentDelivery, REFRESH_MS);
});