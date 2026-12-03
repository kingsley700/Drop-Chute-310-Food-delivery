import pytest
from fastapi.testclient import TestClient
from app.api.routes import customer_routes, auth_routes

from app.main import app
from app.repositories import customer_repository
from app.security import hash_password
from app.tokens import decode_token

client = TestClient(app)
app.include_router(auth_routes.router)

@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    path = tmp_path / "customers.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(customer_repository, "filep", str(path))
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256"
    )
    customer_repository.create_customer(
        name="Sam Graham",
        email="sam@gmail.com",
        hashed_password=hash_password("SuperSecret1"),
        delivery_address="755 Academy Way",
    )


def test_login_success_returns_token():
    response = client.post(
        "/auth/token", data={"username": "sam@gmail.com", "password": "SuperSecret1"}
    )

    assert response.status_code == 200
    assert decode_token(response.json()["access_token"]) == 1


def test_login_wrong_password_returns_401():
    response = client.post(
        "/auth/token", data={"username": "sam@gmail.com", "password": "WrongPassword"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}


def test_login_unknown_email_returns_same_401():
    response = client.post(
        "/auth/token", data={"username": "nobody@gmail.com", "password": "SuperSecret1"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}


def test_login_deactivated_customer_with_correct_credentials_returns_401():
    records = customer_repository._read_data()
    records[0]["is_active"] = False
    customer_repository._write_data(records)

    response = client.post(
        "/auth/token", data={"username": "sam@gmail.com", "password": "SuperSecret1"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}
