from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=3)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    delivery_address: str = Field(..., min_length=1, max_length=200)
    role: Literal["customer", "restaurant", "delivery"] = "customer"
    @field_validator("name", "delivery_address")
    @classmethod
    def reject_whitespace_only(cls, value):
        if not value.strip():
            raise ValueError("Field cannot be empty.")
        return value


class CustomerUpdate(BaseModel):
    """Request body for updating a customer."""
    name: str | None = None
    delivery_address: str | None = None


class Customer(BaseModel):
    """The customer as stored. Never returned to clients directly."""
    id: int
    name: str
    email: EmailStr
    hashed_password: str
    delivery_address: str
    is_active: bool = True
    role: str = "customer"


class CustomerResponse(BaseModel):
    """What the API returns. No password and no hash."""
    id: int
    name: str
    email: EmailStr
    delivery_address: str