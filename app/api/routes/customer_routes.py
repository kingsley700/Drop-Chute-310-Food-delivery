from fastapi import APIRouter, Depends, HTTPException, Response

from app.exceptions import ConflictError
from app.services.auth_service import require_roles
from app.schemas.customerschema import (
    Customer,
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
)
from app.services import customer_services, delivery_service

router = APIRouter(prefix="/customers", tags=["customer"])

# customers and drivers manage their own account here
ACCOUNT_ROLES = ("customer", "delivery")


@router.post(
    "",
    response_model=CustomerResponse,
    status_code=201,
    summary="Register a new customer",
    responses={
        201: {"description": "Customer registered. The password is never returned."},
        409: {"description": "A customer with this email already exists."},
        422: {
            "description": "Missing or invalid input (name, email, password or delivery address)."
        },
    },
)
def register_customer(data: CustomerCreate):
    """Creates a customer account from the registration request"""
    try:
        return customer_services.register_customer(data)
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get(
    "/me",
    response_model=CustomerResponse,
    summary="View my account",
    responses={
        200: {"description": "The customer's account details. No password or hash."},
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Customer or delivery role required."},
    },
)
def get_my_customer(
    customer: Customer = Depends(require_roles(*ACCOUNT_ROLES))
):
    """Returns the signed-in account's own details."""
    return customer_services.get_customer(customer.id)


@router.patch(
    "/me",
    response_model=CustomerResponse,
    summary="Update my delivery address",
    responses={
        200: {"description": "The updated account details."},
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Customer or delivery role required."},
        404: {"description": "The account does not exist."},
        422: {"description": "The delivery address is blank or too long."},
    },
)
def update_my_customer(
    data: CustomerUpdate,
    customer: Customer = Depends(require_roles(*ACCOUNT_ROLES)),
):
    """Changes the signed-in account's delivery address."""
    return customer_services.update_customer(customer.id, data)


@router.post(
    "/me/deactivate",
    status_code=204,
    summary="Deactivate my account",
    responses={
        204: {
            "description": "Account deactivated. The account and its history are kept."
        },
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Customer or delivery role required."},
        404: {"description": "The account does not exist."},
        409: {"description": "A driver cannot deactivate while on an unfinished delivery."},
    },
)
def deactivate_my_customer(
    customer: Customer = Depends(require_roles(*ACCOUNT_ROLES))
):
    """Deactivates the signed-in account. The account is kept, not deleted."""
    if customer.role == "delivery" and delivery_service.get_driver_active_delivery(customer.id):
        raise ConflictError("Finish your current delivery before deactivating your account")
    customer_services.deactivate_customer(customer.id)
    return Response(status_code=204)
