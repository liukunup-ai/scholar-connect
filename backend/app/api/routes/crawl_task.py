import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.crawl_task import (
    CrawlTask,
    CrawlTaskCreate,
    CrawlTaskPublic,
    CrawlTasksPublic,
    CrawlTaskUpdate,
)
from app.model.crawl_task_execution import (
    CrawlTaskExecution,
    CrawlTaskExecutionsPublic,
)
from app.model.base import Message

router = APIRouter(tags=["CrawlTask"], prefix="/crawl-tasks")

@router.get("/", response_model=CrawlTasksPublic)
def read_crawl_tasks(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve crawl tasks.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(CrawlTask)
        statement = select(CrawlTask).offset(skip).limit(limit)
    else:
        count_statement = (
            select(func.count())
            .select_from(CrawlTask)
            .where(CrawlTask.owner_id == current_user.id)
        )
        statement = (
            select(CrawlTask)
            .where(CrawlTask.owner_id == current_user.id)
            .offset(skip)
            .limit(limit)
        )

    count = session.exec(count_statement).one()
    crawl_tasks = session.exec(statement).all()

    return CrawlTasksPublic(data=crawl_tasks, count=count)

@router.get("/{id}", response_model=CrawlTaskPublic)
def read_crawl_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get crawl task by ID.
    """
    crawl_task = session.get(CrawlTask, id)
    if not crawl_task:
        raise HTTPException(status_code=404, detail="Crawl task not found")
    if not current_user.is_superuser and crawl_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return crawl_task

@router.post("/", response_model=CrawlTaskPublic)
def create_crawl_task(
    session: SessionDep, current_user: CurrentUser, crawl_task_in: CrawlTaskCreate
) -> Any:
    """
    Create new crawl task.
    """
    crawl_task = CrawlTask.model_validate(crawl_task_in, update={"owner_id": current_user.id})
    session.add(crawl_task)
    session.commit()
    session.refresh(crawl_task)
    return crawl_task

@router.put("/{id}", response_model=CrawlTaskPublic)
def update_crawl_task(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    crawl_task_in: CrawlTaskUpdate,
) -> Any:
    """
    Update a crawl task.
    """
    crawl_task = session.get(CrawlTask, id)
    if not crawl_task:
        raise HTTPException(status_code=404, detail="Crawl task not found")
    if not current_user.is_superuser and crawl_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    update_dict = crawl_task_in.model_dump(exclude_unset=True)
    crawl_task.sqlmodel_update(update_dict)
    session.add(crawl_task)
    session.commit()
    session.refresh(crawl_task)
    return crawl_task


@router.get("/{id}/executions", response_model=CrawlTaskExecutionsPublic)
def read_crawl_task_executions(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Get crawl task executions by ID.
    """
    crawl_task = session.get(CrawlTask, id)
    if not crawl_task:
        raise HTTPException(status_code=404, detail="Crawl task not found")
    if not current_user.is_superuser and crawl_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    count_statement = (
        select(func.count())
        .select_from(CrawlTaskExecution)
        .where(CrawlTaskExecution.crawl_task_id == id)
    )
    statement = (
        select(CrawlTaskExecution)
        .where(CrawlTaskExecution.crawl_task_id == id)
        .order_by(CrawlTaskExecution.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    count = session.exec(count_statement).one()
    executions = session.exec(statement).all()

    return CrawlTaskExecutionsPublic(data=executions, count=count)


@router.delete("/{id}", response_model=Message)
def delete_crawl_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Delete a crawl task.
    """
    crawl_task = session.get(CrawlTask, id)
    if not crawl_task:
        raise HTTPException(status_code=404, detail="Crawl task not found")
    if not current_user.is_superuser and crawl_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    session.delete(crawl_task)
    session.commit()
    return Message(message="Crawl task deleted successfully")
