from fastapi import APIRouter, Depends, HTTPException, Response

from app.exceptions import ConflictError
from app.services.auth_service import get_current_customer, require_roles
from app.schemas.customerschema import (
    Customer,
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
)
from app.services import customer_services

router = APIRouter(prefix="/customers", tags=["customer"])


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
    },
)
def get_my_customer(customer: Customer = Depends(get_current_customer)):
    """Returns the signed-in customer's own account details."""
    return customer_services.get_customer(customer.id)


@router.patch(
    "/me",
    response_model=CustomerResponse,
    summary="Update my delivery address",
    responses={
        200: {"description": "The updated account details."},
        401: {"description": "Not signed in, or the sign-in has expired."},
        404: {"description": "The account does not exist."},
        422: {"description": "The delivery address is blank or too long."},
    },
)
def update_my_customer(
    data: CustomerUpdate,
    customer: Customer = Depends(get_current_customer),
):
    """Changes the signed-in customer's delivery address."""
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
        404: {"description": "The account does not exist."},
    },
)
def deactivate_my_customer(
    customer: Customer = Depends(get_current_customer)
):
    """Deactivates the signed-in customer's own account. The account is kept, not deleted."""
    customer_services.deactivate_customer(customer.id)
    return Response(status_code=204)


# Admin endpoints

@router.get(
    "/admin/{customer_id}",
    response_model=CustomerResponse,
    summary="Get customer by ID",
    responses={
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Admin role required"},
        404: {"description": "The account does not exist."},
    },
)
def admin_get_customer(
    customer_id: int,
    admin: Customer = Depends(require_roles("admin"))
):
    """Returns a customer's account details. Admin access is required."""
    return customer_services.get_customer(customer_id)


@router.get(
    "/admin",
    response_model=list[CustomerResponse],
    summary="List customers",
    responses={
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Admin role required"},
    },
)
def admin_get_customers(
    admin: Customer = Depends(require_roles("admin"))
):
    """Returns all customer accounts. Admin access is required."""
    return customer_services.get_all_customers()


@router.patch(
    "/admin/{customer_id}",
    response_model=CustomerResponse,
    summary="Update customer account",
    responses={
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Admin role required"},
        404: {"description": "The account does not exist."},
        422: {"description": "The delivery address is blank or too long."},
    },
)
def admin_update_customer(
    customer_id: int,
    data: CustomerUpdate,
    admin: Customer = Depends(require_roles("admin"))
):
    """Updates a customer's account. Admin access is required."""
    return customer_services.update_customer(customer_id, data)


@router.post(
    "/admin/{customer_id}/deactivate",
    status_code=204,
    summary="Deactivate customer account",
    responses={
        204: {"description": "Account deactivated. The account and its history are kept."},
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Admin role required"},
        404: {"description": "The account does not exist."},
    },
)
def admin_deactivate_customer(
    customer_id: int,
    admin: Customer = Depends(require_roles("admin"))
):
    """Deactivates a customer account. Admin access is required."""
    customer_services.deactivate_customer(customer_id)
    return Response(status_code=204)


@router.post(
    "/admin/restaurant-users",
    response_model=CustomerResponse,
    status_code=201,
    summary="Create restaurant account",
    responses={
        201: {"description": "Restaurant account created. The password is never returned."},
        401: {"description": "Not signed in, or the sign-in has expired."},
        403: {"description": "Admin role required"},
        409: {"description": "A customer with this email already exists."},
        422: {"description": "Missing or invalid input."},
    },
)
def admin_create_restaurant_user(
    data: CustomerCreate,
    admin: Customer = Depends(require_roles("admin"))
):
    """Creates a restaurant account. The role is assigned by the server."""
    try:
        return customer_services.register_customer(data, role="restaurant")
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error))