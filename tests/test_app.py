from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities():
    original_activities = deepcopy(activities)
    yield
    activities.clear()
    activities.update(original_activities)


def test_root_redirects_to_static_index():
    with TestClient(app, follow_redirects=False) as client:
        response = client.get("/")

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data():
    with TestClient(app) as client:
        response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activities


def test_signup_adds_student_to_activity():
    email = "student@mergington.edu"

    with TestClient(app) as client:
        response = client.post(
            "/activities/Basketball Team/signup",
            params={"email": email},
        )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for Basketball Team"
    }
    assert email in activities["Basketball Team"]["participants"]


def test_signup_returns_not_found_for_unknown_activity():
    with TestClient(app) as client:
        response = client.post(
            "/activities/Unknown Club/signup",
            params={"email": "student@mergington.edu"},
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_student():
    email = activities["Chess Club"]["participants"][0]

    with TestClient(app) as client:
        response = client.post(
            "/activities/Chess Club/signup",
            params={"email": email},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_unregister_removes_student_from_activity():
    participants = activities["Basketball Team"]["participants"]
    participants.append("student@mergington.edu")

    with TestClient(app) as client:
        response = client.delete(
            "/activities/Basketball Team/participants",
            params={"email": "student@mergington.edu"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered student@mergington.edu from Basketball Team"
    }
    assert "student@mergington.edu" not in participants


def test_unregister_returns_not_found_for_unknown_activity():
    with TestClient(app) as client:
        response = client.delete(
            "/activities/Unknown Club/participants",
            params={"email": "student@mergington.edu"},
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_unregistered_student():
    with TestClient(app) as client:
        response = client.delete(
            "/activities/Basketball Team/participants",
            params={"email": "student@mergington.edu"},
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student not signed up for this activity"
