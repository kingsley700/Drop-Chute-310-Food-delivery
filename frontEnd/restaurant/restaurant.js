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
loadRestaurants();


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
            throw new Error(
                `Request failed ${response.status}`
            );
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

function populateManagerRestaurantOptions() {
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
}
const restaurantManagerStatus =
    document.getElementById("restaurant-manager-status");
const itemManagerStatus =
    document.getElementById("item-manager-status");

document.getElementById("manager-restaurant-form")
    .addEventListener("submit", function (event) {
        event.preventDefault();

        restaurantManagerStatus.textContent =
            "Restaurant creation interface selected" +
            "This operation is not connected yet.";
    });

document.getElementById("edit-restaurant-button")
    .addEventListener("click", function () {
        restaurantManagerStatus.textContent =
            "Restaurant editiing interface selected" +
            "This operation is not connected yet.";
    });

document.getElementById("delete-restaurant-button")
    .addEventListener("click", function () {
        restaurantManagerStatus.textContent =
            "Restaurant delete interface selected" +
            "This operation is not connected yet.";
    });


function itemErrorMessage(status) {
    if (status === 403) {
        return "You do not have access to this restaurant.";
    }
    if (status === 404) {
        return "Restaurant not found.";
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
        } catch (error) {
            itemManagerStatus.textContent = "Could not reach the server.";
        }
    });
document.getElementById("edit-item-button")
    .addEventListener("click", function () {
        itemManagerStatus.textContent =
            "Menu item interface selected" +
            "This operation is not connected yet.";
    });
document.getElementById("delete-item-button")
    .addEventListener("click", function () {
        itemManagerStatus.textContent =
            "Menu item delete interface selected" +
            "This operation is not connected yet.";
    });