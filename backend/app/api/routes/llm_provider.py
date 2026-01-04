import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.llm_provider import (
    LLMProvider,
    LLMProviderCreate,
    LLMProviderPublic,
    LLMProvidersPublic,
    LLMProviderUpdate,
)
from app.model.task import Task

router = APIRouter(tags=["LLMProvider"], prefix="/llm-providers")


def update_translation_tasks(session: SessionDep) -> None:
    """
    Update translation tasks status based on active default LLM provider.
    """
    # Check for active default provider
    active_default = session.exec(
        select(LLMProvider).where(
            LLMProvider.is_active == True,
            LLMProvider.is_default == True,  # noqa: E712
        )
    ).first()

    should_enable = active_default is not None

    target_tasks = [
        "translate_paper_title",
        "translate_paper_summary",
        "translate_category_name",
        "translate_category_description",
    ]

    tasks = session.exec(
        select(Task).where(Task.celery_task_name.in_(target_tasks))
    ).all()

    for task in tasks:
        if task.enabled != should_enable:
            task.enabled = should_enable
            session.add(task)

    session.commit()


@router.get("/", response_model=LLMProvidersPublic, summary="Retrieve LLM providers")
def read_llm_providers(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve LLM providers.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    count_statement = select(func.count()).select_from(LLMProvider)
    statement = select(LLMProvider).offset(skip).limit(limit)

    total = session.exec(count_statement).one()
    providers = session.exec(statement).all()

    return LLMProvidersPublic(data=providers, total=total)


@router.post("/", response_model=LLMProviderPublic, summary="Create LLM provider")
def create_llm_provider(
    *, session: SessionDep, current_user: CurrentUser, provider_in: LLMProviderCreate
) -> Any:
    """
    Create new LLM provider.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    if provider_in.is_default:
        # Unset other defaults
        statement = select(LLMProvider).where(LLMProvider.is_default == True)
        existing_defaults = session.exec(statement).all()
        for p in existing_defaults:
            p.is_default = False
            session.add(p)

    provider = LLMProvider.model_validate(provider_in)
    session.add(provider)
    session.commit()
    session.refresh(provider)

    update_translation_tasks(session)

    return provider


@router.put(
    "/{provider_id}", response_model=LLMProviderPublic, summary="Update LLM provider"
)
def update_llm_provider(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    provider_id: uuid.UUID,
    provider_in: LLMProviderUpdate,
) -> Any:
    """
    Update an LLM provider.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    provider = session.get(LLMProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="LLM Provider not found")

    if provider_in.is_default:
        # Unset other defaults
        statement = (
            select(LLMProvider)
            .where(LLMProvider.is_default == True)
            .where(LLMProvider.id != provider_id)
        )
        existing_defaults = session.exec(statement).all()
        for p in existing_defaults:
            p.is_default = False
            session.add(p)

    update_data = provider_in.model_dump(exclude_unset=True)
    provider.sqlmodel_update(update_data)
    session.add(provider)
    session.commit()
    session.refresh(provider)

    update_translation_tasks(session)

    return provider


@router.get(
    "/{provider_id}", response_model=LLMProviderPublic, summary="Get LLM provider by ID"
)
def read_llm_provider(
    session: SessionDep, current_user: CurrentUser, provider_id: uuid.UUID
) -> Any:
    """
    Get LLM provider by ID.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    provider = session.get(LLMProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="LLM Provider not found")
    return provider


@router.delete("/{provider_id}", summary="Delete LLM provider")
def delete_llm_provider(
    session: SessionDep, current_user: CurrentUser, provider_id: uuid.UUID
) -> Any:
    """
    Delete an LLM provider.
    """
    if not current_user.is_superuser:
        raise HTTPException(status_code=400, detail="Not enough permissions")

    provider = session.get(LLMProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="LLM Provider not found")

    if provider.is_default:
        # Find the most recent provider that is NOT the one being deleted
        statement = (
            select(LLMProvider)
            .where(LLMProvider.id != provider_id)
            .order_by(LLMProvider.created_at.desc())
            .limit(1)
        )
        new_default = session.exec(statement).first()
        if new_default:
            new_default.is_default = True
            session.add(new_default)

    session.delete(provider)
    session.commit()

    update_translation_tasks(session)

    return {"ok": True}
