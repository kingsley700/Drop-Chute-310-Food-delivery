from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.exceptions import AuthenticationError
from app.schemas.auth_schema import TokenResponse
from app.schemas.customerschema import Customer
from app.services.auth_service import get_current_customer, login_customer

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Sign in and obtain access token",
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
):
    try:
        token = login_customer(form.username, form.password)
    except AuthenticationError:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
    )


@router.get("/me")
def get_logged_in_user(customer: Customer = Depends(get_current_customer)):
    return {
        "id": customer.id,
        "email": customer.email,
        "role": customer.role
    }