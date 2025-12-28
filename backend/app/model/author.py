from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import ConfigDict
from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel
from .link import PaperAuthorLink

class AuthorBase(SQLModel):
    name: str = Field(index=True)
    affiliation: Optional[str] = None

class Author(AuthorBase, BaseDataModel, table=True):
    __tablename__ = "authors"
    
    papers: List["Paper"] = Relationship(back_populates="authors_list", link_model=PaperAuthorLink)

class AuthorPublic(AuthorBase):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    updated_at: datetime

class AuthorsPublic(SQLModel):
    data: List[AuthorPublic]
    count: int
