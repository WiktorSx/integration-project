from pydantic import BaseModel
from typing import Optional

class AssetCreate(BaseModel):
    symbol: str
    amount: float

class AssetResponse(BaseModel):
    id: int
    symbol: str
    amount: float
    current_value_usd: Optional[float] = None

    class Config:
        from_attributes = True