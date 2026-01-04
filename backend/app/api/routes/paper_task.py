import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.base import Message
from app.model.paper_task import (
    PaperTask,
    PaperTaskCreate,
    PaperTaskPublic,
    PaperTasksPublic,
    PaperTaskUpdate,
)
from app.model.task import Task, TaskCreate, TaskType
from app.worker.celery import celery_app

router = APIRouter(tags=["PaperTask"], prefix="/paper-tasks")


@router.get("/", response_model=PaperTasksPublic)
def read_paper_tasks(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve paper tasks.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(PaperTask)
        statement = select(PaperTask).offset(skip).limit(limit)
    else:
        count_statement = (
            select(func.count())
            .select_from(PaperTask)
            .where(PaperTask.owner_id == current_user.id)
        )
        statement = (
            select(PaperTask)
            .where(PaperTask.owner_id == current_user.id)
            .offset(skip)
            .limit(limit)
        )

    count = session.exec(count_statement).one()
    paper_tasks = session.exec(statement).all()

    results = []
    for pt in paper_tasks:
        pt_public = PaperTaskPublic.model_validate(pt)
        if pt.task:
            pt_public.status = pt.task.status
            pt_public.enabled = pt.task.enabled
        results.append(pt_public)

    return PaperTasksPublic(data=results, count=count)


@router.get("/{id}", response_model=PaperTaskPublic)
def read_paper_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get paper task by ID.
    """
    paper_task = session.get(PaperTask, id)
    if not paper_task:
        raise HTTPException(status_code=404, detail="Paper task not found")
    if not current_user.is_superuser and paper_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    return paper_task


@router.post("/", response_model=PaperTaskPublic)
def create_paper_task(
    session: SessionDep,
    current_user: CurrentUser,
    paper_task_in: PaperTaskCreate,
) -> Any:
    """
    Create new paper task.
    """
    # Create the underlying Task first
    celery_kwargs = {
        "title": paper_task_in.title,
        "author": paper_task_in.author,
        "abstract": paper_task_in.abstract,
        "subject_category": paper_task_in.subject_category,
        "comment": paper_task_in.comment,
        "journal_reference": paper_task_in.journal_reference,
        "report_number": paper_task_in.report_number,
        "all": paper_task_in.all,
        "max_results": paper_task_in.max_results,
    }
    if paper_task_in.begin_date:
        celery_kwargs["begin_date"] = paper_task_in.begin_date.strftime("%Y%m%d")
    if paper_task_in.end_date:
        celery_kwargs["end_date"] = paper_task_in.end_date.strftime("%Y%m%d")

    task_in = TaskCreate(
        name=paper_task_in.name,
        description=paper_task_in.description,
        task_type=TaskType.ASYNC,
        celery_task_name="fetch_arxiv_papers",
        celery_task_kwargs=json.dumps(celery_kwargs),
        enabled=paper_task_in.enabled,
    )
    task = Task.model_validate(task_in, update={"owner_id": current_user.id})
    session.add(task)
    session.commit()
    session.refresh(task)

    paper_task = PaperTask.model_validate(
        paper_task_in, update={"owner_id": current_user.id, "task_id": task.id}
    )
    session.add(paper_task)
    session.commit()
    session.refresh(paper_task)

    if task.enabled:
        celery_app.send_task(
            "fetch_arxiv_papers",
            kwargs=celery_kwargs,
            headers={"__db_task_id": str(task.id)},
        )

    return paper_task


@router.put("/{id}", response_model=PaperTaskPublic)
def update_paper_task(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    paper_task_in: PaperTaskUpdate,
) -> Any:
    """
    Update a paper task.
    """
    paper_task = session.get(PaperTask, id)
    if not paper_task:
        raise HTTPException(status_code=404, detail="Paper task not found")
    if not current_user.is_superuser and paper_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    update_dict = paper_task_in.model_dump(exclude_unset=True)
    paper_task.sqlmodel_update(update_dict)
    session.add(paper_task)

    if paper_task.task_id:
        task = session.get(Task, paper_task.task_id)
        if task:
            celery_kwargs = {
                "title": paper_task.title,
                "author": paper_task.author,
                "abstract": paper_task.abstract,
                "subject_category": paper_task.subject_category,
                "comment": paper_task.comment,
                "journal_reference": paper_task.journal_reference,
                "report_number": paper_task.report_number,
                "all": paper_task.all,
                "max_results": paper_task.max_results,
            }
            if paper_task.begin_date:
                celery_kwargs["begin_date"] = paper_task.begin_date.strftime("%Y%m%d")
            if paper_task.end_date:
                celery_kwargs["end_date"] = paper_task.end_date.strftime("%Y%m%d")

            task.celery_task_kwargs = json.dumps(celery_kwargs)
            if paper_task_in.name:
                task.name = paper_task_in.name
            if paper_task_in.enabled is not None:
                task.enabled = paper_task_in.enabled

            session.add(task)

    session.commit()
    session.refresh(paper_task)
    return paper_task


@router.delete("/{id}", response_model=Message)
def delete_paper_task(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Delete a paper task.
    """
    paper_task = session.get(PaperTask, id)
    if not paper_task:
        raise HTTPException(status_code=404, detail="Paper task not found")
    if not current_user.is_superuser and paper_task.owner_id != current_user.id:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    if paper_task.task_id:
        task = session.get(Task, paper_task.task_id)
        if task:
            session.delete(task)

    session.delete(paper_task)
    session.commit()
    return Message(message="Paper task deleted successfully")
