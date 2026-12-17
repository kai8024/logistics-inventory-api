from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, Field, StringConstraints

Item = TypeVar("Item")


class PageParams(BaseModel):
    page: int = Field(default=1, ge=1, le=2_147_483_647)
    page_size: int = Field(default=20, ge=1, le=100)


class SearchPageParams(PageParams):
    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""


class Page(BaseModel, Generic[Item]):
    items: list[Item]
    page: int
    page_size: int
    total: int
