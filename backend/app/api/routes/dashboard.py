from typing import Any

from fastapi import APIRouter
from sqlmodel import func, select

from app.api.deps import SessionDep
from app.model.author import Author
from app.model.category import Category
from app.model.paper import Paper
from app.model.user import User

router = APIRouter()


@router.get("/stats")
def get_dashboard_stats(session: SessionDep) -> Any:
    """
    Get dashboard statistics.
    """
    total_papers = session.exec(select(func.count(Paper.id))).one()
    total_authors = session.exec(select(func.count(Author.id))).one()
    total_categories = session.exec(select(func.count(Category.id))).one()
    total_users = session.exec(select(func.count(User.id))).one()

    return {
        "total_papers": total_papers,
        "total_authors": total_authors,
        "total_categories": total_categories,
        "total_users": total_users,
    }


@router.get("/category-distribution")
def get_category_distribution(session: SessionDep) -> Any:
    """
    Get category distribution by prefix.
    """
    statement = select(Category.code)
    results = session.exec(statement).all()

    # Aggregate by prefix in Python
    distribution = {}
    for code in results:
        prefix = code.split(".")[0]
        if prefix not in distribution:
            distribution[prefix] = 0
        distribution[prefix] += 1

    # Sort by count descending
    sorted_distribution = dict(sorted(distribution.items(), key=lambda item: item[1]))

    return sorted_distribution


@router.get("/paper-growth")
def get_paper_growth(session: SessionDep) -> Any:
    """
    Get paper growth over time (monthly).
    """
    statement = (
        select(
            func.date_trunc("month", Paper.published).label("month"),
            func.count(Paper.id),
        )
        .where(Paper.published != None)
        .group_by("month")
        .order_by("month")
    )

    results = session.exec(statement).all()

    growth = {}
    for month, count in results:
        if month:
            key = month.strftime("%Y-%m")
            growth[key] = count

    return growth
