from __future__ import annotations

import json
from pathlib import Path

from src.autopilotlab.cli import main
from src.autopilotlab.schemas import Plan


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
