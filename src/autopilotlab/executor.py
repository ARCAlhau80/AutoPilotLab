"""Executor: despacha passos do plano para adapters de documento, web e desktop."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from .config import Settings
from .logging_config import configure_logging, get_logger
from .paths import resolve_workspace_path, safe_error_message
from .schemas import (
    ActionType,
    DesktopAction,
    DocWriteMode,
    ExecutionReport,
    ExtractField,
    Plan,
    PlanStep,
    StepResult,
    StepStatus,
)
from .tools.desktop_tool import DesktopTool
from .tools.docs import (
    DocumentAdapterError,
    DocumentRegistry,
    ReadOnlyDocumentError,
    default_registry,
)
from .tools.web_tool import ToolUnavailableError, WebTool, validate_url

_FULL_BINDING_RE = re.compile(r"^\s*\{\{\s*([A-Za-z][A-Za-z0-9_-]*)(?:\.([A-Za-z0-9_.\-]+))?\s*\}\}\s*$")
_ANY_BINDING_RE = re.compile(r"\{\{\s*([A-Za-z][A-Za-z0-9_-]*)(?:\.([A-Za-z0-9_.\-]+))?\s*\}\}")


class ExecutorError(Exception):
    """Erro de execucao de passo/binding."""


class Executor:
    """Executa um Plan de forma sequencial com validacao de caminhos e bindings."""

    def __init__(
        self,
        settings: Settings,
        *,
        registry: DocumentRegistry | None = None,
        web_tool: WebTool | None = None,
        desktop_tool: DesktopTool | None = None,
        dry_run: bool = False,
    ) -> None:
        self.settings = settings
        self.workspace = settings.workspace_dir
        self.registry = registry or default_registry
        self.web_tool = web_tool or WebTool(
            default_headless=settings.headless,
            timeout_ms=settings.web_timeout_ms,
            allow_private_urls=settings.allow_private_urls,
        )
        self.desktop_tool = desktop_tool or DesktopTool(
            default_pause=settings.desktop_pause,
            allow_fallback=settings.desktop_allow_fallback,
        )
        self.dry_run = dry_run
        self.logger = get_logger("autopilotlab.executor")

    def execute(self, plan: Plan) -> ExecutionReport:
        configure_logging(self.settings.log_level, workspace=self.workspace)
        steps = plan.steps
        step_ids = self._assign_ids(steps)
        results: list[StepResult] = []
        context: dict[str, Any] = {}
        failed = False

        for index, (step, step_id) in enumerate(zip(steps, step_ids)):
            if failed:
                results.append(
                    StepResult(
                        index=index,
                        step_id=step_id,
                        action=step.action,
                        status=StepStatus.SKIPPED,
                    )
                )
                continue
            started = time.perf_counter()
            try:
                if self.dry_run:
                    result = self._validate_static(step)
                    status = StepStatus.PLANNED
                else:
                    result = self._execute_step(step, context)
                    status = StepStatus.SUCCESS
                    context[step_id] = result
                duration = round((time.perf_counter() - started) * 1000, 2)
                results.append(
                    StepResult(
                        index=index,
                        step_id=step_id,
                        action=step.action,
                        status=status,
                        result=result,
                        duration_ms=duration,
                    )
                )
                self.logger.info(
                    "step_executed",
                    extra={
                        "event": "step_executed",
                        "step_id": step_id,
                        "action": step.action.value,
                        "status": status.value,
                        "duration_ms": duration,
                    },
                )
            except Exception as exc:  # noqa: BLE001 - fronteira de seguranca da execucao
                failed = True
                duration = round((time.perf_counter() - started) * 1000, 2)
                message = safe_error_message(exc, self.workspace)
                results.append(
                    StepResult(
                        index=index,
                        step_id=step_id,
                        action=step.action,
                        status=StepStatus.FAILED,
                        error=message,
                        duration_ms=duration,
                    )
                )
                self.logger.error(
                    "step_failed",
                    extra={
                        "event": "step_failed",
                        "step_id": step_id,
                        "action": step.action.value,
                        "status": StepStatus.FAILED.value,
                        "error_type": type(exc).__name__,
                        "duration_ms": duration,
                    },
                )

        if self.dry_run:
            report_status = "failed" if failed else "dry_run"
            summary = (
                f"Dry-run falhou: {sum(1 for item in results if item.status == StepStatus.FAILED)} de {len(steps)} passo(s)."
                if failed
                else f"Dry-run validado: {len(steps)} passo(s) prontos para execucao."
            )
        else:
            report_status = "failed" if failed else "success"
            succeeded = sum(1 for item in results if item.status == StepStatus.SUCCESS)
            summary = (
                f"Execucao falhou apos {succeeded} de {len(steps)} passo(s)."
                if failed
                else f"{succeeded}/{len(steps)} passo(s) executados com sucesso."
            )

        return ExecutionReport(
            status=report_status,  # type: ignore[arg-type]
            dry_run=self.dry_run,
            goal=plan.goal,
            steps=results,
            summary=summary,
        )

    @staticmethod
    def _assign_ids(steps: list[PlanStep]) -> list[str]:
        reserved = {step.id for step in steps if step.id}
        used: set[str] = set()
        ids: list[str] = []
        for index, step in enumerate(steps):
            if step.id:
                step_id = step.id
                if step_id in used:
                    step_id = f"{step_id}_{index + 1}"
            else:
                base = f"s{index + 1}"
                step_id = base
                suffix = 2
                while step_id in reserved or step_id in used:
                    step_id = f"{base}_{suffix}"
                    suffix += 1
            used.add(step_id)
            ids.append(step_id)
        return ids

    def _validate_static(self, step: PlanStep) -> dict[str, Any]:
        if step.action in (ActionType.DOC_READ, ActionType.DOC_WRITE):
            must_exist = step.action == ActionType.DOC_READ
            resolved = resolve_workspace_path(self.workspace, step.path or "", must_exist=must_exist)
            adapter = self.registry.for_path(resolved)
            if step.action == ActionType.DOC_WRITE and not adapter.supports_write:
                raise ReadOnlyDocumentError(
                    "Formato somente leitura. Salve o resultado em .md, .txt, .csv, .json ou .xlsx."
                )
            return {
                "dry_run": True,
                "action": step.action.value,
                "path": resolved.relative_to(self.workspace).as_posix(),
                "format": adapter.name,
            }
        if step.action == ActionType.WEB_EXTRACT:
            url = step.url or ""
            if "{{" in url:
                return {"dry_run": True, "action": step.action.value, "url": url, "note": "URL dinamica (binding)"}
            safe_url = validate_url(url, allow_private=self.settings.allow_private_urls)
            return {
                "dry_run": True,
                "action": step.action.value,
                "url": safe_url,
                "extract": (step.extract or ExtractField.TITLE).value,
            }
        if step.action == ActionType.DESKTOP_NOTIFY_OR_OPEN:
            payload: dict[str, Any] = {"dry_run": True, "action": step.action.value}
            if step.path:
                resolved = resolve_workspace_path(self.workspace, step.path, must_exist=False)
                payload["path"] = resolved.relative_to(self.workspace).as_posix()
            if step.message:
                payload["message"] = step.message
            return payload
        if step.action == ActionType.DESKTOP_COPY_PASTE_DEMO:
            return {
                "dry_run": True,
                "action": step.action.value,
                "chars": len(str(step.value if step.value is not None else step.message or "AutoPilotLab")),
                "pause": step.pause if step.pause is not None else self.settings.desktop_pause,
            }
        if step.action == ActionType.DESKTOP_ACTION:
            payload = {
                "dry_run": True,
                "action": step.action.value,
                "desktop_action": (step.desktop_action or DesktopAction.NOTIFY).value,
                "allow_fallback": (
                    self.settings.desktop_allow_fallback
                    if step.allow_fallback is None
                    else bool(step.allow_fallback)
                ),
            }
            if step.window_title:
                payload["window_title"] = step.window_title
            if step.control_name:
                payload["control_name"] = step.control_name
            if step.automation_id:
                payload["automation_id"] = step.automation_id
            if step.value is not None:
                payload["has_value"] = True
            if step.path:
                resolved = resolve_workspace_path(self.workspace, step.path, must_exist=False)
                payload["path"] = resolved.relative_to(self.workspace).as_posix()
            return payload
        raise ExecutorError("Acao nao suportada.")

    def _execute_step(self, step: PlanStep, context: dict[str, Any]) -> Any:
        if step.action == ActionType.DOC_READ:
            return self._execute_doc_read(step)
        if step.action == ActionType.WEB_EXTRACT:
            return self._execute_web_extract(step, context)
        if step.action == ActionType.DOC_WRITE:
            return self._execute_doc_write(step, context)
        if step.action == ActionType.DESKTOP_NOTIFY_OR_OPEN:
            return self._execute_desktop(step, context)
        if step.action == ActionType.DESKTOP_COPY_PASTE_DEMO:
            return self._execute_copy_paste(step, context)
        if step.action == ActionType.DESKTOP_ACTION:
            return self._execute_desktop_action(step, context)
        raise ExecutorError("Acao nao suportada.")

    def _execute_doc_read(self, step: PlanStep) -> dict[str, Any]:
        resolved = resolve_workspace_path(self.workspace, step.path or "", must_exist=True)
        adapter = self.registry.for_path(resolved)
        result = adapter.read(
            resolved,
            display_path=resolved.relative_to(self.workspace).as_posix(),
            sheet=step.sheet,
            column=step.column,
            start_row=step.start_row,
            pattern=step.pattern,
            section=step.section,
            max_chars=self.settings.max_read_chars,
        )
        return result.to_dict()

    def _execute_web_extract(self, step: PlanStep, context: dict[str, Any]) -> dict[str, Any]:
        resolved_url = self._resolve_bindings(step.url or "", context)
        extract = (step.extract or ExtractField.TITLE).value
        common = {
            "extract": extract,
            "css_selector": step.css_selector,
            "headless": step.headless,
            "timeout_ms": step.timeout_ms,
        }
        if isinstance(resolved_url, (list, tuple)):
            urls: list[str] = []
            for item in resolved_url:
                if not isinstance(item, str) or not item.strip():
                    raise ExecutorError("Lista de URLs contem item invalido.")
                urls.append(item.strip())
            results = [self.web_tool.extract(url, **common) for url in urls]
            normalized = [{"url": item.get("url", url), "value": item.get("value")} for item, url in zip(results, urls)]
            return {
                "urls": [item["url"] for item in normalized],
                "results": normalized,
                "values": [item["value"] for item in normalized],
                "count": len(normalized),
                "extract": extract,
            }
        if not isinstance(resolved_url, str) or not resolved_url.strip():
            raise ExecutorError("URL resolvida invalida.")
        return self.web_tool.extract(resolved_url.strip(), **common)

    def _execute_doc_write(self, step: PlanStep, context: dict[str, Any]) -> dict[str, Any]:
        resolved = resolve_workspace_path(self.workspace, step.path or "")
        adapter = self.registry.for_path(resolved)
        if not adapter.supports_write:
            raise ReadOnlyDocumentError(
                "PDF e somente leitura. Salve o resultado em .md, .txt, .csv, .json ou .xlsx."
            )
        mode = (step.mode or DocWriteMode.OVERWRITE).value
        value = self._resolve_bindings(step.value, context)
        return adapter.write(
            resolved,
            display_path=resolved.relative_to(self.workspace).as_posix(),
            mode=mode,
            value=value,
            sheet=step.sheet,
            column=step.column,
            row=step.row,
            start_row=step.start_row,
        )

    def _execute_desktop(self, step: PlanStep, context: dict[str, Any]) -> dict[str, Any]:
        resolved: Path | None = None
        display_path: str | None = None
        if step.path:
            resolved = resolve_workspace_path(self.workspace, step.path, must_exist=True)
            display_path = resolved.relative_to(self.workspace).as_posix()
        message = self._resolve_bindings(step.message, context) if step.message else None
        if message is not None and not isinstance(message, str):
            message = str(message)
        return self.desktop_tool.notify_or_open(path=resolved, display_path=display_path, message=message)

    def _execute_copy_paste(self, step: PlanStep, context: dict[str, Any]) -> dict[str, Any]:
        raw_text = step.value if step.value is not None else (step.message or "AutoPilotLab")
        text = self._resolve_bindings(raw_text, context)
        if not isinstance(text, str):
            text = str(text)
        pause = step.pause if step.pause is not None else self.settings.desktop_pause
        return self.desktop_tool.copy_paste_demo(text=text, pause=pause)

    @staticmethod
    def _binding_to_text(value: Any) -> Any:
        if value is None or isinstance(value, str):
            return value
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, default=str)
        return str(value)

    def _execute_desktop_action(self, step: PlanStep, context: dict[str, Any]) -> dict[str, Any]:
        subaction = (step.desktop_action or DesktopAction.NOTIFY).value
        resolved: Path | None = None
        display_path: str | None = None
        if step.path:
            must_exist = step.desktop_action == DesktopAction.OPEN_APP
            resolved = resolve_workspace_path(self.workspace, step.path, must_exist=must_exist)
            display_path = resolved.relative_to(self.workspace).as_posix()

        raw_value: Any = step.value
        if raw_value is None and step.desktop_action == DesktopAction.NOTIFY and step.message:
            raw_value = step.message
        value = self._resolve_bindings(raw_value, context) if raw_value is not None else None
        value = self._binding_to_text(value)

        return self.desktop_tool.desktop_action(
            subaction,
            window_title=step.window_title,
            control_name=step.control_name,
            automation_id=step.automation_id,
            value=value,
            path=resolved,
            display_path=display_path,
            allow_fallback=step.allow_fallback,
            pause=step.pause,
            clear=bool(step.clear),
        )

    def _resolve_bindings(self, value: Any, context: dict[str, Any]) -> Any:
        if isinstance(value, str):
            full = _FULL_BINDING_RE.match(value)
            if full:
                return self._lookup(full.group(1), full.group(2), context)
            if "{{" in value:
                def replace(match: re.Match[str]) -> str:
                    resolved = self._lookup(match.group(1), match.group(2), context)
                    if isinstance(resolved, (dict, list)):
                        return json.dumps(resolved, ensure_ascii=False)
                    return str(resolved)
                return _ANY_BINDING_RE.sub(replace, value)
            return value
        if isinstance(value, list):
            return [self._resolve_bindings(item, context) for item in value]
        if isinstance(value, dict):
            return {key: self._resolve_bindings(item, context) for key, item in value.items()}
        return value

    @staticmethod
    def _lookup(step_id: str, attr: str | None, context: dict[str, Any]) -> Any:
        if step_id not in context:
            raise ExecutorError(f"Referencia a step inexistente ou ainda nao executado: {step_id}.")
        current: Any = context[step_id]
        if not attr:
            return current
        for part in attr.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
                current = current[int(part)]
            else:
                raise ExecutorError(f"Atributo '{attr}' nao encontrado no resultado do step '{step_id}'.")
        return current


__all__ = [
    "Executor",
    "ExecutorError",
    "DocumentAdapterError",
    "ReadOnlyDocumentError",
    "ToolUnavailableError",
]
