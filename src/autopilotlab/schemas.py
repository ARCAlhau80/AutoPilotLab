"""Schemas Pydantic do plano, requisicoes e resultados de execucao."""

from __future__ import annotations

import re
from enum import Enum
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ActionType(str, Enum):
    DOC_READ = "doc_read"
    WEB_EXTRACT = "web_extract"
    DOC_WRITE = "doc_write"
    DESKTOP_NOTIFY_OR_OPEN = "desktop_notify_or_open"
    DESKTOP_COPY_PASTE_DEMO = "desktop_copy_paste_demo"


class DocWriteMode(str, Enum):
    OVERWRITE = "overwrite"
    APPEND = "append"
    COLUMN_UPDATE = "column_update"


class ExtractField(str, Enum):
    TITLE = "title"
    H1 = "h1"
    TEXT = "text"
    CSS_SELECTOR = "css_selector"


_STEP_ID_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,31}$")


def _validate_safe_relative_path(path: str | None) -> str | None:
    if path is None:
        return None
    cleaned = path.strip()
    if not cleaned:
        raise ValueError("path nao pode ser vazio")
    win = PureWindowsPath(cleaned)
    posix = PurePosixPath(cleaned)
    if win.is_absolute() or posix.is_absolute() or win.drive:
        raise ValueError("path deve ser relativo ao workspace")
    if ".." in posix.parts or ".." in win.parts:
        raise ValueError("path nao pode conter '..'")
    if "\x00" in cleaned:
        raise ValueError("path invalido")
    return cleaned.replace("\\", "/")


class PlanStep(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str | None = Field(default=None, pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,31}$")
    action: ActionType
    path: str | None = Field(default=None, max_length=512)
    url: str | None = Field(default=None, max_length=2048)
    sheet: str | None = Field(default=None, max_length=100)
    column: str | int | None = None
    start_row: int | None = Field(default=None, ge=1, le=1_048_576)
    pattern: str | None = Field(default=None, max_length=500)
    section: str | None = Field(default=None, max_length=200)
    extract: ExtractField | None = None
    css_selector: str | None = Field(default=None, max_length=300)
    mode: DocWriteMode | None = None
    row: int | None = Field(default=None, ge=1, le=1_048_576)
    value: Any = None
    headless: bool | None = None
    message: str | None = Field(default=None, max_length=1000)
    pause: float | None = Field(default=None, ge=0, le=5)
    timeout_ms: int | None = Field(default=None, ge=100, le=120000)

    @field_validator("path")
    @classmethod
    def _path_validator(cls, value: str | None) -> str | None:
        return _validate_safe_relative_path(value)

    @field_validator("pattern")
    @classmethod
    def _pattern_validator(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value:
            raise ValueError("pattern nao pode ser vazio")
        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"pattern regex invalido: {exc}") from exc
        return value

    @field_validator("url")
    @classmethod
    def _url_validator(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("url nao pode ser vazia")
        if not cleaned.startswith("{{") and not re.match(r"^https?://", cleaned, re.IGNORECASE):
            # permite dominio nu (ex.: example.com), que sera normalizado para https
            if not re.match(r"^[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/.*)?$", cleaned):
                raise ValueError("url invalida (use http/https ou dominio)")
        return cleaned

    @model_validator(mode="after")
    def _validate_action_fields(self) -> "PlanStep":
        if self.action == ActionType.DOC_READ:
            if not self.path:
                raise ValueError("doc_read exige path")
        elif self.action == ActionType.WEB_EXTRACT:
            if not self.url:
                raise ValueError("web_extract exige url")
            if self.extract is None:
                object.__setattr__(self, "extract", ExtractField.TITLE)
            if self.extract == ExtractField.CSS_SELECTOR and not self.css_selector:
                raise ValueError("extract=css_selector exige css_selector")
        elif self.action == ActionType.DOC_WRITE:
            if not self.path:
                raise ValueError("doc_write exige path")
            if self.mode is None:
                object.__setattr__(self, "mode", DocWriteMode.OVERWRITE)
            if self.mode == DocWriteMode.COLUMN_UPDATE and self.column is None:
                raise ValueError("doc_write column_update exige column")
            if self.value is None and self.mode != DocWriteMode.COLUMN_UPDATE:
                raise ValueError("doc_write exige value")
            if self.value is None and self.mode == DocWriteMode.COLUMN_UPDATE:
                raise ValueError("doc_write column_update exige value")
        elif self.action == ActionType.DESKTOP_NOTIFY_OR_OPEN:
            if not self.path and not self.message:
                raise ValueError("desktop_notify_or_open exige path ou message")
        return self


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    goal: str = Field(min_length=1, max_length=2000)
    steps: list[PlanStep] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def _unique_ids(self) -> "Plan":
        seen: set[str] = set()
        for step in self.steps:
            if step.id:
                if step.id in seen:
                    raise ValueError(f"id de step duplicado: {step.id}")
                seen.add(step.id)
        return self


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instruction: str = Field(min_length=1, max_length=4000)
    dry_run: bool = False


class ExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instruction: str | None = Field(default=None, min_length=1, max_length=4000)
    plan: Plan | None = None
    dry_run: bool = False

    @model_validator(mode="after")
    def _need_instruction_or_plan(self) -> "ExecuteRequest":
        if not self.instruction and self.plan is None:
            raise ValueError("Informe instruction ou plan.")
        return self


class StepStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    PLANNED = "planned"


class StepResult(BaseModel):
    index: int
    step_id: str
    action: ActionType
    status: StepStatus
    result: Any = None
    error: str | None = None
    duration_ms: float = 0.0


class ExecutionReport(BaseModel):
    status: Literal["success", "failed", "dry_run"]
    dry_run: bool
    goal: str | None = None
    steps: list[StepResult] = Field(default_factory=list)
    summary: str
