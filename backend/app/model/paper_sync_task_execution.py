import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime
from .paper_sync_task import PaperSyncTaskStatus

if TYPE_CHECKING:
    from .paper_sync_task import PaperSyncTask


class PaperSyncTaskExecutionBase(SQLModel):
    paper_sync_task_id: uuid.UUID = Field(foreign_key="paper_sync_tasks.id")
    task_name: str | None = Field(default=None, max_length=255)
    celery_task_id: str = Field(max_length=255, nullable=False, unique=True, index=True)
    celery_task_args: str | None = Field(default=None, sa_column=Column(Text))
    celery_task_kwargs: str | None = Field(default=None, sa_column=Column(Text))
    status: str = Field(max_length=20, default=PaperSyncTaskStatus.PENDING)
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    result: str | None = Field(default=None, sa_column=Column(Text))
    traceback: str | None = Field(default=None, sa_column=Column(Text))
    worker: str | None = Field(default=None, max_length=255)
    runtime: float | None = Field(default=None)

    current_begin: datetime | None = Field(default=None)
    current_end: datetime | None = Field(default=None)
    current_page: int | None = Field(default=None)
    total_pages: int | None = Field(default=None)
    total_records: int | None = Field(default=None)


class PaperSyncTaskExecution(PaperSyncTaskExecutionBase, BaseDataModel, table=True):
    __tablename__ = "paper_sync_task_executions"

    paper_sync_task: "PaperSyncTask" = Relationship(back_populates="executions")


class PaperSyncTaskExecutionPublic(PaperSyncTaskExecutionBase):
    id: uuid.UUID
    created_at: DateTime
    updated_at: DateTime


class PaperSyncTaskExecutionsPublic(SQLModel):
    data: list[PaperSyncTaskExecutionPublic]
    count: int
