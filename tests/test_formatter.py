from __future__ import annotations

from src.autopilotlab.formatter import format_plan, format_report
from src.autopilotlab.schemas import ExecutionReport, Plan, StepResult, StepStatus


def test_format_plan_and_report() -> None:
    plan = Plan.model_validate(
        {
            "goal": "Ler arquivo",
            "steps": [{"id": "r", "action": "doc_read", "path": "notas.txt"}],
        }
    )
    plan_output = format_plan(plan)
    assert "Objetivo: Ler arquivo" in plan_output
    assert "doc_read" in plan_output

    report = ExecutionReport(
        status="success",
        dry_run=False,
        goal="Ler arquivo",
        summary="1/1 passo(s) executados com sucesso.",
        steps=[
            StepResult(
                index=0,
                step_id="r",
                action=plan.steps[0].action,
                status=StepStatus.SUCCESS,
                result={"content": "ok"},
                duration_ms=1.2,
            )
        ],
    )
    report_output = format_report(report)
    assert "Status: success" in report_output
    assert "OK" in report_output
    assert "Resumo: 1/1" in report_output
