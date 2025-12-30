import uuid

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.category import (
    CategoriesPublic,
    Category,
    CategoryCreate,
    CategoryPublic,
    CategoryUpdate,
)

router = APIRouter(tags=["Category"], prefix="/categories")


@router.get("/", response_model=CategoriesPublic, summary="Retrieve categories")
def read_categories(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> CategoriesPublic:
    """
    Retrieve categories.
    """
    count_statement = select(func.count()).select_from(Category)
    data_statement = select(Category).offset(skip).limit(limit)

    total = session.exec(count_statement).one()
    categories = session.exec(data_statement).all()

    return CategoriesPublic(categories=categories, count=total)


@router.get(
    "/{category_id}", response_model=CategoryPublic, summary="Get category by ID"
)
def read_category(
    session: SessionDep, current_user: CurrentUser, category_id: uuid.UUID
) -> CategoryPublic:
    """
    Get category by ID.
    """
    category = session.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.post("/", response_model=CategoryPublic, summary="Create new category")
def create_category(
    *, session: SessionDep, current_user: CurrentUser, category_in: CategoryCreate
) -> CategoryPublic:
    """
    Create new category.
    """
    category = Category.model_validate(category_in)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


@router.put(
    "/{category_id}", response_model=CategoryPublic, summary="Update a category"
)
def update_category(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    category_id: uuid.UUID,
    category_in: CategoryUpdate,
) -> CategoryPublic:
    """
    Update a category.
    """
    category = session.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    update_data = category_in.model_dump(exclude_unset=True)
    category.sqlmodel_update(update_data)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


@router.delete("/{category_id}", summary="Delete a category")
def delete_category(
    session: SessionDep, current_user: CurrentUser, category_id: uuid.UUID
) -> dict:
    """
    Delete a category.
    """
    category = session.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    session.delete(category)
    session.commit()
    return {"ok": True}
