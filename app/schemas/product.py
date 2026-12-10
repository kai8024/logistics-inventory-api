from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

SKU = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"),
]
Stock = Annotated[int, Field(ge=0, le=2_147_483_647, strict=True)]


class ProductFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: SKU
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class ProductCreate(ProductFields):
    stock: Stock = 0


class ProductReplace(ProductFields):
    stock: Stock


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    description: str | None
    stock: int
    created_at: datetime
