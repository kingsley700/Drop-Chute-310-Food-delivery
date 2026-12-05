const customerId = getCustomerId();

const status = document.getElementById("order-status");
const errorMessage = document.getElementById("order-error");
const orderList = document.getElementById("order-list");

// what each status next status is. Recieved and cancelled are at the end so no buttons
// steps the restaurant moves itself. After ready, the order goes through its delivery
const NEXT_STATUS = {
    processing: "in_progress",
    in_progress: "ready"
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

        if (order.delivery || order.status === "ready") {
            const driver = document.createElement("p");
            driver.textContent = formatDriver(order.delivery);
            section.appendChild(driver);
        }

        const action = nextAction(order);
        if (action.button) {
            const button = document.createElement("button");
            button.textContent = action.button;
            button.addEventListener("click", () => {
                runAction(order.id, button, action.path, action.options);
            });
            section.appendChild(button);
        } else if (action.note) {
            const note = document.createElement("p");
            note.textContent = action.note;
            section.appendChild(note);
        }
        orderList.appendChild(section);
    }
}


// What the restaurant can do next with an order. Ready orders get a driver, then go out with that driver.
// Once out for delivery, the driver marks it received from the driver page.
function nextAction(order) {
    const delivery = order.delivery;

    if (order.status === "ready") {
        if (delivery && delivery.status === "driver_confirmed") {
            return jsonAction("Send Out for Delivery", `/deliveries/${delivery.id}/status`, "PATCH",
                { status: "out_for_delivery" });
        }
        return { button: "Assign Driver", path: `/orders/${order.id}/delivery/driver`, options: { method: "POST" } };
    }

    if (order.status === "out_for_delivery") {
        return { note: "Waiting for the driver to deliver it." };
    }

    //only show button for next status. Received and cancelled get none
    const nextStatus = NEXT_STATUS[order.status];
    if (nextStatus) {
        return jsonAction(`Move to ${formatStatus(nextStatus)}`, `/order/${order.id}/status`, "PATCH",
            { status: nextStatus });
    }
    return {};
}


function jsonAction(label, path, method, body) {
    return {
        button: label,
        path: path,
        options: {
            method: method,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
        }
    };
}


async function runAction(orderId, button, path, options) {
    errorMessage.textContent = "";
    button.disabled = true; //stops a double click

    try {
        const response = await apiFetch(path, options);

        const data = await response.json();

        if (!response.ok) {
            errorMessage.textContent = `Order #${orderId}: ${data.detail || "Could not update the order."}`;
        }

        await loadOrders();

    } catch (error) {
        console.error(error);
        errorMessage.textContent = `Order #${orderId}: unable to update the order.`;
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
