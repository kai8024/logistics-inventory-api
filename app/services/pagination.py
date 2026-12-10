from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.schemas.pagination import Page, PageParams

Item = TypeVar("Item", bound=BaseModel)


def paginate(
    session: Session, query: Select, params: PageParams, item_schema: type[Item]
) -> Page[Item]:
    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    offset = (params.page - 1) * params.page_size
    rows = session.scalars(query.offset(offset).limit(params.page_size))
    return Page(
        items=[item_schema.model_validate(row) for row in rows],
        page=params.page,
        page_size=params.page_size,
        total=total,
    )
