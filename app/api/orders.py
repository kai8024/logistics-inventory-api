from fastapi import APIRouter, Depends, status

from app.api.dependencies import CurrentUser, DatabaseSession, Pagination, ResourceId, require_staff
from app.models import ShippingOrder
from app.schemas.order import OrderCreate, OrderRead, OrderStatusUpdate
from app.schemas.pagination import Page
from app.services import orders

router = APIRouter(prefix="/orders", tags=["Órdenes de envío"])


@router.get("", response_model=Page[OrderRead])
def list_orders(session: DatabaseSession, user: CurrentUser, params: Pagination) -> Page[OrderRead]:
    return orders.list_orders(session, user, params)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: ResourceId, session: DatabaseSession, user: CurrentUser) -> ShippingOrder:
    return orders.get_order(session, user, order_id)


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate, session: DatabaseSession, user: CurrentUser) -> ShippingOrder:
    return orders.create_order(session, user, data)


@router.patch("/{order_id}/status", response_model=OrderRead, dependencies=[Depends(require_staff)])
def update_status(order_id: ResourceId, data: OrderStatusUpdate, session: DatabaseSession) -> ShippingOrder:
    return orders.update_status(session, order_id, data.status)
