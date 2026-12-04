const customerId = getCustomerId();

const status = document.getElementById("order-status");
const errorMessage = document.getElementById("order-error");
const orderList = document.getElementById("order-list");

// what each status next status is. Recieved and cancelled are at the end so no buttons
const NEXT_STATUS = {
    processing: "in_progress",
    in_progress: "ready",
    ready: "out_for_delivery",
    out_for_delivery: "received"
};


async function loadOrders() {
    if (customerId === null) {
        window.location.href = "../auth/login.html";
        return;
    }

    try {
        const response = await apiFetch("/order/restaurant");

        const orders = await response.json();

        if (response.status === 403) {
            status.textContent = "Only restaurant accounts can manage orders";
            return;
        }

        if (!response.ok) {
            status.textContent = orders.detail || "Could not load orders";
            return;
        }

        if (orders.length === 0) {
            status.textContent = "Your restaurant has no orders yet";
            return;
        }

        displayOrders(orders);
    } catch (error) {
        console.error(error);
        status.textContent = "Unable to load orders";
    }
}


function displayOrders(orders) {
    status.textContent = "";

    orderList.replaceChildren();

    for (const order of orders) {
        const section = document.createElement("section");

        const title = document.createElement("h2");
        title.textContent = `Order #${order.id}`;

        //use name saved on order; old orders without names fall back to current restaurant
        const restaurantName = document.createElement("p");
        restaurantName.textContent = order.restaurant_name
            || "Restaurant unavailable";

        const date = document.createElement("p");
        date.textContent =
            `Date: ${new Date(order.created_at).toLocaleString()}`;

        const total = document.createElement("p");
        total.textContent = `Total: ${formatPrice(order.total)}`;

        const orderStatus = document.createElement("p");
        orderStatus.textContent = `Status: ${formatStatus(order.status)}`;

        section.appendChild(title);
        section.appendChild(restaurantName);
        section.appendChild(date);
        section.appendChild(total);
        section.appendChild(orderStatus);

        //only show button for next button. Completed get none
        const nextStatus = NEXT_STATUS[order.status];
        if (nextStatus) {
            const button = document.createElement("button");
            button.textContent = `Move to ${formatStatus(nextStatus)}`;
            button.addEventListener("click", () => {
                moveOrder(order.id, nextStatus, button);
            });
            section.appendChild(button);
        }
        orderList.appendChild(section);
    }
}


async function moveOrder(orderId, nextStatus, button) {
    errorMessage.textContent = "";
    button.disabled = true; //stops a double click

    try {
         const response = await apiFetch(`/order/${orderId}/status`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: nextStatus })
    });

        const data = await response.json();

        if (!response.ok) {
            errorMessage.textContent = `Order #${orderId}: ${data.detail || "Could not change status."}`;
        }

        await loadOrders();
    
    } catch (error) {
        console.error(error);
        errorMessage.textContent = `Order #${orderId}: unable to change status.`;
        button.disabled = false;
    }
}


function formatPrice(price) {
    return Number(price).toLocaleString("en-CA", {
        style: "currency",
        currency: "CAD"
    });
}


// Return to restaurant side
document.getElementById("back-button").addEventListener("click", () => {
    window.location.href = "../restaurant/restaurant.html";
});

loadOrders();
