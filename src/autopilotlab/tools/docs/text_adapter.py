"""Adapter para .txt, .md, .log e .markdown."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .base import (
    DocumentAdapter,
    DocumentAdapterError,
    DocumentReadResult,
    extract_targets_from_text,
    format_value_as_text,
    truncate_text,
)


class TextAdapter(DocumentAdapter):
    name = "text"
    extensions = (".txt", ".md", ".markdown", ".log")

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
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel ler o arquivo de texto.") from exc

        selected = text
        if section:
            selected = self._extract_section(text, section)
        values: list[Any] = []
        if pattern:
            try:
                regex = re.compile(pattern)
            except re.error as exc:
                raise DocumentAdapterError("Pattern regex invalido.") from exc
            matches = regex.findall(selected)
            flat: list[str] = []
            for match in matches:
                if isinstance(match, tuple):
                    flat.append(next((part for part in match if part), ""))
                else:
                    flat.append(str(match))
            values = [item for item in flat if item]
            content = "\n".join(values)
            targets = extract_targets_from_text(content)
        else:
            content = truncate_text(selected, max_chars)
            values = [line for line in selected.splitlines() if line.strip()]
            targets = extract_targets_from_text(selected)

        return DocumentReadResult(
            path=display_path,
            format=self.name,
            content=content,
            values=values,
            targets=targets,
            rows=len(values),
        )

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
        if mode == "column_update":
            raise DocumentAdapterError(
                "column_update nao e suportado para texto; use overwrite ou append."
            )
        markdown = path.suffix.lower() in (".md", ".markdown")
        text = format_value_as_text(value, markdown=markdown)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if mode == "append":
                existing = ""
                if path.exists():
                    existing = path.read_text(encoding="utf-8", errors="replace")
                separator = "" if not existing or existing.endswith("\n") else "\n"
                addition = text if text.endswith("\n") else text + "\n"
                path.write_text(existing + separator + addition, encoding="utf-8")
            else:
                path.write_text(text if text.endswith("\n") or not text else text + "\n", encoding="utf-8")
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel gravar o arquivo de texto.") from exc
        return {"path": display_path, "format": self.name, "mode": mode, "chars": len(text)}

    @staticmethod
    def _extract_section(text: str, section: str) -> str:
        lines = text.splitlines()
        heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
        target = section.strip().lower()
        start_index: int | None = None
        start_level = 6
        for index, line in enumerate(lines):
            match = heading_re.match(line.strip())
            if match and match.group(2).strip().lower() == target:
                start_index = index
                start_level = len(match.group(1))
                break
        if start_index is None:
            # fallback: procura a secao como marcador textual delimitado
            marker = f"[{target}]"
            for index, line in enumerate(lines):
                if line.strip().lower() == marker:
                    start_index = index
                    start_level = 0
                    break
        if start_index is None:
            raise DocumentAdapterError("Secao nao encontrada no arquivo.")
        collected = [lines[start_index]]
        for line in lines[start_index + 1 :]:
            match = heading_re.match(line.strip())
            if match and len(match.group(1)) <= start_level:
                break
            if start_level == 0 and line.strip() == f"[/{target}]":
                break
            collected.append(line)
        return "\n".join(collected).strip()
