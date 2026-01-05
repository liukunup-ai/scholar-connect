from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.model.collection import (
    CollectionTag,
    CollectionTagCreate,
    CollectionTagPublic,
    CollectionTagsPublic,
    CollectionTagUpdate,
    PaperCollection,
    PaperCollectionCreate,
    PaperCollectionPublic,
    PaperCollectionsPublic,
    PaperCollectionUpdate,
)
from app.model.paper import Paper

router = APIRouter()


# Collection Tags endpoints
@router.get("/tags", response_model=CollectionTagsPublic)
def read_collection_tags(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> CollectionTagsPublic:
    """
    Retrieve collection tags for current user.
    """
    count_statement = select(func.count()).select_from(CollectionTag).where(
        CollectionTag.owner_id == current_user.id
    )
    statement = (
        select(CollectionTag)
        .where(CollectionTag.owner_id == current_user.id)
        .offset(skip)
        .limit(limit)
        .order_by(CollectionTag.created_at.desc())
    )

    count = session.exec(count_statement).one()
    tags = session.exec(statement).all()

    return CollectionTagsPublic(tags=tags, count=count)


@router.post("/tags", response_model=CollectionTagPublic)
def create_collection_tag(
    session: SessionDep,
    current_user: CurrentUser,
    tag_in: CollectionTagCreate,
) -> CollectionTag:
    """
    Create new collection tag.
    """
    # Check if parent_id exists and belongs to current user
    if tag_in.parent_id:
        parent = session.get(CollectionTag, tag_in.parent_id)
        if not parent or parent.owner_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Parent tag not found",
            )

    tag = CollectionTag.model_validate(tag_in, update={"owner_id": current_user.id})
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag


@router.get("/tags/{tag_id}", response_model=CollectionTagPublic)
def read_collection_tag(
    session: SessionDep,
    current_user: CurrentUser,
    tag_id: UUID,
) -> CollectionTag:
    """
    Get collection tag by ID.
    """
    tag = session.get(CollectionTag, tag_id)
    if not tag or tag.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection tag not found")
    return tag


@router.patch("/tags/{tag_id}", response_model=CollectionTagPublic)
def update_collection_tag(
    session: SessionDep,
    current_user: CurrentUser,
    tag_id: UUID,
    tag_in: CollectionTagUpdate,
) -> CollectionTag:
    """
    Update collection tag.
    """
    tag = session.get(CollectionTag, tag_id)
    if not tag or tag.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection tag not found")

    # Check if parent_id exists and belongs to current user
    if tag_in.parent_id:
        parent = session.get(CollectionTag, tag_in.parent_id)
        if not parent or parent.owner_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Parent tag not found",
            )
        # Prevent circular reference
        if tag_in.parent_id == tag_id:
            raise HTTPException(
                status_code=400,
                detail="Cannot set tag as its own parent",
            )

    update_dict = tag_in.model_dump(exclude_unset=True)
    tag.sqlmodel_update(update_dict)
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag


@router.delete("/tags/{tag_id}")
def delete_collection_tag(
    session: SessionDep,
    current_user: CurrentUser,
    tag_id: UUID,
) -> dict:
    """
    Delete collection tag.
    """
    tag = session.get(CollectionTag, tag_id)
    if not tag or tag.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection tag not found")

    # Check if tag has children
    children = session.exec(
        select(CollectionTag).where(CollectionTag.parent_id == tag_id)
    ).first()
    if children:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete tag with children",
        )

    session.delete(tag)
    session.commit()
    return {"message": "Collection tag deleted successfully"}


# Paper Collections endpoints
@router.get("/", response_model=PaperCollectionsPublic)
def read_paper_collections(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    tag_id: UUID | None = None,
) -> PaperCollectionsPublic:
    """
    Retrieve paper collections for current user.
    """
    count_statement = select(func.count()).select_from(PaperCollection).where(
        PaperCollection.owner_id == current_user.id
    )
    statement = (
        select(PaperCollection)
        .where(PaperCollection.owner_id == current_user.id)
        .offset(skip)
        .limit(limit)
        .order_by(PaperCollection.created_at.desc())
    )

    if tag_id:
        count_statement = count_statement.where(PaperCollection.tag_id == tag_id)
        statement = statement.where(PaperCollection.tag_id == tag_id)

    count = session.exec(count_statement).one()
    collections = session.exec(statement).all()

    return PaperCollectionsPublic(collections=collections, count=count)


@router.post("/", response_model=PaperCollectionPublic)
def create_paper_collection(
    session: SessionDep,
    current_user: CurrentUser,
    collection_in: PaperCollectionCreate,
) -> PaperCollection:
    """
    Add paper to collection.
    """
    # Check if paper exists
    paper = session.get(Paper, collection_in.paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    # Check if tag exists and belongs to current user
    tag = session.get(CollectionTag, collection_in.tag_id)
    if not tag or tag.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection tag not found")

    # Check if paper is already in this tag
    existing = session.exec(
        select(PaperCollection)
        .where(PaperCollection.paper_id == collection_in.paper_id)
        .where(PaperCollection.tag_id == collection_in.tag_id)
        .where(PaperCollection.owner_id == current_user.id)
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Paper already in this collection",
        )

    collection = PaperCollection.model_validate(
        collection_in, update={"owner_id": current_user.id}
    )
    session.add(collection)
    session.commit()
    session.refresh(collection)
    return collection


@router.get("/{collection_id}", response_model=PaperCollectionPublic)
def read_paper_collection(
    session: SessionDep,
    current_user: CurrentUser,
    collection_id: UUID,
) -> PaperCollection:
    """
    Get paper collection by ID.
    """
    collection = session.get(PaperCollection, collection_id)
    if not collection or collection.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Paper collection not found")
    return collection


@router.patch("/{collection_id}", response_model=PaperCollectionPublic)
def update_paper_collection(
    session: SessionDep,
    current_user: CurrentUser,
    collection_id: UUID,
    collection_in: PaperCollectionUpdate,
) -> PaperCollection:
    """
    Update paper collection.
    """
    collection = session.get(PaperCollection, collection_id)
    if not collection or collection.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Paper collection not found")

    # Check if new tag exists and belongs to current user
    if collection_in.tag_id:
        tag = session.get(CollectionTag, collection_in.tag_id)
        if not tag or tag.owner_id != current_user.id:
            raise HTTPException(status_code=404, detail="Collection tag not found")

    update_dict = collection_in.model_dump(exclude_unset=True)
    collection.sqlmodel_update(update_dict)
    session.add(collection)
    session.commit()
    session.refresh(collection)
    return collection


@router.delete("/{collection_id}")
def delete_paper_collection(
    session: SessionDep,
    current_user: CurrentUser,
    collection_id: UUID,
) -> dict:
    """
    Remove paper from collection.
    """
    collection = session.get(PaperCollection, collection_id)
    if not collection or collection.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Paper collection not found")

    session.delete(collection)
    session.commit()
    return {"message": "Paper removed from collection successfully"}


@router.get("/paper/{paper_id}", response_model=PaperCollectionsPublic)
def read_paper_collections_by_paper(
    session: SessionDep,
    current_user: CurrentUser,
    paper_id: UUID,
) -> PaperCollectionsPublic:
    """
    Get all collections for a specific paper.
    """
    # Check if paper exists
    paper = session.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    count_statement = (
        select(func.count())
        .select_from(PaperCollection)
        .where(PaperCollection.paper_id == paper_id)
        .where(PaperCollection.owner_id == current_user.id)
    )
    statement = (
        select(PaperCollection)
        .where(PaperCollection.paper_id == paper_id)
        .where(PaperCollection.owner_id == current_user.id)
        .order_by(PaperCollection.created_at.desc())
    )

    count = session.exec(count_statement).one()
    collections = session.exec(statement).all()

    return PaperCollectionsPublic(collections=collections, count=count)
