import uuid
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseAuthorModel, BaseDataModel, DateTime
from .link import PaperAuthorLink

if TYPE_CHECKING:
    from .paper import Paper


class AuthorBase(BaseAuthorModel):
    name: str = Field(max_length=255, nullable=False, unique=True, index=True)
    affiliation: str | None = None  # 与 organization 重复


class AuthorCreate(AuthorBase):
    pass


class AuthorUpdate(AuthorBase):
    name: str | None = None


class Author(AuthorBase, BaseDataModel, table=True):
    __tablename__ = "authors"

    papers: list["Paper"] = Relationship(
        back_populates="authors", link_model=PaperAuthorLink
    )


class AuthorPublic(BaseAuthorModel):
    id: uuid.UUID
    name: str
    affiliation: str | None = None
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class AuthorsPublic(SQLModel):
    authors: list[AuthorPublic]
    count: int
