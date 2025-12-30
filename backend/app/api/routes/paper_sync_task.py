import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.base import Message
from app.model.paper_sync_task import (
    PaperSyncTask,
    PaperSyncTaskCreate,
    PaperSyncTaskPublic,
    PaperSyncTasksPublic,
    PaperSyncTaskUpdate,
)
from app.model.paper_sync_task_execution import (
    PaperSyncTaskExecution,
    PaperSyncTaskExecutionsPublic,
)

router = APIRouter(tags=["PaperSyncTask"], prefix="/paper-sync-tasks")


@router.get("/", response_model=PaperSyncTasksPublic)
def read_paper_sync_tasks(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve paper sync tasks.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(PaperSyncTask)
        statement = select(PaperSyncTask).offset(skip).limit(limit)
    else:
        count_statement = (
            select(func.count())
            .select_from(PaperSyncTask)
            .where(PaperSyncTask.owner_id == current_user.id)
        )
        statement = (
            select(PaperSyncTask)
            .where(PaperSyncTask.owner_id == current_user.id)
            .offset(skip)
            .limit(limit)
        )

    count = session.exec(count_statement).one()
    paper_sync_tasks = session.exec(statement).all()

    return PaperSyncTasksPublic(data=paper_sync_tasks, count=count)


@router.get("/{id}", response_model=PaperSyncTaskPublic)
def read_paper_sync_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get paper sync task by ID.
    """
    paper_sync_task = session.get(PaperSyncTask, id)
    if not paper_sync_task:
        raise HTTPException(status_code=404, detail="Paper sync task not found")
    if not current_user.is_superuser and paper_sync_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return paper_sync_task


@router.post("/", response_model=PaperSyncTaskPublic)
def create_paper_sync_task(
    session: SessionDep,
    current_user: CurrentUser,
    paper_sync_task_in: PaperSyncTaskCreate,
) -> Any:
    """
    Create new paper sync task.
    """
    paper_sync_task = PaperSyncTask.model_validate(
        paper_sync_task_in, update={"owner_id": current_user.id}
    )
    session.add(paper_sync_task)
    session.commit()
    session.refresh(paper_sync_task)
    return paper_sync_task


@router.put("/{id}", response_model=PaperSyncTaskPublic)
def update_paper_sync_task(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    paper_sync_task_in: PaperSyncTaskUpdate,
) -> Any:
    """
    Update a paper sync task.
    """
    paper_sync_task = session.get(PaperSyncTask, id)
    if not paper_sync_task:
        raise HTTPException(status_code=404, detail="Paper sync task not found")
    if not current_user.is_superuser and paper_sync_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    update_dict = paper_sync_task_in.model_dump(exclude_unset=True)
    paper_sync_task.sqlmodel_update(update_dict)
    session.add(paper_sync_task)
    session.commit()
    session.refresh(paper_sync_task)
    return paper_sync_task


@router.get("/{id}/executions", response_model=PaperSyncTaskExecutionsPublic)
def read_paper_sync_task_executions(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Get paper sync task executions by ID.
    """
    paper_sync_task = session.get(PaperSyncTask, id)
    if not paper_sync_task:
        raise HTTPException(status_code=404, detail="Paper sync task not found")
    if not current_user.is_superuser and paper_sync_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    count_statement = (
        select(func.count())
        .select_from(PaperSyncTaskExecution)
        .where(PaperSyncTaskExecution.paper_sync_task_id == id)
    )
    statement = (
        select(PaperSyncTaskExecution)
        .where(PaperSyncTaskExecution.paper_sync_task_id == id)
        .order_by(PaperSyncTaskExecution.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    count = session.exec(count_statement).one()
    executions = session.exec(statement).all()

    return PaperSyncTaskExecutionsPublic(data=executions, count=count)


@router.delete("/{id}", response_model=Message)
def delete_paper_sync_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Delete a paper sync task.
    """
    paper_sync_task = session.get(PaperSyncTask, id)
    if not paper_sync_task:
        raise HTTPException(status_code=404, detail="Paper sync task not found")
    if not current_user.is_superuser and paper_sync_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    session.delete(paper_sync_task)
    session.commit()
    return Message(message="Paper sync task deleted successfully")
