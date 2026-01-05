from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy.orm import selectinload
from sqlmodel import col, func, or_, select

from app.api.deps import SessionDep
from app.model.author import Author
from app.model.link import PaperAuthorLink
from app.model.paper import Paper, PapersPublic

router = APIRouter()


@router.get("/", response_model=PapersPublic)
def read_papers(
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    author_id: UUID | None = None,
    keyword: list[str] | None = Query(None),
    title: list[str] | None = Query(None),
    abstract: list[str] | None = Query(None),
    author_name: list[str] | None = Query(None),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> PapersPublic:
    """
    Retrieve papers.
    """
    count_statement = select(func.count()).select_from(Paper)
    statement = select(Paper).options(
        selectinload(Paper.authors), selectinload(Paper.categories)
    )

    if author_id:
        count_statement = count_statement.join(PaperAuthorLink).where(
            PaperAuthorLink.author_id == author_id
        )
        statement = statement.join(PaperAuthorLink).where(
            PaperAuthorLink.author_id == author_id
        )

    if keyword:
        for k in keyword:
            keyword_filter = or_(
                col(Paper.title).icontains(k),
                col(Paper.summary).icontains(k),
                Paper.authors.any(col(Author.name).icontains(k)),
            )
            count_statement = count_statement.where(keyword_filter)
            statement = statement.where(keyword_filter)

    if title:
        for t in title:
            title_filter = col(Paper.title).icontains(t)
            count_statement = count_statement.where(title_filter)
            statement = statement.where(title_filter)

    if abstract:
        for a in abstract:
            abstract_filter = col(Paper.summary).icontains(a)
            count_statement = count_statement.where(abstract_filter)
            statement = statement.where(abstract_filter)

    if author_name:
        for a in author_name:
            author_filter = Paper.authors.any(col(Author.name).icontains(a))
            count_statement = count_statement.where(author_filter)
            statement = statement.where(author_filter)

    if start_date:
        count_statement = count_statement.where(Paper.published >= start_date)
        statement = statement.where(Paper.published >= start_date)

    if end_date:
        count_statement = count_statement.where(Paper.published <= end_date)
        statement = statement.where(Paper.published <= end_date)

    count = session.exec(count_statement).one()

    statement = statement.offset(skip).limit(limit).order_by(Paper.published.desc())
    papers = session.exec(statement).all()

    return PapersPublic(papers=papers, count=count)
