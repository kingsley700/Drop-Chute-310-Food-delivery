import json
from uuid import UUID
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.repositories import customer_repository, restaurant_repository as repo
from app.services import restaurant_services as service
from app.schemas.restaurantschemas import Restaurant, RestaurantCreate, RestaurantItem
from app.tokens import create_access_token
from app.exceptions import NotFoundError

GOLDEN_ISLAND_ID = UUID("b6a58c65-6e0f-4d3d-af12-f95af139573a")
BAMBOO_CHOPSTICKS_ID = UUID("6fea0a67-0de0-4513-8ee3-eb10ed2535f1")
CHIPOTLE_ID = UUID("571a0f53-f2bf-43f9-8c60-2a8d369301ea")
UNKNOWN_ID = UUID("247d66a6-1b4d-46d5-9a34-2257c5ab1ca2")

client = TestClient(app)


@pytest.fixture
def restaurant_file(tmp_path, monkeypatch):
    # One signed-in customer (id 1) who owns all three restaurants
    customers = tmp_path / "customers.json"
    customers.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(customer_repository, "filep", str(customers))
    customer_repository.create_customer(
        "Sam Graham", "sam@gmail.com", "hash1", "755 Academy Way",
        role="restaurant"
    )

    data = [
        {
            "id": str(GOLDEN_ISLAND_ID),
            "name": "Golden Island",
            "cuisine": "Chinese",
            "owner_id": 1,
            "items": [{"name": "Can Pop", "price": 2.25, "available": True}],
        },
        {
            "id": str(BAMBOO_CHOPSTICKS_ID),
            "name": "Bamboo Chopsticks",
            "cuisine": "Vietnamese",
            "owner_id": 1,
            "items": [],
        },
        {
            "id": str(CHIPOTLE_ID),
            "name": "Chipotle",
            "cuisine": "Mexican",
            "owner_id": 1,
            "items": [],
        },
    ]
    file = tmp_path / "restaurants.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(repo, "filep", str(file))
    return file


def auth():
    """Token for customer 1, who owns the test restaurants."""
    return {"Authorization": "Bearer " + create_access_token(1)}


def read_file(file):
    return json.loads(file.read_text(encoding="utf-8"))


# API tests


def test_list_restaurants(restaurant_file):
    response = client.get("/restaurants")
    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == [
        str(GOLDEN_ISLAND_ID),
        str(BAMBOO_CHOPSTICKS_ID),
        str(CHIPOTLE_ID),
    ]
    for restaurant in response.json():
        Restaurant(**restaurant)


def test_empty_restaurants(restaurant_file):
    restaurant_file.write_text("[]")
    assert client.get("/restaurants").json() == []


def test_create_restaurant(restaurant_file):
    # customer 1 already owns restaurants, so a new restaurant account creates this one
    customer_repository.create_customer(
        "New Owner", "new@gmail.com", "hash2", "1 Main St", role="restaurant"
    )
    response = client.post(
        "/restaurants",
        json={"name": "Tossings", "cuisine": "Italian"},
        headers={"Authorization": "Bearer " + create_access_token(2)},
    )
    assert response.status_code == 201
    created = response.json()
    assert created["name"] == "Tossings"
    assert str(UUID(created["id"])) == created["id"]
    assert created["items"] == []


def test_create_invalid_restaurant(restaurant_file):
    assert (
        client.post(
            "/restaurants", json={"name": "Tossings"}, headers=auth()
        ).status_code
        == 422
    )


def test_add_item(restaurant_file):
    response = client.post(
        f"/restaurants/{CHIPOTLE_ID}/items",
        json={"name": "Burrito", "price": 12},
        headers=auth(),
    )
    assert response.status_code == 201
    assert read_file(restaurant_file)[2]["items"][0]["name"] == "Burrito"


def test_malformed_restaurant_id(restaurant_file):
    assert (
        client.patch(
            "/restaurants/invalid", json={"name": "Unknown"}, headers=auth()
        ).status_code
        == 422
    )


def test_add_item_unknown_restaurant(restaurant_file):
    assert (
        client.post(
            f"/restaurants/{UNKNOWN_ID}/items",
            json={"name": "Burrito", "price": 12},
            headers=auth(),
        ).status_code
        == 404
    )


def test_update_restaurant(restaurant_file):
    response = client.patch(
        f"/restaurants/{GOLDEN_ISLAND_ID}",
        json={"name": "New Name", "cuisine": "Japanese"},
        headers=auth(),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"
    assert response.json()["cuisine"] == "Japanese"

    data = read_file(restaurant_file)[0]
    assert data["name"] == "New Name"
    assert data["cuisine"] == "Japanese"


def test_update_restaurant_name_only(restaurant_file):
    response = client.patch(
        f"/restaurants/{GOLDEN_ISLAND_ID}",
        json={"name": "New Name"},
        headers=auth(),
    )
    assert response.status_code == 200

    data = read_file(restaurant_file)[0]
    assert data["name"] == "New Name"
    assert data["cuisine"] == "Chinese"


def test_update_restaurant_cuisine_only(restaurant_file):
    response = client.patch(
        f"/restaurants/{GOLDEN_ISLAND_ID}",
        json={"cuisine": "Japanese"},
        headers=auth(),
    )
    assert response.status_code == 200

    data = read_file(restaurant_file)[0]
    assert data["name"] == "Golden Island"
    assert data["cuisine"] == "Japanese"


def test_update_unknown_restaurant(restaurant_file):
    assert (
        client.patch(
            f"/restaurants/{UNKNOWN_ID}", json={"name": "Unknown"}, headers=auth()
        ).status_code
        == 404
    )


def test_update_item(restaurant_file):
    response = client.patch(
        f"/restaurants/{GOLDEN_ISLAND_ID}/items/Can Pop",
        json={"name": "Soda", "price": 3},
        headers=auth(),
    )
    assert response.status_code == 200
    assert read_file(restaurant_file)[0]["items"][0]["name"] == "Soda"


@pytest.mark.parametrize(
    "restaurant_id,item,status",
    [(GOLDEN_ISLAND_ID, "Donut", 404), (UNKNOWN_ID, "Can Pop", 404)],
)
def test_update_item_unknown(restaurant_file, restaurant_id, item, status):
    response = client.patch(
        f"/restaurants/{restaurant_id}/items/{item}", json={"price": 3}, headers=auth()
    )
    assert response.status_code == status


def test_invalid_price(restaurant_file):
    assert (
        client.patch(
            f"/restaurants/{GOLDEN_ISLAND_ID}/items/Can Pop",
            json={"price": -1},
            headers=auth(),
        ).status_code
        == 422
    )


def test_wrong_methods(restaurant_file):
    assert client.put("/restaurants").status_code == 405
    assert client.delete("/restaurants").status_code == 405


def test_missing_file(restaurant_file):
    restaurant_file.unlink()
    response = TestClient(app, raise_server_exceptions=False).get("/restaurants")
    assert response.status_code == 500


def test_corrupt_file(restaurant_file):
    restaurant_file.write_text("{invalid json")
    with pytest.raises(json.JSONDecodeError):
        repo.get_restaurants()


# Repository tests


def test_get_restaurants(restaurant_file):
    assert len(repo.get_restaurants()) == 3
    assert (
        repo.get_restaurant_by_id(BAMBOO_CHOPSTICKS_ID)["name"] == "Bamboo Chopsticks"
    )
    assert repo.get_restaurant_by_id(UNKNOWN_ID) is None


def test_create_restaurant_repository(restaurant_file):
    created = repo.create_restaurant({"name": "Tossings", "cuisine": "Italian"})
    assert str(UUID(created["id"])) == created["id"]
    assert read_file(restaurant_file)[-1]["name"] == "Tossings"


def test_update_restaurant_repository(restaurant_file):
    updated = repo.update_restaurant(
        GOLDEN_ISLAND_ID, name="New Name", cuisine="Japanese"
    )

    assert updated["name"] == "New Name"
    assert updated["cuisine"] == "Japanese"

    data = read_file(restaurant_file)[0]
    assert data["name"] == "New Name"
    assert data["cuisine"] == "Japanese"


def test_update_unknown_restaurant_repository(restaurant_file):
    assert repo.update_restaurant(UNKNOWN_ID, name="Unknown") is None


def test_delete_restaurant_repository(restaurant_file):
    assert repo.delete_restaurant(BAMBOO_CHOPSTICKS_ID) is True
    assert len(repo.get_restaurants()) == 2
    assert repo.delete_restaurant(UNKNOWN_ID) is False


def test_add_item_repository(restaurant_file):
    repo.add_restaurant_items(CHIPOTLE_ID, {"name": "Burrito", "price": 12})
    assert read_file(restaurant_file)[2]["items"][0]["name"] == "Burrito"
    assert repo.add_restaurant_items(UNKNOWN_ID, {"name": "X", "price": 1}) is None


def test_update_item_repository(restaurant_file):
    repo.update_restaurant_item(
        GOLDEN_ISLAND_ID, "Can Pop", new_name="Soda", price=3, available=False
    )
    item = read_file(restaurant_file)[0]["items"][0]
    assert item["name"] == "Soda"
    assert item["available"] is False
    assert repo.update_restaurant_item(GOLDEN_ISLAND_ID, "Donut", price=1) is None


def test_delete_item_repository(restaurant_file):
    repo.delete_restaurant_item(GOLDEN_ISLAND_ID, "Can Pop")
    assert read_file(restaurant_file)[0]["items"] == []


# Service tests


def test_get_restaurants_service(restaurant_file):
    assert len(service.get_restaurants()) == 3
    assert (
        service.get_restaurant_by_id(BAMBOO_CHOPSTICKS_ID)["name"]
        == "Bamboo Chopsticks"
    )
    assert (
        service.get_restaurant_by_name("Bamboo Chopsticks")["cuisine"] == "Vietnamese"
    )


def test_create_restaurant_service(restaurant_file):
    restaurant = RestaurantCreate(name="Tossings", cuisine="Italian")
    created = service.create_restaurant(restaurant)
    assert str(UUID(created["id"])) == created["id"]


def test_update_restaurant_service(restaurant_file):
    updated = service.update_restaurant(
        GOLDEN_ISLAND_ID, name="New Name", cuisine="Japanese"
    )

    assert updated["name"] == "New Name"
    assert updated["cuisine"] == "Japanese"

    saved = service.get_restaurant_by_id(GOLDEN_ISLAND_ID)
    assert saved["name"] == "New Name"
    assert saved["cuisine"] == "Japanese"


def test_update_unknown_restaurant_service(restaurant_file):
    with pytest.raises(Exception):
        service.update_restaurant(UNKNOWN_ID, name="Unknown")


def test_delete_restaurant_service(restaurant_file):
    assert service.delete_restaurant(BAMBOO_CHOPSTICKS_ID) is True

    with pytest.raises(NotFoundError):
        service.delete_restaurant(UNKNOWN_ID)


def test_add_item_service(restaurant_file):
    item = RestaurantItem(name="Burrito", price=12)
    service.add_restaurant_items(CHIPOTLE_ID, item)
    assert read_file(restaurant_file)[2]["items"][0]["name"] == "Burrito"
    with pytest.raises(NotFoundError):
        service.add_restaurant_items(UNKNOWN_ID, item)


def test_update_item_service(restaurant_file):
    service.update_restaurant_item(
        GOLDEN_ISLAND_ID, "Can Pop", new_name="Soda", price=3, available=False
    )
    item = read_file(restaurant_file)[0]["items"][0]
    assert item["name"] == "Soda"
    assert item["available"] is False
    with pytest.raises(NotFoundError):
        service.update_restaurant_item(GOLDEN_ISLAND_ID, "Donut", price=1)


def test_delete_item_service(restaurant_file):
    service.delete_restaurant_item(GOLDEN_ISLAND_ID, "Can Pop")
    assert read_file(restaurant_file)[0]["items"] == []


@pytest.mark.parametrize("name", ["Can Pop", "can pop", "  CAN POP  "])
def test_add_duplicate_item_rejected(restaurant_file, name):
    response = client.post(
        f"/restaurants/{GOLDEN_ISLAND_ID}/items",
        json={"name": name, "price": 3},
        headers=auth(),
    )
    assert response.status_code == 409
    # menu is unchanged
    assert read_file(restaurant_file)[0]["items"] == [
        {"name": "Can Pop", "price": 2.25, "available": True}
    ]


  # Delete endpoints
def test_delete_item(restaurant_file):
    response = client.delete(
        f"/restaurants/{GOLDEN_ISLAND_ID}/items/Can Pop", headers=auth()
    )
    assert response.status_code == 204
    assert read_file(restaurant_file)[0]["items"] == []


def test_delete_restaurant(restaurant_file):
    response = client.delete(f"/restaurants/{CHIPOTLE_ID}", headers=auth())
    assert response.status_code == 204
    ids = [r["id"] for r in read_file(restaurant_file)]
    assert str(CHIPOTLE_ID) not in ids
    assert len(ids) == 2


@pytest.mark.parametrize(
    "path",
    [f"/restaurants/{GOLDEN_ISLAND_ID}/items/Can Pop", f"/restaurants/{GOLDEN_ISLAND_ID}"],
)
def test_delete_requires_owner(restaurant_file, path):
    before = read_file(restaurant_file)
    customer_repository.create_customer(
        "Other Owner", "other@gmail.com", "hash2", "1 Main St", role="restaurant"
    )
    other = {"Authorization": "Bearer " + create_access_token(2)}

    assert client.delete(path, headers=other).status_code == 403
    assert client.delete(path).status_code == 401
    assert read_file(restaurant_file) == before
