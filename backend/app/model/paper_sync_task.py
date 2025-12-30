import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime
from .user import UserPublic

if TYPE_CHECKING:
    from .paper_sync_task_execution import PaperSyncTaskExecution
    from .user import User


class PaperSyncTaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    DISABLED = "disabled"


class PaperSyncTaskBase(SQLModel):
    name: str = Field(max_length=255, nullable=False, index=True)
    description: str | None = Field(default=None, max_length=512)
    title: str | None = Field(default=None, max_length=512)
    author: str | None = Field(default=None, max_length=512)
    abstract: str | None = Field(default=None, max_length=512)
    comment: str | None = Field(default=None, max_length=512)
    journal_reference: str | None = Field(default=None, max_length=512)
    subject_category: str | None = Field(default=None, max_length=512)
    report_number: str | None = Field(default=None, max_length=512)
    all: str | None = Field(default=None, max_length=512)
    id_list: str | None = Field(default=None, max_length=512)
    start: int = Field(default=0)
    max_results: int = Field(default=200)
    sort_by: str = Field(default="submittedDate", nullable=True)
    sort_order: str = Field(default="descending", nullable=True)
    begin_date: datetime | None = Field(default=None)
    end_date: datetime | None = Field(default=None)
    crontab: str = Field(max_length=255, nullable=False)
    status: PaperSyncTaskStatus = Field(default=PaperSyncTaskStatus.PENDING)
    is_enabled: bool = Field(default=True)


class PaperSyncTaskCreate(PaperSyncTaskBase):
    pass


class PaperSyncTaskUpdate(PaperSyncTaskBase):
    name: str | None = None
    crontab: str | None = None


class PaperSyncTask(PaperSyncTaskBase, BaseDataModel, table=True):
    __tablename__ = "paper_sync_tasks"

    owner_id: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    owner: "User" = Relationship(back_populates="paper_sync_tasks")

    executions: list["PaperSyncTaskExecution"] = Relationship(
        back_populates="paper_sync_task", cascade_delete=True
    )


class PaperSyncTaskPublic(PaperSyncTaskBase):
    id: uuid.UUID
    owner: UserPublic | None = None
    created_at: DateTime
    updated_at: DateTime


class PaperSyncTasksPublic(SQLModel):
    data: list[PaperSyncTaskPublic]
    count: int
