from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import ConfigDict
from sqlmodel import Field, SQLModel, Column, JSON, Relationship

from .base import BaseDataModel
from .link import PaperAuthorLink
from .author import AuthorPublic

class PaperBase(SQLModel):
    arxiv_id: str = Field(unique=True, index=True)
    title: str
    summary: str
    published: datetime
    updated: datetime
    authors: List[dict] = Field(default=[], sa_column=Column(JSON))
    pdf_url: Optional[str] = None
    html_url: str
    categories: List[str] = Field(default=[], sa_column=Column(JSON))
    primary_category: Optional[str] = None
    comment: Optional[str] = None
    journal_ref: Optional[str] = None
    doi: Optional[str] = None

class Paper(PaperBase, BaseDataModel, table=True):
    __tablename__ = "papers"
    authors_list: List["Author"] = Relationship(back_populates="papers", link_model=PaperAuthorLink)

class PaperPublic(PaperBase):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    updated_at: datetime
    authors_list: List[AuthorPublic] = []

class PapersPublic(SQLModel):
    data: List[PaperPublic]
    count: int
