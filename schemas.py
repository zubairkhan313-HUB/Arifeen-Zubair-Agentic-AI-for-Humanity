from pydantic import BaseModel, Field
from typing import Optional

class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=25)

class RepairCreate(BaseModel):
    customer_id: int
    device: str = Field(min_length=2, max_length=100)
    issue: str = Field(min_length=5, max_length=1000)

class InventoryCreate(BaseModel):
    name: str
    sku: str
    quantity: int = Field(ge=0)
    min_stock: int = Field(ge=0, default=2)
    unit_price: float = Field(ge=0)

class AgentRequest(BaseModel):
    complaint: str = Field(min_length=5, max_length=2000)
    customer_name: str = "Walk-in Customer"
    customer_phone: str = "Not provided"
    device: str = "Unknown device"

class ApprovalDecision(BaseModel):
    decision: str
