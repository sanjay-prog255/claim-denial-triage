import pytest

from fastapi.testclient import TestClient

from app.api import app
from app.schemas import TriageResult


@pytest.fixture
def client():

    return TestClient(app)


@pytest.fixture
def mock_result():

    return TriageResult(
        line_id="TEST-001",
        action="APPEAL",
        deadline="2026-11-30",
        status="READY",
        reason="Appeal with supporting documentation.",
        citations=[
            "kb/test_policy.md#appeal"
        ]
    )


def test_root_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200


def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200


def test_valid_triage(
    client,
    monkeypatch,
    mock_result
):

    monkeypatch.setattr(
        "app.api.triage_claim",
        lambda line_id: mock_result
    )

    response = client.post(
        "/triage",
        json={
            "line_id": "TEST-001"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["line_id"] == "TEST-001"
    assert data["action"] == "APPEAL"
    assert data["status"] == "READY"
    assert data["deadline"] == "2026-11-30"
    assert len(data["citations"]) == 1


def test_missing_line_id(client):

    response = client.post(
        "/triage",
        json={}
    )

    assert response.status_code == 422


def test_empty_line_id(client):

    response = client.post(
        "/triage",
        json={
            "line_id": ""
        }
    )

    assert response.status_code == 422


def test_whitespace_line_id(client):

    response = client.post(
        "/triage",
        json={
            "line_id": "   "
        }
    )

    assert response.status_code == 422


def test_invalid_line_id_type(client):

    response = client.post(
        "/triage",
        json={
            "line_id": 12345
        }
    )

    assert response.status_code == 422


def test_extra_request_fields(client):

    response = client.post(
        "/triage",
        json={
            "line_id": "TEST-001",
            "status": "APPROVED"
        }
    )

    assert response.status_code == 422


def test_unknown_claim(client, monkeypatch):

    result = TriageResult(
        line_id="UNKNOWN",
        action=None,
        deadline=None,
        status="NEEDS_REVIEW",
        reason="Claim line not found.",
        citations=[]
    )

    monkeypatch.setattr(
        "app.api.triage_claim",
        lambda line_id: result
    )

    response = client.post(
        "/triage",
        json={
            "line_id": "UNKNOWN"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "NEEDS_REVIEW"
    assert data["action"] is None
    assert data["deadline"] is None


def test_writeoff_pending_approval(client, monkeypatch):

    result = TriageResult(
        line_id="TEST-002",
        action="WRITE_OFF_REQUEST",
        deadline=None,
        status="PENDING_APPROVAL",
        reason="Manager approval is required.",
        citations=[
            "kb/test_policy.md#writeoff"
        ]
    )

    monkeypatch.setattr(
        "app.api.triage_claim",
        lambda line_id: result
    )

    response = client.post(
        "/triage",
        json={
            "line_id": "TEST-002"
        }
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "PENDING_APPROVAL"
    )


def test_internal_error_is_sanitized(client, monkeypatch):

    def failing_agent(line_id):

        raise RuntimeError(
            "PRIVATE_INTERNAL_ERROR"
        )

    monkeypatch.setattr(
        "app.api.triage_claim",
        failing_agent
    )

    response = client.post(
        "/triage",
        json={
            "line_id": "TEST-001"
        }
    )

    assert response.status_code == 500

    assert "PRIVATE_INTERNAL_ERROR" not in response.text


def test_response_schema(
    client,
    monkeypatch,
    mock_result
):

    monkeypatch.setattr(
        "app.api.triage_claim",
        lambda line_id: mock_result
    )

    response = client.post(
        "/triage",
        json={
            "line_id": "TEST-001"
        }
    )

    assert response.status_code == 200

    expected_fields = {
        "line_id",
        "action",
        "deadline",
        "status",
        "reason",
        "citations"
    }

    assert set(response.json().keys()) == expected_fields

