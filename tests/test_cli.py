from __future__ import annotations

import json
from pathlib import Path

from src.autopilotlab.cli import main
from src.autopilotlab.schemas import Plan
from src.autopilotlab.tools.docs.excel_adapter import ExcelAdapter


def _write_demo_inputs(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir(exist_ok=True)
    (tmp_path / "data" / "notas.txt").write_text("https://example.com\n", encoding="utf-8")
    ExcelAdapter().write(
        tmp_path / "data" / "links.xlsx",
        display_path="data/links.xlsx",
        mode="overwrite",
        sheet="Links",
        value=[["URLs", "Titulo"], ["https://example.com", ""]],
    )


def _write_plan(path: Path) -> None:
    plan = Plan.model_validate(
        {
            "goal": "Dry run CLI",
            "steps": [
                {"id": "r", "action": "doc_read", "path": "notas.txt"},
                {"action": "doc_write", "path": "saida.md", "mode": "overwrite", "value": "{{r.content}}"},
            ],
        }
    )
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")


def test_cli_execute_dry_run_json(tmp_path: Path, capsys) -> None:
    (tmp_path / "notas.txt").write_text("https://example.com", encoding="utf-8")
    plan_file = tmp_path / "plan.json"
    _write_plan(plan_file)
    code = main(["execute", str(plan_file), "--dry-run", "--workspace", str(tmp_path), "--json"])
    assert code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["status"] == "dry_run"
    assert not (tmp_path / "saida.md").exists()


def test_cli_execute_real_text_flow(tmp_path: Path, capsys) -> None:
    (tmp_path / "notas.txt").write_text("conteudo de teste", encoding="utf-8")
    plan_file = tmp_path / "plan.json"
    _write_plan(plan_file)
    code = main(["execute", str(plan_file), "--workspace", str(tmp_path)])
    assert code == 0
    assert "sucesso" in capsys.readouterr().out
    assert (tmp_path / "saida.md").read_text(encoding="utf-8").strip() == "conteudo de teste"


def test_cli_invalid_plan_returns_error_without_traceback(tmp_path: Path, capsys) -> None:
    plan_file = tmp_path / "bad.json"
    plan_file.write_text("{nao e json", encoding="utf-8")
    code = main(["execute", str(plan_file), "--workspace", str(tmp_path)])
    assert code == 1
    assert "Erro de planejamento" in capsys.readouterr().err


def test_cli_missing_plan_file(tmp_path: Path, capsys) -> None:
    code = main(["execute", str(tmp_path / "ausente.json"), "--workspace", str(tmp_path)])
    assert code == 1
    assert "nao encontrado" in capsys.readouterr().err.lower()


def test_cli_at_shortcut_runs_training_demo_dry_run(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "src" / "autopilotlab").mkdir(parents=True)
    _write_demo_inputs(tmp_path)

    code = main(
        ["@src/autopilotlab\\", "--dry-run", "--json", "--workspace", str(tmp_path)]
    )
    assert code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["status"] == "dry_run"
    assert payload["dry_run"] is True
    assert len(payload["steps"]) == 12
    actions = [step["action"] for step in payload["steps"]]
    assert actions.count("desktop_action") == 4
    assert payload["steps"][-1]["result"]["desktop_action"] == "notify"
    assert not (tmp_path / "demo_output").exists()


def test_cli_agent_subcommand_accepts_relative_target(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "src" / "autopilotlab"
    target.mkdir(parents=True)
    _write_demo_inputs(tmp_path)
    code = main(["agent", "@src/autopilotlab/", "--dry-run", "--json", "--workspace", str(tmp_path)])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "dry_run"
    assert len(payload["steps"]) == 12


def test_cli_agent_missing_target_returns_error(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    code = main(["@nao_existe\\", "--dry-run", "--workspace", str(tmp_path)])
    assert code == 1
    assert "Diretorio alvo nao encontrado" in capsys.readouterr().err


def test_cli_agent_rejects_target_outside_workspace(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    outside = tmp_path.parent / "fora_do_workspace_autopilotlab"
    outside.mkdir(exist_ok=True)
    code = main(["agent", "@../fora_do_workspace_autopilotlab", "--dry-run", "--workspace", str(tmp_path)])
    assert code == 1
    assert "fora do workspace" in capsys.readouterr().err


def test_cli_agent_with_plan_file_executes_real_flow(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "src" / "autopilotlab").mkdir(parents=True)
    (tmp_path / "notas.txt").write_text("conteudo via agent", encoding="utf-8")
    plan_file = tmp_path / "plan.json"
    _write_plan(plan_file)

    code = main(
        [
            "@src/autopilotlab/",
            "--plan-file",
            str(plan_file),
            "--workspace",
            str(tmp_path),
        ]
    )
    assert code == 0
    assert "sucesso" in capsys.readouterr().out
    assert (tmp_path / "saida.md").read_text(encoding="utf-8").strip() == "conteudo via agent"


def test_cli_plan_uses_offline_fallback_when_llm_is_unreachable(
    tmp_path: Path, capsys, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AUTOPILOT_LLM_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("AUTOPILOT_LLM_TIMEOUT", "1")
    monkeypatch.setenv("AUTOPILOT_LLM_OPTIONAL", "true")
    code = main(
        [
            "plan",
            "Leia data/notas.txt, visite os links na web e salve um resumo em markdown",
            "--workspace",
            str(tmp_path),
            "--json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["steps"][0]["path"] == "data/notas.txt"
    assert payload["steps"][-1]["path"] == "data/resumo.md"
