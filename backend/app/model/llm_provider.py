import uuid
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime

if TYPE_CHECKING:
    from .user import User


class LLMProviderBase(SQLModel):
    name: str = Field(max_length=255, nullable=False, index=True)
    provider: str = Field(max_length=255, nullable=False)
    base_url: str | None = Field(default=None, max_length=512)
    api_key: str | None = Field(default=None, max_length=512)
    model: str | None = Field(default=None, max_length=255)
    is_active: bool = Field(default=True)
    is_default: bool = Field(default=False)


class LLMProviderCreate(LLMProviderBase):
    pass


class LLMProviderUpdate(LLMProviderBase):
    name: str | None = None
    provider: str | None = None
    is_active: bool | None = None
    is_default: bool | None = None


class LLMProvider(LLMProviderBase, BaseDataModel, table=True):
    __tablename__ = "llm_providers"

    owner_id: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    owner: Optional["User"] = Relationship(back_populates="llm_providers")


class LLMProviderPublic(SQLModel):
    id: uuid.UUID
    name: str
    provider: str
    base_url: str | None = None
    model: str | None = None
    is_active: bool
    is_default: bool
    created_at: DateTime | None = None
    updated_at: DateTime | None = None


class LLMProvidersPublic(SQLModel):
    data: list[LLMProviderPublic]
    total: int
