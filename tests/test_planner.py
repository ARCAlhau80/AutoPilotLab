from __future__ import annotations

import pytest

from src.autopilotlab.config import Settings
from src.autopilotlab.offline_planner import build_training_demo_plan, plan_from_instruction
from src.autopilotlab.planner import (
    LLMPlanner,
    OpenAICompatibleClient,
    PlannerConfigError,
    PlannerError,
    PlannerUnavailableError,
    PlanValidationError,
    extract_json_object,
)
from src.autopilotlab.service import AutoPilotService
from src.autopilotlab.tools.docs import extract_targets_from_value

from conftest import FakePlanner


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


def test_plan_from_instruction_recognizes_didactic_scenarios() -> None:
    txt = plan_from_instruction("Leia data/notas.txt, visite os links na web e salve um resumo em markdown")
    assert txt is not None
    assert [step.id for step in txt.steps] == ["read_links", "fetch_titles", "write_resumo"]
    assert txt.steps[-1].path == "data/resumo.md"

    excel = plan_from_instruction("Leia a planilha Excel data/links.xlsx e pesquise os títulos na web")
    assert excel is not None
    assert [step.id for step in excel.steps] == ["read_links", "fetch_titles", "write_titles"]
    assert excel.steps[-1].path == "data/links.xlsx"

    pdf = plan_from_instruction("Extraia os domínios do PDF e consulte os sites; exporte em CSV")
    assert pdf is not None
    assert [step.id for step in pdf.steps] == ["read_domains", "fetch_titles", "write_csv"]
    assert pdf.steps[-1].path == "data/resultado.csv"

    demo = plan_from_instruction("Quero uma demo de treinamento usando o Notepad")
    assert demo is not None
    assert demo.model_dump(mode="json") == build_training_demo_plan().model_dump(mode="json")

    assert plan_from_instruction("") is None
    assert plan_from_instruction("   ") is None
    assert plan_from_instruction("gere um relatorio executivo estrategico") is None


def test_service_plan_falls_back_to_offline_when_llm_unavailable(tmp_path) -> None:
    settings = Settings(workspace_dir=tmp_path, llm_optional=True)
    planner = FakePlanner(PlannerUnavailableError("ollama fora do ar"))
    service = AutoPilotService(settings, planner=planner)  # type: ignore[arg-type]
    plan = service.plan("Leia data/notas.txt, visite os links na web e salve um resumo em markdown")
    assert plan.steps[0].path == "data/notas.txt"
    assert plan.steps[-1].path == "data/resumo.md"
    assert planner.instructions == ["Leia data/notas.txt, visite os links na web e salve um resumo em markdown"]


def test_service_plan_unknown_instruction_still_requires_llm(tmp_path) -> None:
    settings = Settings(workspace_dir=tmp_path, llm_optional=True)
    planner = FakePlanner(PlannerUnavailableError("ollama fora do ar"))
    service = AutoPilotService(settings, planner=planner)  # type: ignore[arg-type]
    with pytest.raises(PlannerUnavailableError, match="--plan-file"):
        service.plan("gere um resumo executivo estrategico do mercado")


def test_service_plan_respects_llm_optional_false(tmp_path) -> None:
    settings = Settings(workspace_dir=tmp_path, llm_optional=False)
    planner = FakePlanner(PlannerUnavailableError("sem LLM"))
    service = AutoPilotService(settings, planner=planner)  # type: ignore[arg-type]
    with pytest.raises(PlannerUnavailableError):
        service.plan("Leia data/notas.txt, visite os links na web e salve um resumo em markdown")


def test_service_plan_returns_llm_plan_when_available(tmp_path) -> None:
    settings = Settings(workspace_dir=tmp_path)
    expected = build_training_demo_plan()
    planner = FakePlanner(expected)
    service = AutoPilotService(settings, planner=planner)  # type: ignore[arg-type]
    plan = service.plan("qualquer instrucao")
    assert plan.model_dump(mode="json") == expected.model_dump(mode="json")
    assert planner.instructions == ["qualquer instrucao"]
