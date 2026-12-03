from fastapi import APIRouter, Depends

from app.services import checkout_service
from app.services.auth_service import get_current_customer
from app.schemas.customerschema import Customer

router = APIRouter(prefix="/checkout", tags=["checkout"])


# Validate checkout
@router.post("/validate")
def validate_checkout(customer: Customer = Depends(get_current_customer)):
    cart = checkout_service.validate_checkout(customer.id)
    cart = checkout_service.validate_menu_items(cart)

    return cart