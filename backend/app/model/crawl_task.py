import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel
from .user import UserPublic

if TYPE_CHECKING:
    from .user import User

class CrawlTaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    DISABLED = "disabled"

class CrawlTaskBase(SQLModel):
    name: str = Field(max_length=255, nullable=False, index=True)
    field: str = Field(max_length=100, nullable=False) # e.g. cs.AI
    keywords: str | None = Field(default=None, max_length=512)
    time_range: str = Field(max_length=100, nullable=False) # e.g. "last_24h" or "2023-01-01,2023-01-31"
    cron_expression: str = Field(max_length=100, nullable=False)
    status: CrawlTaskStatus = Field(default=CrawlTaskStatus.PENDING)
    is_enabled: bool = Field(default=True)
    description: str | None = Field(default=None, max_length=512)

class CrawlTask(BaseDataModel, CrawlTaskBase, table=True):
    __tablename__ = "crawl_tasks"
    
    owner_id: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    owner: "User" = Relationship(back_populates="crawl_tasks")

class CrawlTaskCreate(CrawlTaskBase):
    pass

class CrawlTaskUpdate(SQLModel):
    name: str | None = None
    field: str | None = None
    keywords: str | None = None
    time_range: str | None = None
    cron_expression: str | None = None
    status: CrawlTaskStatus | None = None
    is_enabled: bool | None = None
    description: str | None = None

class CrawlTaskPublic(CrawlTaskBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

class CrawlTasksPublic(SQLModel):
    data: list[CrawlTaskPublic]
    count: int
