import uuid
from datetime import datetime

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.model.collection import CollectionTag, PaperCollection
from app.model.paper import Paper


def create_test_paper(session: Session) -> Paper:
    """Helper function to create a test paper."""
    paper = Paper(
        arxiv_id=f"test-{uuid.uuid4().hex[:8]}",
        title="Test Paper",
        summary="This is a test paper",
        html_url="https://arxiv.org/abs/test",
        pdf_url="https://arxiv.org/pdf/test.pdf",
        published=datetime.now(),
    )
    session.add(paper)
    session.commit()
    session.refresh(paper)
    return paper


def test_create_collection_tag(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test creating a collection tag."""
    data = {
        "name": "Machine Learning",
        "color": "#FF5733",
        "description": "Papers about machine learning"
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["name"] == data["name"]
    assert result["color"] == data["color"]
    assert result["description"] == data["description"]
    assert "id" in result
    assert "created_at" in result


def test_create_collection_tag_with_parent(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test creating a child collection tag."""
    # Create parent tag
    parent_data = {"name": "AI"}
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=parent_data,
    )
    assert r.status_code == 200
    parent_tag = r.json()
    
    # Create child tag
    child_data = {
        "name": "Deep Learning",
        "parent_id": parent_tag["id"]
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=child_data,
    )
    assert r.status_code == 200
    child_tag = r.json()
    assert child_tag["name"] == child_data["name"]
    assert child_tag["parent_id"] == parent_tag["id"]


def test_create_collection_tag_invalid_parent(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test creating a tag with invalid parent."""
    data = {
        "name": "Test Tag",
        "parent_id": str(uuid.uuid4())
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert "Parent tag not found" in r.json()["detail"]


def test_read_collection_tags(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test reading collection tags."""
    # Create some tags
    tags_data = [
        {"name": "Tag 1"},
        {"name": "Tag 2"},
        {"name": "Tag 3"}
    ]
    for tag_data in tags_data:
        client.post(
            f"{settings.API_V1_STR}/collections/tags",
            headers=superuser_token_headers,
            json=tag_data,
        )
    
    # Read tags
    r = client.get(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["count"] >= 3
    assert len(result["tags"]) >= 3


def test_read_collection_tag(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test reading a specific collection tag."""
    # Create a tag
    data = {"name": "Test Tag"}
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    tag_id = r.json()["id"]
    
    # Read the tag
    r = client.get(
        f"{settings.API_V1_STR}/collections/tags/{tag_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["id"] == tag_id
    assert result["name"] == data["name"]


def test_update_collection_tag(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test updating a collection tag."""
    # Create a tag
    data = {"name": "Original Name"}
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    tag_id = r.json()["id"]
    
    # Update the tag
    update_data = {
        "name": "Updated Name",
        "color": "#00FF00"
    }
    r = client.patch(
        f"{settings.API_V1_STR}/collections/tags/{tag_id}",
        headers=superuser_token_headers,
        json=update_data,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["name"] == update_data["name"]
    assert result["color"] == update_data["color"]


def test_update_collection_tag_self_parent(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test that a tag cannot be its own parent."""
    # Create a tag
    data = {"name": "Test Tag"}
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    tag_id = r.json()["id"]
    
    # Try to set itself as parent
    update_data = {"parent_id": tag_id}
    r = client.patch(
        f"{settings.API_V1_STR}/collections/tags/{tag_id}",
        headers=superuser_token_headers,
        json=update_data,
    )
    assert r.status_code == 400
    assert "Cannot set tag as its own parent" in r.json()["detail"]


def test_delete_collection_tag(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test deleting a collection tag."""
    # Create a tag
    data = {"name": "Test Tag"}
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json=data,
    )
    tag_id = r.json()["id"]
    
    # Delete the tag
    r = client.delete(
        f"{settings.API_V1_STR}/collections/tags/{tag_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    assert "deleted successfully" in r.json()["message"]
    
    # Verify it's deleted
    r = client.get(
        f"{settings.API_V1_STR}/collections/tags/{tag_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 404


def test_delete_collection_tag_with_children(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test that a tag with children cannot be deleted."""
    # Create parent tag
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Parent Tag"},
    )
    parent_id = r.json()["id"]
    
    # Create child tag
    client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Child Tag", "parent_id": parent_id},
    )
    
    # Try to delete parent
    r = client.delete(
        f"{settings.API_V1_STR}/collections/tags/{parent_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 400
    assert "Cannot delete tag with children" in r.json()["detail"]


def test_create_paper_collection(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test adding a paper to collection."""
    # Create a tag
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Test Tag"},
    )
    tag_id = r.json()["id"]
    
    # Create a paper
    paper = create_test_paper(session)
    
    # Add paper to collection
    data = {
        "paper_id": str(paper.id),
        "tag_id": tag_id,
        "note": "Interesting paper"
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["paper_id"] == str(paper.id)
    assert result["tag_id"] == tag_id
    assert result["note"] == data["note"]
    assert "id" in result
    assert "created_at" in result


def test_create_paper_collection_duplicate(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test that duplicate collections are prevented."""
    # Create a tag
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Test Tag"},
    )
    tag_id = r.json()["id"]
    
    # Create a paper
    paper = create_test_paper(session)
    
    # Add paper to collection
    data = {
        "paper_id": str(paper.id),
        "tag_id": tag_id,
        "note": "First note"
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    
    # Try to add same paper to same tag again
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 400
    assert "already in this collection" in r.json()["detail"]


def test_create_paper_collection_invalid_paper(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test creating collection with invalid paper."""
    # Create a tag
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Test Tag"},
    )
    tag_id = r.json()["id"]
    
    # Try to add non-existent paper
    data = {
        "paper_id": str(uuid.uuid4()),
        "tag_id": tag_id
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert "Paper not found" in r.json()["detail"]


def test_create_paper_collection_invalid_tag(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test creating collection with invalid tag."""
    # Create a paper
    paper = create_test_paper(session)
    
    # Try to add to non-existent tag
    data = {
        "paper_id": str(paper.id),
        "tag_id": str(uuid.uuid4())
    }
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert "Collection tag not found" in r.json()["detail"]


def test_read_paper_collections(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test reading paper collections."""
    # Create tags
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Tag 1"},
    )
    tag1_id = r.json()["id"]
    
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Tag 2"},
    )
    tag2_id = r.json()["id"]
    
    # Create papers and add to collections
    paper1 = create_test_paper(session)
    paper2 = create_test_paper(session)
    
    client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper1.id), "tag_id": tag1_id},
    )
    client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper2.id), "tag_id": tag2_id},
    )
    
    # Read all collections
    r = client.get(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["count"] >= 2
    assert len(result["collections"]) >= 2


def test_read_paper_collections_by_tag(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test filtering collections by tag."""
    # Create tags
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "ML Tag"},
    )
    ml_tag_id = r.json()["id"]
    
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "DL Tag"},
    )
    dl_tag_id = r.json()["id"]
    
    # Create papers
    paper1 = create_test_paper(session)
    paper2 = create_test_paper(session)
    paper3 = create_test_paper(session)
    
    # Add to different tags
    client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper1.id), "tag_id": ml_tag_id},
    )
    client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper2.id), "tag_id": ml_tag_id},
    )
    client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper3.id), "tag_id": dl_tag_id},
    )
    
    # Filter by ML tag
    r = client.get(
        f"{settings.API_V1_STR}/collections/?tag_id={ml_tag_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["count"] == 2
    for collection in result["collections"]:
        assert collection["tag_id"] == ml_tag_id


def test_read_paper_collection(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test reading a specific paper collection."""
    # Create tag and paper
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Test Tag"},
    )
    tag_id = r.json()["id"]
    paper = create_test_paper(session)
    
    # Add to collection
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper.id), "tag_id": tag_id},
    )
    collection_id = r.json()["id"]
    
    # Read the collection
    r = client.get(
        f"{settings.API_V1_STR}/collections/{collection_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["id"] == collection_id
    assert result["paper_id"] == str(paper.id)
    assert result["tag_id"] == tag_id


def test_update_paper_collection(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test updating a paper collection."""
    # Create tags and paper
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Tag 1"},
    )
    tag1_id = r.json()["id"]
    
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Tag 2"},
    )
    tag2_id = r.json()["id"]
    
    paper = create_test_paper(session)
    
    # Add to collection
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper.id), "tag_id": tag1_id, "note": "Original note"},
    )
    collection_id = r.json()["id"]
    
    # Update collection
    update_data = {
        "tag_id": tag2_id,
        "note": "Updated note"
    }
    r = client.patch(
        f"{settings.API_V1_STR}/collections/{collection_id}",
        headers=superuser_token_headers,
        json=update_data,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["tag_id"] == tag2_id
    assert result["note"] == update_data["note"]


def test_delete_paper_collection(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test deleting a paper collection."""
    # Create tag and paper
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Test Tag"},
    )
    tag_id = r.json()["id"]
    paper = create_test_paper(session)
    
    # Add to collection
    r = client.post(
        f"{settings.API_V1_STR}/collections/",
        headers=superuser_token_headers,
        json={"paper_id": str(paper.id), "tag_id": tag_id},
    )
    collection_id = r.json()["id"]
    
    # Delete collection
    r = client.delete(
        f"{settings.API_V1_STR}/collections/{collection_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    assert "removed from collection successfully" in r.json()["message"]
    
    # Verify it's deleted
    r = client.get(
        f"{settings.API_V1_STR}/collections/{collection_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 404


def test_read_paper_collections_by_paper(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test reading all collections for a specific paper."""
    # Create multiple tags
    tags = []
    for i in range(3):
        r = client.post(
            f"{settings.API_V1_STR}/collections/tags",
            headers=superuser_token_headers,
            json={"name": f"Tag {i}"},
        )
        tags.append(r.json()["id"])
    
    # Create a paper and add to multiple tags
    paper = create_test_paper(session)
    for tag_id in tags:
        client.post(
            f"{settings.API_V1_STR}/collections/",
            headers=superuser_token_headers,
            json={"paper_id": str(paper.id), "tag_id": tag_id},
        )
    
    # Read collections for this paper
    r = client.get(
        f"{settings.API_V1_STR}/collections/paper/{paper.id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["count"] == 3
    assert len(result["collections"]) == 3
    
    # Verify all collections are for this paper
    for collection in result["collections"]:
        assert collection["paper_id"] == str(paper.id)


def test_user_isolation(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    """Test that users can only see their own collections."""
    from tests.utils import random_email, random_lower_string
    from unittest.mock import patch
    
    # Create another user
    username = random_email()
    password = random_lower_string()
    user_data = {"email": username, "password": password, "username": username}
    
    with patch("app.api.routes.user.send_email"):
        r = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=user_data,
        )
    assert r.status_code == 200
    
    # Login as new user
    login_data = {"username": username, "password": password}
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    new_user_token = {"Authorization": f"Bearer {r.json()['access_token']}"}
    
    # Create tag as superuser
    r = client.post(
        f"{settings.API_V1_STR}/collections/tags",
        headers=superuser_token_headers,
        json={"name": "Superuser Tag"},
    )
    superuser_tag_id = r.json()["id"]
    
    # New user should not see superuser's tag
    r = client.get(
        f"{settings.API_V1_STR}/collections/tags/{superuser_tag_id}",
        headers=new_user_token,
    )
    assert r.status_code == 404
    
    # New user's tag list should be empty
    r = client.get(
        f"{settings.API_V1_STR}/collections/tags",
        headers=new_user_token,
    )
    assert r.status_code == 200
    result = r.json()
    assert result["count"] == 0
