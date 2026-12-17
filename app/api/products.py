from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import (
    DatabaseSession,
    SearchPagination,
    ResourceId,
    get_current_user,
    require_admin,
    require_staff,
)
from app.models import Product
from app.schemas.pagination import Page
from app.schemas.product import ProductCreate, ProductFields, ProductRead, StockAdjustment
from app.services import products

router = APIRouter(prefix="/products", tags=["Inventario"])


@router.get("", response_model=Page[ProductRead], dependencies=[Depends(get_current_user)])
def list_products(session: DatabaseSession, params: SearchPagination) -> Page[ProductRead]:
    return products.list_products(session, params)


@router.get("/{product_id}", response_model=ProductRead, dependencies=[Depends(get_current_user)])
def get_product(product_id: ResourceId, session: DatabaseSession) -> Product:
    return products.get_product(session, product_id)


@router.post(
    "", response_model=ProductRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_staff)]
)
def create_product(data: ProductCreate, session: DatabaseSession) -> Product:
    return products.create_product(session, data)


@router.put("/{product_id}", response_model=ProductRead, dependencies=[Depends(require_staff)])
def replace_product(product_id: ResourceId, data: ProductFields, session: DatabaseSession) -> Product:
    return products.replace_product(session, product_id, data)


@router.patch("/{product_id}/stock", response_model=ProductRead, dependencies=[Depends(require_staff)])
def adjust_stock(product_id: ResourceId, data: StockAdjustment, session: DatabaseSession) -> Product:
    return products.adjust_stock(session, product_id, data.delta)


@router.delete(
    "/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)]
)
def delete_product(product_id: ResourceId, session: DatabaseSession) -> Response:
    products.delete_product(session, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
