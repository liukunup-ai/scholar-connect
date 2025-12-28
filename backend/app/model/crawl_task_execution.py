import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel
from .crawl_task import CrawlTaskStatus

if TYPE_CHECKING:
    from .crawl_task import CrawlTask


class CrawlTaskExecutionBase(SQLModel):
    crawl_task_id: uuid.UUID = Field(foreign_key="crawl_tasks.id")
    task_name: str | None = Field(default=None, max_length=255)
    celery_task_id: str = Field(max_length=255, nullable=False, unique=True, index=True)
    celery_task_args: str | None = Field(
        default=None, sa_column=Column(Text)
    )
    celery_task_kwargs: str | None = Field(
        default=None, sa_column=Column(Text)
    )
    status: str = Field(max_length=20, default=CrawlTaskStatus.PENDING)
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    result: str | None = Field(
        default=None, sa_column=Column(Text)
    )
    traceback: str | None = Field(default=None, sa_column=Column(Text))
    worker: str | None = Field(default=None, max_length=255)
    runtime: float | None = Field(default=None)


class CrawlTaskExecution(CrawlTaskExecutionBase, BaseDataModel, table=True):
    __tablename__ = "crawl_task_executions"
    
    crawl_task: "CrawlTask" = Relationship()

class CrawlTaskExecutionPublic(CrawlTaskExecutionBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class CrawlTaskExecutionsPublic(SQLModel):
    data: list[CrawlTaskExecutionPublic]
    count: int
