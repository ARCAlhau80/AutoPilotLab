from __future__ import annotations

import pytest

from src.autopilotlab.config import Settings
from src.autopilotlab.planner import (
    LLMPlanner,
    OpenAICompatibleClient,
    PlannerConfigError,
    PlannerError,
    PlanValidationError,
    extract_json_object,
)
from src.autopilotlab.tools.docs import extract_targets_from_value


class FakeClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.messages: list[dict[str, str]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.messages = messages
        return self.response


def test_planner_parses_fenced_json(tmp_path) -> None:
    response = """```json
    {"goal": "Ler notas", "steps": [{"id": "r", "action": "doc_read", "path": "data/notas.txt"}]}
    ```"""
    client = FakeClient(response)
    planner = LLMPlanner(Settings(workspace_dir=tmp_path), client=client)
    plan = planner.generate_plan("Leia data/notas.txt")
    assert plan.goal == "Ler notas"
    assert plan.steps[0].path == "data/notas.txt"
    assert "Nunca inclua senhas" in client.messages[0]["content"]


def test_planner_rejects_invalid_json_or_schema(tmp_path) -> None:
    planner = LLMPlanner(Settings(workspace_dir=tmp_path), client=FakeClient("nao e json"))
    with pytest.raises(PlanValidationError):
        planner.generate_plan("teste")
    invalid_schema = '{"goal": "x", "steps": [{"action": "doc_read", "path": "../fora.txt"}]}'
    planner = LLMPlanner(Settings(workspace_dir=tmp_path), client=FakeClient(invalid_schema))
    with pytest.raises(PlanValidationError):
        planner.generate_plan("teste")


def test_extract_json_object_plain_and_embedded() -> None:
    assert extract_json_object('{"goal":"g","steps":[]}')["goal"] == "g"
    assert extract_json_object('texto antes {"goal":"g2","steps":[]} texto depois')["goal"] == "g2"
    with pytest.raises(PlanValidationError):
        extract_json_object("[]")


def test_openai_client_validates_base_url() -> None:
    with pytest.raises(PlannerConfigError):
        OpenAICompatibleClient(base_url="file:///etc", api_key=None, model="m")


def test_openai_client_rejects_connection_error(monkeypatch, tmp_path) -> None:
    class BrokenClient:
        def __init__(self, *args, **kwargs):
            raise AssertionError("nao deve conectar de verdade")

    import httpx

    def fake_post(*args, **kwargs):
        raise httpx.ConnectError("falha")

    class FakeHttpxClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, *args, **kwargs):
            return fake_post(*args, **kwargs)

    monkeypatch.setattr("src.autopilotlab.planner.httpx.Client", FakeHttpxClient)
    client = OpenAICompatibleClient(base_url="http://localhost:11434/v1", api_key="segredo-nao-vazar", model="m")
    with pytest.raises(PlannerError) as exc_info:
        client.chat([{"role": "user", "content": "oi"}])
    assert "segredo-nao-vazar" not in str(exc_info.value)


def test_extract_targets_from_value_normalizes_domains() -> None:
    targets = extract_targets_from_value("Veja example.com e https://python.org/docs, tambem arquivo.pdf e a@b.com")
    assert targets == ["https://python.org/docs", "https://example.com"]
    assert extract_targets_from_value(["a.com", "https://a.com"]) == ["https://a.com"]
