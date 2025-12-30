import uuid

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.author import (
    Author,
    AuthorCreate,
    AuthorPublic,
    AuthorsPublic,
    AuthorUpdate,
)

router = APIRouter(tags=["Author"], prefix="/authors")


@router.get("/", response_model=AuthorsPublic, summary="Retrieve authors")
def read_authors(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> AuthorsPublic:
    """
    Retrieve authors.
    """
    count_statement = select(func.count()).select_from(Author)
    data_statement = select(Author).offset(skip).limit(limit)

    total = session.exec(count_statement).one()
    authors = session.exec(data_statement).all()

    return AuthorsPublic(authors=authors, count=total)


@router.get("/{author_id}", response_model=AuthorPublic, summary="Get author by ID")
def read_author(
    session: SessionDep, current_user: CurrentUser, author_id: uuid.UUID
) -> AuthorPublic:
    """
    Get author by ID.
    """
    author = session.get(Author, author_id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    return author


@router.post("/", response_model=AuthorPublic, summary="Create new author")
def create_author(
    *, session: SessionDep, current_user: CurrentUser, author_in: AuthorCreate
) -> AuthorPublic:
    """
    Create new author.
    """
    author = Author.model_validate(author_in)
    session.add(author)
    session.commit()
    session.refresh(author)
    return author


@router.put("/{author_id}", response_model=AuthorPublic, summary="Update an author")
def update_author(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    author_id: uuid.UUID,
    author_in: AuthorUpdate,
) -> AuthorPublic:
    """
    Update an author.
    """
    author = session.get(Author, author_id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")

    update_data = author_in.model_dump(exclude_unset=True)
    author.sqlmodel_update(update_data)
    session.add(author)
    session.commit()
    session.refresh(author)
    return author


@router.delete("/{author_id}", summary="Delete an author")
def delete_author(
    session: SessionDep, current_user: CurrentUser, author_id: uuid.UUID
) -> dict:
    """
    Delete an author.
    """
    author = session.get(Author, author_id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")

    session.delete(author)
    session.commit()
    return {"ok": True}
