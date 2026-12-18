from __future__ import annotations

from pathlib import Path

import pytest

from src.autopilotlab.config import Settings
from src.autopilotlab.executor import Executor
from src.autopilotlab.schemas import Plan, PlanStep
from src.autopilotlab.tools.web_tool import WebSecurityError, validate_url

from conftest import FakeDesktopTool, FakeWebTool


def _settings(tmp_path: Path) -> Settings:
    return Settings(workspace_dir=tmp_path, llm_api_key=None)


def test_text_web_markdown_flow_with_binding(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "notas.txt").write_text("https://example.com\nhttps://python.org\n", encoding="utf-8")
    web = FakeWebTool({"https://example.com": "Example", "https://python.org": "Python"})
    plan = Plan.model_validate(
        {
            "goal": "Salvar titulos em markdown",
            "steps": [
                {"id": "read", "action": "doc_read", "path": "data/notas.txt"},
                {"id": "fetch", "action": "web_extract", "url": "{{read.targets}}", "extract": "title"},
                {"id": "write", "action": "doc_write", "path": "data/resumo.md", "mode": "overwrite", "value": "{{fetch.results}}"},
            ],
        }
    )
    report = Executor(_settings(tmp_path), web_tool=web).execute(plan)
    assert report.status == "success"
    assert [step.status.value for step in report.steps] == ["success", "success", "success"]
    assert web.calls == ["https://example.com", "https://python.org"]
    content = (tmp_path / "data" / "resumo.md").read_text(encoding="utf-8")
    assert "- [Example](https://example.com)" in content
    assert "- [Python](https://python.org)" in content
    assert str(tmp_path) not in report.model_dump_json()


def test_excel_web_excel_flow(tmp_path: Path) -> None:
    from src.autopilotlab.tools.docs.excel_adapter import ExcelAdapter

    (tmp_path / "data").mkdir()
    path = tmp_path / "data" / "links.xlsx"
    ExcelAdapter().write(
        path,
        display_path="data/links.xlsx",
        mode="overwrite",
        sheet="Links",
        value=[["URLs", "Titulo"], ["https://example.com", ""], ["https://python.org", ""]],
    )
    web = FakeWebTool({"https://example.com": "Example Domain", "https://python.org": "Welcome to Python"})
    plan = Plan.model_validate(
        {
            "goal": "Preencher titulos na coluna B",
            "steps": [
                {"id": "read", "action": "doc_read", "path": "data/links.xlsx", "sheet": "Links", "column": "A", "start_row": 2},
                {"id": "fetch", "action": "web_extract", "url": "{{read.targets}}", "extract": "title"},
                {
                    "id": "write",
                    "action": "doc_write",
                    "path": "data/links.xlsx",
                    "mode": "column_update",
                    "sheet": "Links",
                    "column": "B",
                    "start_row": 2,
                    "value": "{{fetch.values}}",
                },
            ],
        }
    )
    report = Executor(_settings(tmp_path), web_tool=web).execute(plan)
    assert report.status == "success"
    result = ExcelAdapter().read(path, display_path="links.xlsx", sheet="Links", column="B", start_row=2)
    assert result.values == ["Example Domain", "Welcome to Python"]


def test_csv_and_json_writes_from_web_batch(tmp_path: Path) -> None:
    (tmp_path / "links.json").write_text('["example.com", "https://python.org"]', encoding="utf-8")
    web = FakeWebTool({"https://example.com": "Example", "https://python.org": "Python"})
    plan = Plan.model_validate(
        {
            "goal": "Exportar CSV e JSON",
            "steps": [
                {"id": "read", "action": "doc_read", "path": "links.json"},
                {"id": "fetch", "action": "web_extract", "url": "{{read.targets}}"},
                {"action": "doc_write", "path": "out/resultado.csv", "mode": "overwrite", "value": "{{fetch.results}}"},
                {"action": "doc_write", "path": "out/resultado.json", "mode": "overwrite", "value": "{{fetch}}"},
            ],
        }
    )
    report = Executor(_settings(tmp_path), web_tool=web).execute(plan)
    assert report.status == "success"
    csv_text = (tmp_path / "out" / "resultado.csv").read_text(encoding="utf-8")
    assert "https://example.com,Example" in csv_text
    assert "https://python.org,Python" in csv_text
    json_text = (tmp_path / "out" / "resultado.json").read_text(encoding="utf-8")
    assert '"count": 2' in json_text


def test_dry_run_does_not_write_or_call_tools(tmp_path: Path) -> None:
    (tmp_path / "notas.txt").write_text("https://example.com", encoding="utf-8")
    web = FakeWebTool()
    desktop = FakeDesktopTool()
    plan = Plan.model_validate(
        {
            "goal": "Dry run",
            "steps": [
                {"action": "doc_read", "path": "notas.txt"},
                {"action": "doc_write", "path": "novo.md", "mode": "overwrite", "value": "x"},
                {"action": "desktop_notify_or_open", "message": "pronto"},
            ],
        }
    )
    report = Executor(_settings(tmp_path), web_tool=web, desktop_tool=desktop, dry_run=True).execute(plan)
    assert report.status == "dry_run"
    assert all(step.status.value == "planned" for step in report.steps)
    assert not (tmp_path / "novo.md").exists()
    assert web.calls == []
    assert desktop.opened == []


def test_dry_run_rejects_pdf_write(tmp_path: Path) -> None:
    (tmp_path / "relatorio.pdf").write_bytes(b"%PDF-1.4\n")
    plan = Plan.model_validate(
        {"goal": "Erro", "steps": [{"action": "doc_write", "path": "relatorio.pdf", "mode": "overwrite", "value": "x"}]}
    )
    report = Executor(_settings(tmp_path), dry_run=True).execute(plan)
    assert report.status == "failed"
    assert ".md" in (report.steps[0].error or "")


def test_execution_error_stops_and_hides_absolute_path(tmp_path: Path) -> None:
    plan = Plan.model_validate(
        {
            "goal": "Falha",
            "steps": [
                {"id": "r", "action": "doc_read", "path": "nao_existe.txt"},
                {"action": "doc_write", "path": "saida.txt", "mode": "overwrite", "value": "x"},
            ],
        }
    )
    report = Executor(_settings(tmp_path)).execute(plan)
    assert report.status == "failed"
    assert report.steps[0].status.value == "failed"
    assert report.steps[1].status.value == "skipped"
    assert str(tmp_path) not in (report.steps[0].error or "")
    assert not (tmp_path / "saida.txt").exists()


def test_desktop_actions_are_dispatched(tmp_path: Path) -> None:
    (tmp_path / "saida.md").write_text("ok", encoding="utf-8")
    desktop = FakeDesktopTool()
    plan = Plan.model_validate(
        {
            "goal": "Desktop",
            "steps": [
                {"action": "desktop_notify_or_open", "path": "saida.md", "message": "Concluido"},
                {"action": "desktop_copy_paste_demo", "value": "texto demo", "pause": 0.1},
            ],
        }
    )
    report = Executor(_settings(tmp_path), desktop_tool=desktop).execute(plan)
    assert report.status == "success"
    assert desktop.opened[0]["display_path"] == "saida.md"
    assert desktop.opened[0]["message"] == "Concluido"
    assert desktop.typed[0]["text"] == "texto demo"


def test_single_web_extract_value_binding(tmp_path: Path) -> None:
    web = FakeWebTool({"https://example.com": "Example"})
    plan = Plan.model_validate(
        {
            "goal": "Titulo unico",
            "steps": [
                {"id": "w", "action": "web_extract", "url": "https://example.com"},
                {"action": "doc_write", "path": "titulo.txt", "mode": "overwrite", "value": "Titulo: {{w.value}}"},
            ],
        }
    )
    report = Executor(_settings(tmp_path), web_tool=web).execute(plan)
    assert report.status == "success"
    assert (tmp_path / "titulo.txt").read_text(encoding="utf-8").strip() == "Titulo: Example"


def test_unknown_binding_fails_cleanly(tmp_path: Path) -> None:
    plan = Plan.model_validate(
        {
            "goal": "Binding invalido",
            "steps": [{"action": "doc_write", "path": "x.txt", "mode": "overwrite", "value": "{{nao_existe.valor}}"}],
        }
    )
    report = Executor(_settings(tmp_path)).execute(plan)
    assert report.status == "failed"
    assert "step inexistente" in (report.steps[0].error or "").lower()


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/arquivo",
        "https://user:senha@example.com",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://169.254.169.254/latest/meta-data",
        "http://192.168.0.10/admin",
    ],
)
def test_web_url_validation_blocks_unsafe(url: str) -> None:
    with pytest.raises(WebSecurityError):
        validate_url(url)


def test_web_url_validation_allows_public_with_override() -> None:
    assert validate_url("example.com", allow_private=True) == "https://example.com"
    assert validate_url("https://example.com/a#frag", allow_private=True) == "https://example.com/a"
