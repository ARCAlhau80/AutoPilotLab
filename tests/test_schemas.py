from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.autopilotlab.schemas import (
    ActionType,
    DesktopAction,
    DocWriteMode,
    ExtractField,
    Plan,
    PlanStep,
)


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


def test_desktop_action_schema_accepts_all_subactions() -> None:
    notify = PlanStep.model_validate(
        {"action": "desktop_action", "desktop_action": "notify", "value": "Concluido!"}
    )
    assert notify.action == ActionType.DESKTOP_ACTION
    assert notify.desktop_action == DesktopAction.NOTIFY
    assert notify.allow_fallback is None
    assert notify.pause is None

    notify_alias = PlanStep.model_validate(
        {"action": "desktop_action", "desktop_action": "notify", "message": "fim"}
    )
    assert notify_alias.value is None
    assert notify_alias.message == "fim"

    opened = PlanStep.model_validate(
        {
            "action": "desktop_action",
            "desktop_action": "open_app",
            "value": "notepad.exe",
            "path": "demo_output/resumo.md",
            "window_title": " .*(Notepad|Bloco de Notas).* ",
            "allow_fallback": False,
        }
    )
    assert opened.window_title == ".*(Notepad|Bloco de Notas).*"
    assert opened.path == "demo_output/resumo.md"
    assert opened.allow_fallback is False
    assert isinstance(opened.desktop_action, DesktopAction)

    clicked = PlanStep.model_validate(
        {
            "action": "desktop_action",
            "desktop_action": "click_control",
            "window_title": ".*Notepad.*",
            "automation_id": "btnSave",
            "pause": 0.1,
            "clear": True,
        }
    )
    assert clicked.control_name is None
    assert clicked.automation_id == "btnSave"
    assert clicked.pause == 0.1
    assert clicked.clear is True

    typed = PlanStep.model_validate(
        {
            "action": "desktop_action",
            "desktop_action": "type_text",
            "window_title": ".*Notepad.*",
            "control_name": "Text editor",
            "value": "{{read.value}}",
        }
    )
    assert typed.value == "{{read.value}}"
    assert typed.control_name == "Text editor"

    read = PlanStep.model_validate(
        {"action": "desktop_action", "desktop_action": "read_control", "window_title": ".*Notepad.*"}
    )
    assert read.desktop_action == DesktopAction.READ_CONTROL


def test_desktop_action_schema_requires_fields_per_subaction() -> None:
    with pytest.raises(ValidationError):
        PlanStep.model_validate({"action": "desktop_action", "value": "sem subacao"})
    with pytest.raises(ValidationError):
        PlanStep.model_validate({"action": "desktop_action", "desktop_action": "voar", "value": "x"})
    with pytest.raises(ValidationError):
        PlanStep.model_validate({"action": "desktop_action", "desktop_action": "open_app"})
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "click_control", "control_name": "Salvar"}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "click_control", "window_title": ".*App.*"}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "type_text", "value": "abc"}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "type_text", "window_title": ".*App.*"}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate({"action": "desktop_action", "desktop_action": "read_control"})
    with pytest.raises(ValidationError):
        PlanStep.model_validate({"action": "desktop_action", "desktop_action": "notify"})


def test_desktop_action_schema_rejects_bad_window_title_and_bounds() -> None:
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "read_control", "window_title": "   "}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {"action": "desktop_action", "desktop_action": "read_control", "window_title": "[invalido"}
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {
                "action": "desktop_action",
                "desktop_action": "type_text",
                "window_title": ".*App.*",
                "value": "abc",
                "pause": 9,
            }
        )
    with pytest.raises(ValidationError):
        PlanStep.model_validate(
            {
                "action": "desktop_action",
                "desktop_action": "notify",
                "value": "ok",
                "api_key": "nao-pode",
            }
        )
