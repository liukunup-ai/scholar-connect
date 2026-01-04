import uuid
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import settings
from app.model.task import Task
from app.model.paper_task import PaperTask

def test_create_paper_task(
    client: TestClient, superuser_token_headers: dict[str, str], session: Session
) -> None:
    data = {
        "name": "Test Paper Task",
        "description": "Test Description",
        "cron_schedule": "0 12 * * *",
        "subject_category": "cs.AI",
        "max_results": 50,
        "is_active": True,
        "begin_date": "2023-01-01T00:00:00",
        "end_date": "2023-01-02T00:00:00"
    }
    response = client.post(
        f"{settings.API_V1_STR}/paper-tasks/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["subject_category"] == data["subject_category"]
    assert "id" in content
    
    # Verify that a corresponding generic Task was created
    paper_task_id = uuid.UUID(content["id"])
    paper_task = session.get(PaperTask, paper_task_id)
    assert paper_task is not None
    assert paper_task.task_id is not None
    
    generic_task = session.get(Task, paper_task.task_id)
    assert generic_task is not None
    assert generic_task.name == data["name"]
    assert generic_task.crontab_minute == "0"
    assert generic_task.crontab_hour == "12"
    assert generic_task.crontab_day_of_month == "*"
    assert generic_task.crontab_month_of_year == "*"
    assert generic_task.crontab_day_of_week == "*"
    assert generic_task.celery_task_name == "fetch_arxiv_papers"
    
    import json
    kwargs = json.loads(generic_task.celery_task_kwargs)
    assert kwargs["subject_category"] == data["subject_category"]
    assert kwargs["max_results"] == data["max_results"]
    assert kwargs["begin_date"] == "20230101"
    assert kwargs["end_date"] == "20230102"

def test_read_paper_task(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {
        "name": "Test Read Paper Task",
        "subject_category": "cs.CV",
        "cron_schedule": "0 0 * * *"
    }
    response = client.post(
        f"{settings.API_V1_STR}/paper-tasks/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    paper_task_id = response.json()["id"]

    response = client.get(
        f"{settings.API_V1_STR}/paper-tasks/{paper_task_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["subject_category"] == data["subject_category"]
    assert content["id"] == paper_task_id
