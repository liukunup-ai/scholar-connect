import uuid
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime
from .link import PaperCategoryLink

if TYPE_CHECKING:
    from .paper import Paper


class CategoryBase(SQLModel):
    code: str = Field(max_length=255, nullable=False, unique=True, index=True)
    name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1024)
    # AI Translated Fields
    name_translated: str | None = Field(default=None, max_length=255)
    description_translated: str | None = Field(default=None, max_length=1024)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CategoryBase):
    code: str | None = None


class Category(CategoryBase, BaseDataModel, table=True):
    __tablename__ = "categories"

    papers: list["Paper"] = Relationship(
        back_populates="categories", link_model=PaperCategoryLink
    )


class CategoryPublic(SQLModel):
    id: uuid.UUID
    code: str
    name: str | None = None
    name_translated: str | None = None
    description: str | None = None
    description_translated: str | None = None
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class CategoriesPublic(SQLModel):
    categories: list[CategoryPublic]
    count: int
