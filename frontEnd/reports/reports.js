// loads one report into its table, shows a message for errors or empty results
async function loadReport(path, statusId, tableId, emptyMessage, buildRow) {
    const status = document.getElementById(statusId);
    const table = document.getElementById(tableId);

    try {
        const response = await apiFetch(path);
        const data = await response.json();

        if (!response.ok) {
            status.textContent = data.detail || "Could not load report.";
            table.hidden = true;
            return;
        }

        if (data.length === 0) {
            status.textContent = emptyMessage;
            table.hidden = true;
            return;
        }

        table.querySelector("tbody").replaceChildren(...data.map(buildRow));
        status.textContent = "";
        table.hidden = false;

    } catch (error) {
        console.error(error);
        status.textContent = "Unable to load report.";
        table.hidden = true;
    }
}


function makeRow(values) {
    const row = document.createElement("tr");
    for (const value of values) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.appendChild(cell);
    }
    return row;
}


function revenueRow(restaurant) {
    return makeRow([restaurant.restaurant_name, formatPrice(restaurant.revenue)]);
}


// tied quantities share a rank (1, 1, 3), the backend already sorts ties by name
function itemRow(item, index, items) {
    let rank = index + 1;
    while (rank > 1 && items[rank - 2].quantity === item.quantity) {
        rank--;
    }
    return makeRow([rank, item.item_name, item.restaurant_name, item.quantity]);
}


function statusCountRow(row) {
    return makeRow([formatStatus(row.status), row.count]);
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


// shows message when not authenticated
if (!localStorage.getItem("access_token")) {
    document.getElementById("reports-content").hidden = true;
    document.getElementById("auth-message").hidden = false;
} else {
    async function loadReports() {
        loadReport("/reports/revenue", "revenue-status", "revenue-table",
            "No received orders yet, so there is no revenue to show.", revenueRow);

        loadReport("/reports/most-ordered-items", "items-status", "items-table",
            "No received orders yet, so there are no items to rank.", itemRow);

        loadReport("/reports/order-status-counts", "status-counts-status", "status-counts-table",
            "No orders yet, so there are no counts to show.", statusCountRow);
    }

    loadReports();
}