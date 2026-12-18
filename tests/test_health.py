from __future__ import annotations

from fastapi.testclient import TestClient

from src.autopilotlab import __version__
from src.autopilotlab.main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "AutoPilotLab"
    assert payload["version"] == __version__


def test_process_requires_instruction_or_plan() -> None:
    response = client.post("/process", json={})
    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"] == "Requisicao invalida."
    assert "input" not in str(payload)
