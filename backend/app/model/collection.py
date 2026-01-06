import uuid
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime

if TYPE_CHECKING:
    from .paper import Paper
    from .user import User


class CollectionTagBase(SQLModel):
    name: str = Field(max_length=255, nullable=False)
    parent_id: uuid.UUID | None = Field(default=None, foreign_key="collection_tags.id")
    color: str | None = Field(default=None, max_length=7)
    description: str | None = None


class CollectionTag(CollectionTagBase, BaseDataModel, table=True):
    __tablename__ = "collection_tags"

    owner_id: uuid.UUID = Field(foreign_key="users.id")
    owner: "User" = Relationship(back_populates="collection_tags")

    parent: Optional["CollectionTag"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "CollectionTag.id"},
    )
    children: list["CollectionTag"] = Relationship(back_populates="parent")

    paper_collections: list["PaperCollection"] = Relationship(
        back_populates="tag", cascade_delete=True
    )


class CollectionTagPublic(SQLModel):
    id: uuid.UUID
    name: str
    parent_id: uuid.UUID | None = None
    color: str | None = None
    description: str | None = None
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class CollectionTagCreate(SQLModel):
    name: str = Field(max_length=255)
    parent_id: uuid.UUID | None = None
    color: str | None = Field(default=None, max_length=7)
    description: str | None = None


class CollectionTagUpdate(SQLModel):
    name: str | None = Field(default=None, max_length=255)
    parent_id: uuid.UUID | None = None
    color: str | None = Field(default=None, max_length=7)
    description: str | None = None


class CollectionTagsPublic(SQLModel):
    tags: list[CollectionTagPublic]
    count: int


class PaperCollectionBase(SQLModel):
    note: str | None = None


class PaperCollection(PaperCollectionBase, BaseDataModel, table=True):
    __tablename__ = "paper_collections"

    paper_id: uuid.UUID = Field(foreign_key="papers.id")
    paper: "Paper" = Relationship(back_populates="collections")

    tag_id: uuid.UUID = Field(foreign_key="collection_tags.id")
    tag: CollectionTag = Relationship(back_populates="paper_collections")

    owner_id: uuid.UUID = Field(foreign_key="users.id")
    owner: "User" = Relationship(back_populates="paper_collections")


class PaperCollectionPublic(SQLModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    tag_id: uuid.UUID
    note: str | None = None
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class PaperCollectionCreate(SQLModel):
    paper_id: uuid.UUID
    tag_id: uuid.UUID
    note: str | None = None


class PaperCollectionUpdate(SQLModel):
    tag_id: uuid.UUID | None = None
    note: str | None = None


class PaperCollectionsPublic(SQLModel):
    collections: list[PaperCollectionPublic]
    count: int
