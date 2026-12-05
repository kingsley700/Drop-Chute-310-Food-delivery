from pydantic import BaseModel


# A driver is an active account with the delivery role. id is the account id
class Driver(BaseModel):
    id: int
    name: str


# Driver response
class DriverResponse(BaseModel):
    id: int
    name: str


# Assign driver request
class AssignDriverRequest(BaseModel):
    driver_id: int
