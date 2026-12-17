from pydantic import BaseModel

from app.schemas.order import OrderRead


class DashboardRead(BaseModel):
    products: int
    stock: int
    low_stock: int
    orders: int
    pending: int
    in_transit: int
    delivered: int
    recent_orders: list[OrderRead]
