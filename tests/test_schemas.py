from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.autopilotlab.schemas import ActionType, DocWriteMode, ExtractField, Plan, PlanStep


def test_plan_valid_doc_flow() -> None:
    plan = Plan.model_validate(
        {
            "goal": "Ler notas, visitar links e salvar markdown",
            "steps": [
                {"id": "read", "action": "doc_read", "path": "data/notas.txt"},
                {"id": "fetch", "action": "web_extract", "url": "{{read.targets}}", "extract": "title"},
                {"id": "write", "action": "doc_write", "path": "data/resumo.md", "mode": "overwrite", "value": "{{fetch.results}}"},
            ],
        }
    )
    assert len(plan.steps) == 3
    assert plan.steps[1].extract == ExtractField.TITLE
    assert plan.steps[2].mode == DocWriteMode.OVERWRITE


def test_plan_rejects_extra_fields_and_unknown_action() -> None:
    with pytest.raises(ValidationError):
        Plan.model_validate({"goal": "g", "steps": [{"action": "doc_read", "path": "a.txt", "api_key": "x"}]})
    with pytest.raises(ValidationError):
        Plan.model_validate({"goal": "g", "steps": [{"action": "shell_exec", "path": "a.txt"}]})


@pytest.mark.parametrize("path", ["C:" + "\\" + "Users" + "\\alguem\\a.txt", "/etc/passwd", "../fora.txt", "data/../../fora.txt"])
def test_plan_rejects_unsafe_paths(path: str) -> None:
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_READ, path=path)


def test_plan_rejects_absolute_and_parent_path() -> None:
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_READ, path="..")
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_WRITE, path="data/x.txt", mode="overwrite", value="ok", extra="x")  # type: ignore[call-arg]


def test_plan_defaults_and_requires_fields() -> None:
    write = PlanStep(action=ActionType.DOC_WRITE, path="data/x.txt", value="ok")
    assert write.mode == DocWriteMode.OVERWRITE
    read = PlanStep(action=ActionType.WEB_EXTRACT, url="example.com")
    assert read.extract == ExtractField.TITLE
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_READ)
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_WRITE, path="data/x.txt", mode="column_update", value="x")
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.WEB_EXTRACT, url="javascript:alert(1)")
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DESKTOP_NOTIFY_OR_OPEN)


def test_plan_rejects_duplicate_ids_and_invalid_regex() -> None:
    with pytest.raises(ValidationError):
        Plan.model_validate(
            {
                "goal": "g",
                "steps": [
                    {"id": "a", "action": "doc_read", "path": "a.txt"},
                    {"id": "a", "action": "doc_read", "path": "b.txt"},
                ],
            }
        )
    with pytest.raises(ValidationError):
        PlanStep(action=ActionType.DOC_READ, path="a.txt", pattern="[")
