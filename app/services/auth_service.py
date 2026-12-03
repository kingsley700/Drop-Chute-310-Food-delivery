
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.exceptions import AuthenticationError, NotFoundError
from app.repositories import customer_repository
from app.schemas.customerschema import Customer
from app.security import verify_password
from app.tokens import create_access_token, decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def authenticate_customer(email: str, password: str) -> Customer:
    customer = customer_repository.get_customer_by_email(email)

    if customer is None or not verify_password(
        password, customer.hashed_password
    ):
        raise AuthenticationError("Invalid email or password")

    if not customer.is_active:
        raise AuthenticationError("Inactive customer")

    return customer


def login_customer(email: str, password: str) -> str:
    customer = authenticate_customer(email, password)
    return create_access_token(customer.id)


def get_current_customer(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> Customer:
    try:
        customer_id = decode_token(token)
    except AuthenticationError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    customer = customer_repository.get_customer_by_id(customer_id)

    if customer is None or not customer.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return customer


CurrentCustomer = Annotated[Customer, Depends(get_current_customer)]


def get_customer_account(
    customer_id: int,
    current_customer: CurrentCustomer,
) -> Customer:
    if current_customer.id != customer_id:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this account",
        )

    return current_customer


CustomerAccount = Annotated[Customer, Depends(get_customer_account)]


def require_roles(*roles: str):
    def check_role(
        current_customer: CurrentCustomer,
    ) -> Customer:
        if current_customer.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )

        return current_customer

    return check_role
