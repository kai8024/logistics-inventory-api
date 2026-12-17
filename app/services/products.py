from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Product, ShippingOrder
from app.schemas.pagination import Page, SearchPageParams
from app.schemas.product import MAX_STOCK, ProductCreate, ProductFields, ProductRead
from app.services.pagination import paginate


def list_products(session: Session, params: SearchPageParams) -> Page[ProductRead]:
    query = select(Product).order_by(Product.id)
    if params.search:
        query = query.where(or_(
            Product.sku.icontains(params.search, autoescape=True),
            Product.name.icontains(params.search, autoescape=True),
        ))
    return paginate(session, query, params, ProductRead)


def get_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise NotFoundError("product_not_found", "Producto no encontrado")
    return product


@contextmanager
def _save_product(session: Session, sku: str, product_id: int | None = None) -> Iterator[None]:
    try:
        yield
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        existing_id = session.scalar(select(Product.id).where(Product.sku == sku))
        if existing_id is not None and existing_id != product_id:
            raise ConflictError("duplicate_sku", "El SKU ya está registrado") from exc
        raise


def create_product(session: Session, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    with _save_product(session, product.sku):
        session.add(product)
    return product


def replace_product(session: Session, product_id: int, data: ProductFields) -> Product:
    with _save_product(session, data.sku, product_id):
        product = session.scalar(
            update(Product)
            .where(Product.id == product_id)
            .values(**data.model_dump())
            .returning(Product)
            .execution_options(populate_existing=True)
        )
        if product is None:
            raise NotFoundError("product_not_found", "Producto no encontrado")
    return product


def change_stock(session: Session, product_id: int, delta: int) -> Product:
    minimum_stock = max(0, -delta)
    maximum_stock = min(MAX_STOCK, MAX_STOCK - delta)
    product = session.scalar(
        update(Product)
        .where(Product.id == product_id, Product.stock.between(minimum_stock, maximum_stock))
        .values(stock=Product.stock + delta)
        .returning(Product)
        .execution_options(populate_existing=True)
    )
    if product is not None:
        return product

    get_product(session, product_id)
    if delta < 0:
        raise ConflictError("insufficient_stock", "Stock insuficiente para la cantidad solicitada")
    raise ConflictError("stock_limit_exceeded", "El ajuste excede el máximo de stock")


def adjust_stock(session: Session, product_id: int, delta: int) -> Product:
    product = change_stock(session, product_id, delta)
    session.commit()
    return product


def delete_product(session: Session, product_id: int) -> None:
    try:
        deleted_id = session.scalar(delete(Product).where(Product.id == product_id).returning(Product.id))
        if deleted_id is None:
            raise NotFoundError("product_not_found", "Producto no encontrado")
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        existing_order = session.scalar(
            select(ShippingOrder.id).where(ShippingOrder.product_id == product_id).limit(1)
        )
        if existing_order is not None:
            raise ConflictError("product_has_orders", "El producto está asociado a órdenes") from exc
        raise
