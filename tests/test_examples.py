from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.autopilotlab.config import Settings
from src.autopilotlab.executor import Executor
from src.autopilotlab.schemas import Plan

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.json"))


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.name)
def test_example_plans_validate_and_dry_run(example: Path) -> None:
    data = json.loads(example.read_text(encoding="utf-8"))
    plan = Plan.model_validate(data)
    assert plan.steps
    report = Executor(Settings(workspace_dir=ROOT, llm_api_key=None), dry_run=True).execute(plan)
    assert report.status == "dry_run"


def test_sample_data_files_exist() -> None:
    assert (ROOT / "data" / "notas.txt").is_file()
    assert (ROOT / "data" / "links.xlsx").is_file()
    assert (ROOT / "data" / "relatorio.pdf").is_file()
