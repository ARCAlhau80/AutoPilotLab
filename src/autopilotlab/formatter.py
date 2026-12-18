"""Output formatter: log didatico por etapa para CLI."""

from __future__ import annotations

from .schemas import ActionType, ExecutionReport, Plan, StepStatus

_ICONS = {
    StepStatus.SUCCESS: "OK",
    StepStatus.FAILED: "ERRO",
    StepStatus.SKIPPED: "PULADO",
    StepStatus.PLANNED: "PLANEJADO",
}


def format_plan(plan: Plan) -> str:
    lines = [f"Objetivo: {plan.goal}", f"Passos: {len(plan.steps)}"]
    for index, step in enumerate(plan.steps, start=1):
        if step.action == ActionType.DESKTOP_ACTION and step.desktop_action is not None:
            parts = [step.desktop_action.value]
            if step.window_title:
                parts.append(step.window_title)
            if step.control_name:
                parts.append(step.control_name)
            target = " ".join(parts)
        else:
            target = step.path or step.url or step.value or step.message or ""
            if isinstance(target, (dict, list)):
                target = "<dinamico>"
        target_text = f" -> {str(target)[:80]}" if target else ""
        lines.append(f"  {index}. [{step.action.value}] {step.id or ''}{target_text}".rstrip())
    return "\n".join(lines)


def format_report(report: ExecutionReport) -> str:
    mode = " (dry-run)" if report.dry_run else ""
    lines = [
        f"Objetivo: {report.goal or '-'}",
        f"Status: {report.status}{mode}",
    ]
    for step in report.steps:
        icon = _ICONS.get(step.status, step.status.value)
        lines.append(
            f"[{step.index + 1}] {step.action.value} ({step.step_id}): {icon} ({step.duration_ms:.0f} ms)"
        )
        if step.error:
            lines.append(f"    erro: {step.error}")
        elif isinstance(step.result, dict) and step.result:
            keys = ", ".join(sorted(str(key) for key in step.result.keys()))
            lines.append(f"    dados: {keys}")
    lines.append(f"Resumo: {report.summary}")
    return "\n".join(lines)
