"""Interface base e utilitarios dos adapters de documentos."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class DocumentAdapterError(Exception):
    """Erro base de adapters de documento."""


class UnsupportedFormatError(DocumentAdapterError):
    """Extensao sem adapter registrado."""


class ReadOnlyDocumentError(DocumentAdapterError):
    """Tentativa de escrita em formato somente leitura (ex.: PDF)."""


@dataclass
class DocumentReadResult:
    path: str
    format: str
    content: Any
    values: list[Any] = field(default_factory=list)
    targets: list[str] = field(default_factory=list)
    rows: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "format": self.format,
            "content": self.content,
            "values": self.values,
            "targets": self.targets,
            "rows": self.rows,
        }


_URL_RE = re.compile(r"https?://[^\s<>\"'`\)\]\}]+", re.IGNORECASE)
_DOMAIN_RE = re.compile(
    r"(?<![@\w.\-])(?:www\.)?"
    r"(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+"
    r"(?:com|org|net|edu|gov|io|ai|dev|app|co|info|me|tech|br|pt|uk|de|fr|jp|cn)"
    r"(?:\.br)?(?::\d{1,5})?(?:/[^\s<>\"'`\)\]\}]*)?",
    re.IGNORECASE,
)
_TRAILING_CHARS = ".,;:!?)]}>\"'"


def _clean_target(raw: str) -> str:
    cleaned = raw.strip().strip("<>\"'`").rstrip(_TRAILING_CHARS)
    if not cleaned:
        return ""
    if not re.match(r"^https?://", cleaned, re.IGNORECASE):
        cleaned = "https://" + cleaned
    return cleaned


def extract_targets_from_text(text: str) -> list[str]:
    """Extrai URLs/dominios de texto de forma deterministica e sem duplicatas."""
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    covered_spans: list[tuple[int, int]] = []
    for match in _URL_RE.finditer(text):
        target = _clean_target(match.group(0))
        covered_spans.append(match.span())
        if target and target not in seen:
            seen.add(target)
            found.append(target)
    for match in _DOMAIN_RE.finditer(text):
        start, end = match.span()
        if any(cs <= start < ce for cs, ce in covered_spans):
            continue
        target = _clean_target(match.group(0))
        if target and target not in seen:
            seen.add(target)
            found.append(target)
    return found


def extract_targets_from_value(value: Any) -> list[str]:
    """Extrai alvos (URLs/dominios) de strings, listas, dicts ou numeros."""
    if value is None:
        return []
    if isinstance(value, str):
        return extract_targets_from_text(value)
    if isinstance(value, dict):
        return extract_targets_from_value(list(value.values()))
    if isinstance(value, (list, tuple, set)):
        targets: list[str] = []
        seen: set[str] = set()
        for item in value:
            for target in extract_targets_from_value(item):
                if target not in seen:
                    seen.add(target)
                    targets.append(target)
        return targets
    return extract_targets_from_text(str(value))


def truncate_text(text: str, limit: int) -> str:
    if limit <= 0 or len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncado]"


def format_value_as_text(value: Any, *, markdown: bool = False) -> str:
    """Converte valores escalares/listas/dicts em texto legivel para .txt/.md."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, dict):
        if isinstance(value.get("results"), list):
            return format_value_as_text(value["results"], markdown=markdown)
        if "url" in value and ("value" in value or "title" in value):
            title = value.get("value", value.get("title", ""))
            url = value.get("url", "")
            if markdown:
                return f"- [{title}]({url})"
            return f"{title} ({url})"
        return "\n".join(f"{key}: {val}" for key, val in value.items())
    if isinstance(value, (list, tuple)):
        if not value:
            return ""
        if markdown:
            lines = []
            for item in value:
                if isinstance(item, dict) and "results" in item:
                    lines.append(format_value_as_text(item, markdown=True))
                elif isinstance(item, dict) and "url" in item:
                    title = item.get("value", item.get("title", item.get("h1", "")))
                    lines.append(f"- [{title}]({item['url']})")
                elif isinstance(item, dict):
                    lines.append(f"- {item}")
                else:
                    lines.append(f"- {item}")
            return "\n".join(lines)
        return "\n".join(format_value_as_text(item, markdown=False) for item in value)
    return str(value)


class DocumentAdapter(ABC):
    """Contrato comum para leitores/escritores de arquivos por formato."""

    name: str = "base"
    extensions: tuple[str, ...] = ()

    @abstractmethod
    def read(
        self,
        path: Path,
        *,
        display_path: str,
        sheet: str | None = None,
        column: str | int | None = None,
        start_row: int | None = None,
        pattern: str | None = None,
        section: str | None = None,
        max_chars: int = 20000,
    ) -> DocumentReadResult:
        """Le o arquivo e retorna conteudo, valores e alvos extraidos."""

    @abstractmethod
    def write(
        self,
        path: Path,
        *,
        display_path: str,
        mode: str,
        value: Any,
        sheet: str | None = None,
        column: str | int | None = None,
        row: int | None = None,
        start_row: int | None = None,
    ) -> dict[str, Any]:
        """Grava/atualiza o arquivo conforme o modo solicitado."""

    @property
    def supports_write(self) -> bool:
        return True
