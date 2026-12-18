from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.autopilotlab.config import Settings
from src.autopilotlab.main import create_app
from src.autopilotlab.planner import PlanValidationError
from src.autopilotlab.schemas import Plan
from src.autopilotlab.service import AutoPilotService

from conftest import FakeDesktopTool, FakePlanner, FakeWebTool


def _client(tmp_path: Path, *, plan: Plan | Exception | None = None, web=None, desktop=None) -> TestClient:
    settings = Settings(workspace_dir=tmp_path, llm_api_key=None)
    service = AutoPilotService(
        settings,
        planner=FakePlanner(plan),  # type: ignore[arg-type]
        web_tool=web or FakeWebTool(),
        desktop_tool=desktop or FakeDesktopTool(),
    )
    app = create_app(settings, service=service)
    return TestClient(app)


def _sample_plan() -> Plan:
    return Plan.model_validate(
        {
            "goal": "Gerar resumo",
            "steps": [
                {"id": "read", "action": "doc_read", "path": "notas.txt"},
                {"id": "fetch", "action": "web_extract", "url": "{{read.targets}}"},
                {"id": "write", "action": "doc_write", "path": "resumo.md", "mode": "overwrite", "value": "{{fetch.results}}"},
            ],
        }
    )


def test_plan_endpoint(tmp_path: Path) -> None:
    client = _client(tmp_path, plan=_sample_plan())
    response = client.post("/plan", json={"instruction": "Leia notas e resuma"})
    assert response.status_code == 200
    assert response.json()["goal"] == "Gerar resumo"


def test_plan_endpoint_validation_and_planner_errors(tmp_path: Path) -> None:
    client = _client(tmp_path, plan=PlanValidationError("plano invalido"))
    assert client.post("/plan", json={"instruction": ""}).status_code == 422
    response = client.post("/plan", json={"instruction": "teste"})
    assert response.status_code == 422
    assert response.json()["detail"] == "plano invalido"


def test_execute_endpoint_with_plan_dry_run(tmp_path: Path) -> None:
    (tmp_path / "notas.txt").write_text("https://example.com", encoding="utf-8")
    client = _client(tmp_path)
    response = client.post("/execute", json={"plan": _sample_plan().model_dump(mode="json"), "dry_run": True})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "dry_run"
    assert data["dry_run"] is True
    assert not (tmp_path / "resumo.md").exists()


def test_execute_endpoint_with_instruction_and_process_alias(tmp_path: Path) -> None:
    (tmp_path / "notas.txt").write_text("https://example.com\n", encoding="utf-8")
    web = FakeWebTool({"https://example.com": "Example"})
    client = _client(tmp_path, plan=_sample_plan(), web=web)
    response = client.post("/process", json={"instruction": "Leia notas e resuma"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "- [Example](https://example.com)" in (tmp_path / "resumo.md").read_text(encoding="utf-8")


def test_execute_requires_instruction_or_plan(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/execute", json={}).status_code == 422


def test_unhandled_error_returns_generic_message_without_leaks(tmp_path: Path) -> None:
    class BrokenService:
        settings = Settings(workspace_dir=tmp_path)

        def plan(self, instruction: str):
            raise RuntimeError("falha em " + "C:" + "\\" + "Users" + "\\alguem\\segredo token=abc123")

        def execute(self, plan, *, dry_run: bool = False):
            raise RuntimeError("nao usado")

    app = create_app(Settings(workspace_dir=tmp_path), service=BrokenService())  # type: ignore[arg-type]
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/plan", json={"instruction": "oi"})
    assert response.status_code == 500
    assert response.json()["detail"] == "Erro interno ao processar a solicitacao."
    assert "alguem" not in response.text
    assert "abc123" not in response.text
