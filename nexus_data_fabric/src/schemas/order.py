from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

class OrderItem(BaseModel):
    item_id: str
    name: str
    quantity: int
    unit_price: float
    currency: str = "USD"

class PosOrder(BaseModel):
    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    location_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    items: List[OrderItem]
    total_amount: float
    status: str = "COMPLETED" # COMPLETED, VOIDED, PENDING

    def to_json(self):
        return self.model_dump_json()