let restaurants = [];

async function loadRestaurants() {

    try {
        const response = await apiFetch(
            "/restaurants/mine"
        );

        if (!response.ok) {
            throw new Error(
                `HTTP error ${response.status}`
            );

        }

        restaurants = await response.json();
        populateManagerRestaurantOptions();

    } catch (error) {
        console.error("Could not load restaurants: ", error);

        document.getElementById("restaurant-manager-status").textContent =
            "Unable to load restaurants. Please try again.";
    }
}
requireRole("restaurant").then(user => {
    if (user) {
        loadRestaurants();
    }
});


const createForm = document.getElementById(
    "create-restaurant-form"
);

const createStatus = document.getElementById(
    "create-status"
);
createForm.addEventListener("submit", async function (event) {

    event.preventDefault()

    const name = document.getElementById(
        "new-restaurant-name"
    ).value.trim();

    const cuisine = document.getElementById(
        "new-restaurant-cuisine"
    ).value.trim();

    if (!name || !cuisine) {
        createStatus.textContent =
            "Please enter a name and cuisine.";
        return;
    }

    const newRestaurant = {
        name: name,
        cuisine: cuisine,
        items: []
    };

    createStatus.textContent = "Creating Restaurant...";

    try {

        const response = await apiFetch(
            "/restaurants",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(newRestaurant)
            }
        );

        if (!response.ok) {
            const data = await response.json();
            createStatus.textContent =
                typeof data.detail === "string" ? data.detail : "Could not create restaurant.";
            return;
        }

        const createdRestaurant = await response.json();

        createStatus.textContent =
            `Successfully created ${createdRestaurant.name}!`;

        createForm.reset();

        await loadRestaurants();
    } catch (error) {
        console.error("Could not create restaurant:", error);

        createStatus.textContent =
            "Could not create restaurant. Check API and try again.";
    }
});
const managerItemRestaurant =
    document.getElementById("manager-item-restaurant");
const managerRestaurantSelect =
    document.getElementById("manager-restaurant-select");

function populateManagerRestaurantOptions() {
    // Remember which restaurant was chosen so a reload does not clear it
    const selectedId = managerItemRestaurant.value;

    managerItemRestaurant.replaceChildren();

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Choose a restaurant";

    managerItemRestaurant.appendChild(placeholder);

    for (const restaurant of restaurants) {
        const option = document.createElement("option");

        option.value = restaurant.id
        option.textContent =
            `${restaurant.name} - ${restaurant.cuisine}`;

        managerItemRestaurant.appendChild(option);
      }

    if (restaurants.some(restaurant => restaurant.id === selectedId)) {
        managerItemRestaurant.value = selectedId;
    }
    // Copy the same options into the Manage Restaurants dropdown
    const editSelectedId = managerRestaurantSelect.value;
    managerRestaurantSelect.innerHTML = managerItemRestaurant.innerHTML;
    managerRestaurantSelect.value = editSelectedId;

    populateItemOptions();
}
const managerItemSelect =
    document.getElementById("manager-item-select");
const managerItemForm =
    document.getElementById("manager-item-form");

function getSelectedRestaurant() {
    return restaurants.find(
        restaurant => restaurant.id === managerItemRestaurant.value
    );
}
// Fills the item dropdown with the menu of the chosen restaurant
function populateItemOptions() {
    managerItemSelect.replaceChildren();

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Choose an item";
    managerItemSelect.appendChild(placeholder);

    const restaurant = getSelectedRestaurant();
    if (!restaurant) {
        return;
    }

    for (const item of restaurant.items) {
        const option = document.createElement("option");

        option.value = item.name;
        option.textContent = `${item.name} - $${Number(item.price).toFixed(2)}`;

        managerItemSelect.appendChild(option);
    }
}

managerItemRestaurant.addEventListener("change", function () {
    populateItemOptions();
    managerItemForm.reset();
    itemManagerStatus.textContent = "";
});
// Copies the chosen item's details into the form so they can be changed
managerItemSelect.addEventListener("change", function () {
    const restaurant = getSelectedRestaurant();
    const item = restaurant && restaurant.items.find(
        menuItem => menuItem.name === managerItemSelect.value
    );

    if (!item) {
        managerItemForm.reset();
        return;
    }

    document.getElementById("manager-item-name").value = item.name;
    document.getElementById("manager-item-price").value = item.price;
    document.getElementById("manager-item-description").value = item.description || "";
});

const restaurantManagerStatus =
    document.getElementById("restaurant-manager-status");
const itemManagerStatus =
    document.getElementById("item-manager-status");

// Copies the chosen restaurant's details into the form so they can be changed
managerRestaurantSelect.addEventListener("change", function () {
    const restaurant = restaurants.find(
        r => r.id === managerRestaurantSelect.value
    );

    document.getElementById("manager-restaurant-name").value =
        restaurant ? restaurant.name : "";
    document.getElementById("manager-restaurant-cuisine").value =
        restaurant ? restaurant.cuisine : "";
    restaurantManagerStatus.textContent = "";
});

document.getElementById("edit-restaurant-button")
    .addEventListener("click", async function () {
        const restaurantId = managerRestaurantSelect.value;
        const name = document.getElementById("manager-restaurant-name").value.trim();
        const cuisine = document.getElementById("manager-restaurant-cuisine").value.trim();

        if (!restaurantId) {
            restaurantManagerStatus.textContent = "Please choose a restaurant.";
            return;
        }
        if (!name || !cuisine) {
            restaurantManagerStatus.textContent = "Please enter a name and cuisine.";
            return;
        }

        try {
            const response = await apiFetch(
                `/restaurants/${restaurantId}`,
                {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name: name, cuisine: cuisine })
                }
            );
            const data = await response.json();

            if (!response.ok) {
                restaurantManagerStatus.textContent =
                    typeof data.detail === "string" ? data.detail : "Could not update restaurant.";
                return;
            }

            restaurantManagerStatus.textContent = `Updated ${data.name}.`;
            await loadRestaurants();
        } catch (error) {
            restaurantManagerStatus.textContent = "Could not reach the server.";
        }
    });

document.getElementById("delete-restaurant-button")
    .addEventListener("click", async function () {
        const restaurant = restaurants.find(
            r => r.id === managerRestaurantSelect.value
        );

        if (!restaurant) {
            restaurantManagerStatus.textContent = "Please choose a restaurant.";
            return;
        }
        if (!confirm(`Delete ${restaurant.name} and its whole menu? This cannot be undone.`)) {
            return;
        }

        try {
            const response = await apiFetch(
                `/restaurants/${restaurant.id}`,
                { method: "DELETE" }
            );

            if (!response.ok) {
                const data = await response.json();
                restaurantManagerStatus.textContent = typeof data.detail === "string" ? data.detail : "Could not delete restaurant.";
                return;
            }

            restaurantManagerStatus.textContent = `Deleted ${restaurant.name}.`;
            managerRestaurantSelect.value = "";
            document.getElementById("manager-restaurant-name").value = "";
            document.getElementById("manager-restaurant-cuisine").value = "";
            await loadRestaurants();
        } catch (error) {
            restaurantManagerStatus.textContent = "Could not reach the server.";
        }
    });


function itemErrorMessage(status) {
    if (status === 403) {
        return "You do not have access to this restaurant.";
    }
    if (status === 404) {
        return "Restaurant item not found.";
    }
    if (status === 409) {
        return "That item is already on this restaurant's menu.";
    }
    if (status === 422) {
        return "Some of the details you entered are not valid.";
    }
    return "Something went wrong. Please try again.";
}


document.getElementById("manager-item-form")
    .addEventListener("submit", async function (event) {
        event.preventDefault();

        if (!managerItemRestaurant.value) {
            itemManagerStatus.textContent = "Please choose a restaurant.";
            return;
        }

        const newItem = {
            name: document.getElementById("manager-item-name").value.trim(),
            price: Number(document.getElementById("manager-item-price").value),
            description: document.getElementById("manager-item-description").value.trim() || null
        };

        try {
            const response = await apiFetch(
                `/restaurants/${managerItemRestaurant.value}/items`,
                {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(newItem)
                }
            );
            const data = await response.json();

            if (!response.ok) {
                itemManagerStatus.textContent =
                    typeof data.detail === "string" ? data.detail : "Could not add item.";
                return;
            }

            itemManagerStatus.textContent = `Added ${data.name} to the menu.`;
            event.target.reset();
            await loadRestaurants();

        } catch (error) {
            itemManagerStatus.textContent = "Could not reach the server.";
        }
    });
document.getElementById("edit-item-button")
    .addEventListener("click", async function () {
        const restaurantId = managerItemRestaurant.value;
        const originalName = managerItemSelect.value;

        if (!restaurantId) {
            itemManagerStatus.textContent = "Please choose a restaurant.";
            return;
        }
        if (!originalName) {
            itemManagerStatus.textContent = "Please choose an item to edit.";
            return;
        }

        const name = document.getElementById("manager-item-name").value.trim();
        const priceText = document.getElementById("manager-item-price").value;
        const price = Number(priceText);
        const description = document.getElementById("manager-item-description").value.trim();

        if (!name) {
            itemManagerStatus.textContent = "Please enter an item name.";
            return;
        }
        if (priceText === "" || Number.isNaN(price) || price < 0) {
            itemManagerStatus.textContent = "Please enter a valid price.";
            return;
        }

        const updates = {
            name: name,
            price: price,
            description: description
        };

        itemManagerStatus.textContent = "Saving changes...";

        try {
            const response = await apiFetch(
                `/restaurants/${restaurantId}/items/${encodeURIComponent(originalName)}`,
                {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(updates)
                }
            );
            const data = await response.json();

            if (!response.ok) {
                itemManagerStatus.textContent =
                    typeof data.detail === "string" ? data.detail : itemErrorMessage(response.status);
                return;
            }

            itemManagerStatus.textContent = `Updated ${data.name}.`;
            managerItemForm.reset();
            await loadRestaurants();
        } catch (error) {
            console.error("Could not update item:", error);
            itemManagerStatus.textContent = "Could not reach the server.";
        }
    });
document.getElementById("delete-item-button")
    .addEventListener("click", async function () {
        const restaurantId = managerItemRestaurant.value;
        const itemName = managerItemSelect.value;

        if (!restaurantId || !itemName) {
            itemManagerStatus.textContent = "Please choose a restaurant and an item.";
            return;
        }
        if (!confirm(`Delete ${itemName} from the menu?`)) {
            return;
        }

        try {
            const response = await apiFetch(
                `/restaurants/${restaurantId}/items/${encodeURIComponent(itemName)}`,
                { method: "DELETE" }
            );

            if (!response.ok) {
                const data = await response.json();
                itemManagerStatus.textContent = typeof data.detail === "string" ? data.detail : itemErrorMessage(response.status);
                return;
            }

            itemManagerStatus.textContent = `Deleted ${itemName}.`;
            managerItemForm.reset();
            await loadRestaurants();
        } catch (error) {
            itemManagerStatus.textContent = "Could not reach the server.";
        }
    });