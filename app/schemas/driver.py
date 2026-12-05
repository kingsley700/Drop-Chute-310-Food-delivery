from pydantic import BaseModel


# Driver response. A driver is an account with the delivery role
class DriverResponse(BaseModel):
    id: int
    name: str


# Assign driver request, driver_id is the driver's account id
class AssignDriverRequest(BaseModel):
    driver_id: int
