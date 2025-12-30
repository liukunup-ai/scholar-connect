import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.base import Message
from app.model.paper_sync_task import PaperSyncTask
from app.model.paper_sync_task_execution import (
    PaperSyncTaskExecution,
    PaperSyncTaskExecutionPublic,
    PaperSyncTaskExecutionsPublic,
)

router = APIRouter(
    tags=["PaperSyncTaskExecution"], prefix="/paper-sync-task-executions"
)


@router.get("/", response_model=PaperSyncTaskExecutionsPublic)
def read_paper_sync_task_executions(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve paper sync task executions.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(PaperSyncTaskExecution)
        statement = (
            select(PaperSyncTaskExecution)
            .offset(skip)
            .limit(limit)
            .order_by(PaperSyncTaskExecution.created_at.desc())
        )
    else:
        count_statement = (
            select(func.count())
            .select_from(PaperSyncTaskExecution)
            .join(PaperSyncTask)
            .where(PaperSyncTask.owner_id == current_user.id)
        )
        statement = (
            select(PaperSyncTaskExecution)
            .join(PaperSyncTask)
            .where(PaperSyncTask.owner_id == current_user.id)
            .offset(skip)
            .limit(limit)
            .order_by(PaperSyncTaskExecution.created_at.desc())
        )

    count = session.exec(count_statement).one()
    executions = session.exec(statement).all()

    return PaperSyncTaskExecutionsPublic(data=executions, count=count)


@router.get("/{id}", response_model=PaperSyncTaskExecutionPublic)
def read_paper_sync_task_execution(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get paper sync task execution by ID.
    """
    execution = session.get(PaperSyncTaskExecution, id)
    if not execution:
        raise HTTPException(
            status_code=404, detail="Paper sync task execution not found"
        )

    # Check permissions
    if not current_user.is_superuser:
        # We need to load the task to check the owner
        # Since we have the relationship, we can access it, but it might be lazy loaded.
        # Better to query it or rely on lazy loading if session is active.
        # Let's check via query to be safe and explicit.
        task = session.get(PaperSyncTask, execution.paper_sync_task_id)
        if not task or task.owner_id != current_user.id:
            raise HTTPException(status_code=400, detail="Not enough permissions")

    return execution


@router.delete("/{id}", response_model=Message)
def delete_paper_sync_task_execution(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Delete a paper sync task execution.
    """
    execution = session.get(PaperSyncTaskExecution, id)
    if not execution:
        raise HTTPException(
            status_code=404, detail="Paper sync task execution not found"
        )

    if not current_user.is_superuser:
        task = session.get(PaperSyncTask, execution.paper_sync_task_id)
        if not task or task.owner_id != current_user.id:
            raise HTTPException(status_code=400, detail="Not enough permissions")

    session.delete(execution)
    session.commit()
    return Message(message="Paper sync task execution deleted successfully")
