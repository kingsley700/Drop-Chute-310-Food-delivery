from pydantic import BaseModel, Field


# Driver model, phone number is a string so leading zeros + and dashes are kept
class Driver(BaseModel):
    id: int
    name: str = Field(min_length=1)
    phone_number: str = Field(min_length=1)


# Driver response
class DriverResponse(BaseModel):
    id: int
    name: str
    phone_number: str


# Assign driver request
class AssignDriverRequest(BaseModel):
    driver_id: int
