from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import OrderStatus, Product, ShippingOrder, User
from app.schemas.dashboard import DashboardRead
from app.schemas.order import OrderRead
from app.services.orders import visible_orders


def get_dashboard(session: Session, user: User) -> DashboardRead:
    products, stock, low_stock = session.execute(
        select(
            func.count(Product.id),
            func.coalesce(func.sum(Product.stock), 0),
            func.count(Product.id).filter(Product.stock <= 5),
        )
    ).one()
    orders = visible_orders(user).subquery()
    counts = dict(session.execute(select(orders.c.status, func.count()).group_by(orders.c.status)).all())
    recent = session.scalars(visible_orders(user).order_by(ShippingOrder.id.desc()).limit(5))
    return DashboardRead(
        products=products,
        stock=stock,
        low_stock=low_stock,
        orders=sum(counts.values()),
        pending=counts.get(OrderStatus.PENDING, 0),
        in_transit=counts.get(OrderStatus.IN_TRANSIT, 0),
        delivered=counts.get(OrderStatus.DELIVERED, 0),
        recent_orders=[OrderRead.model_validate(order) for order in recent],
    )
