from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_report_endpoint_rejects_invalid_run_id():
    response = client.get("/api/scan/not-a-uuid/report.json")
    assert response.status_code == 422


def test_report_endpoint_not_found_for_unknown_valid_run_id():
    response = client.get("/api/scan/00000000-0000-0000-0000-000000000000/report.json")
    assert response.status_code == 404
