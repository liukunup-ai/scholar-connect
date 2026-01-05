import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from .author import AuthorPublic
from .base import BaseDataModel, DateTime
from .category import CategoryPublic
from .link import PaperAuthorLink, PaperCategoryLink

if TYPE_CHECKING:
    from .author import Author
    from .category import Category
    from .collection import PaperCollection


class PaperBase(SQLModel):
    arxiv_id: str = Field(max_length=255, nullable=False, unique=True, index=True)
    title: str | None = None
    title_zh_cn: str | None = None
    summary: str | None = None
    summary_zh_cn: str | None = None
    html_url: str | None = None
    pdf_url: str | None = None
    doi_url: str | None = None
    published: datetime | None = None
    updated: datetime | None = None
    primary_category: str | None = None
    journal_ref: str | None = None
    comment: str | None = None


class Paper(PaperBase, BaseDataModel, table=True):
    __tablename__ = "papers"

    authors: list["Author"] = Relationship(
        back_populates="papers", link_model=PaperAuthorLink
    )
    categories: list["Category"] = Relationship(
        back_populates="papers", link_model=PaperCategoryLink
    )
    collections: list["PaperCollection"] = Relationship(
        back_populates="paper", cascade_delete=True
    )


class PaperPublic(SQLModel):
    id: uuid.UUID
    arxiv_id: str
    title: str | None = None
    title_zh_cn: str | None = None
    summary: str | None = None
    summary_zh_cn: str | None = None
    html_url: str | None = None
    pdf_url: str | None = None
    doi_url: str | None = None
    published: DateTime | None = None
    updated: DateTime | None = None
    primary_category: str | None = None
    journal_ref: str | None = None
    comment: str | None = None
    authors: list[AuthorPublic] = []
    categories: list[CategoryPublic] = []
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class PapersPublic(SQLModel):
    papers: list[PaperPublic]
    count: int
