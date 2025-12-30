from datetime import datetime
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy.orm import selectinload
from sqlmodel import func, or_, select

from app.api.deps import SessionDep
from app.model.link import PaperAuthorLink
from app.model.paper import Paper, PapersPublic

router = APIRouter()


@router.get("/", response_model=PapersPublic)
def read_papers(
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    author_id: UUID | None = None,
    keyword: str | None = None,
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
        keyword_filter = or_(
            Paper.title.contains(keyword), Paper.summary.contains(keyword)
        )
        count_statement = count_statement.where(keyword_filter)
        statement = statement.where(keyword_filter)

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
