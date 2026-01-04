import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from .base import BaseDataModel, DateTime
from .user import UserPublic

if TYPE_CHECKING:
    from .task import Task
    from .user import User


class PaperTaskBase(SQLModel):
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


class PaperTaskCreate(PaperTaskBase):
    enabled: bool = True


class PaperTaskUpdate(PaperTaskBase):
    name: str | None = None
    enabled: bool | None = None


class PaperTask(PaperTaskBase, BaseDataModel, table=True):
    __tablename__ = "paper_tasks"

    owner_id: uuid.UUID = Field(foreign_key="users.id", nullable=False)
    owner: "User" = Relationship(back_populates="paper_tasks")

    task_id: uuid.UUID | None = Field(foreign_key="tasks.id", nullable=True)
    task: "Task" = Relationship(back_populates="paper_task")


class PaperTaskPublic(PaperTaskBase):
    id: uuid.UUID
    owner: UserPublic | None = None
    task_id: uuid.UUID | None = None
    created_at: DateTime
    updated_at: DateTime
    status: str | None = None
    enabled: bool | None = None


class PaperTasksPublic(SQLModel):
    data: list[PaperTaskPublic]
    count: int
