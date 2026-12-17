from sqlalchemy import Select, select, update
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import OrderStatus, Role, ShippingOrder, User
from app.schemas.order import OrderCreate, OrderPageParams, OrderRead
from app.schemas.pagination import Page
from app.services.pagination import paginate
from app.services.products import change_stock

ALLOWED_ORIGINS = {
    OrderStatus.PENDING: (OrderStatus.PENDING,),
    OrderStatus.IN_TRANSIT: (OrderStatus.PENDING, OrderStatus.IN_TRANSIT),
    OrderStatus.DELIVERED: (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED),
}


def visible_orders(user: User) -> Select[tuple[ShippingOrder]]:
    query = select(ShippingOrder)
    if user.role == Role.CLIENT:
        query = query.where(ShippingOrder.user_id == user.id)
    return query


def list_orders(session: Session, user: User, params: OrderPageParams) -> Page[OrderRead]:
    query = visible_orders(user).order_by(ShippingOrder.id)
    if params.status is not None:
        query = query.where(ShippingOrder.status == params.status)
    return paginate(session, query, params, OrderRead)


def get_order(session: Session, user: User, order_id: int) -> ShippingOrder:
    order = session.scalar(visible_orders(user).where(ShippingOrder.id == order_id))
    if order is None:
        raise NotFoundError("order_not_found", "Orden no encontrada")
    return order


def create_order(session: Session, user: User, data: OrderCreate) -> ShippingOrder:
    change_stock(session, data.product_id, -data.quantity)
    order = ShippingOrder(user_id=user.id, **data.model_dump())
    session.add(order)
    session.commit()
    return order


def update_status(session: Session, order_id: int, status: OrderStatus) -> ShippingOrder:
    order = session.scalar(
        update(ShippingOrder)
        .where(ShippingOrder.id == order_id, ShippingOrder.status.in_(ALLOWED_ORIGINS[status]))
        .values(status=status)
        .returning(ShippingOrder)
        .execution_options(populate_existing=True)
    )
    if order is None:
        if session.get(ShippingOrder, order_id) is None:
            raise NotFoundError("order_not_found", "Orden no encontrada")
        raise ConflictError("invalid_order_transition", "La transición de estado no es válida")
    session.commit()
    return order
