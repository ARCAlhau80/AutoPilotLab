"""Adapter para PDF: leitura/extração e escrita bloqueada (somente leitura)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .base import (
    DocumentAdapter,
    DocumentAdapterError,
    DocumentReadResult,
    ReadOnlyDocumentError,
    extract_targets_from_text,
    truncate_text,
)


def _load_pypdf():
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError as exc:
        raise DocumentAdapterError(
            "pypdf nao esta instalado; instale requirements.txt para ler PDF."
        ) from exc
    return PdfReader


class PdfAdapter(DocumentAdapter):
    name = "pdf"
    extensions = (".pdf",)

    @property
    def supports_write(self) -> bool:
        return False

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
        PdfReader = _load_pypdf()
        try:
            reader = PdfReader(str(path))
            pages: list[str] = []
            for page in reader.pages:
                try:
                    pages.append(page.extract_text() or "")
                except Exception:  # noqa: BLE001 - pagina corrompida nao deve derrubar tudo
                    pages.append("")
        except Exception as exc:  # noqa: BLE001
            raise DocumentAdapterError("Nao foi possivel ler o PDF.") from exc

        text = "\n".join(page for page in pages if page.strip())
        if not text.strip():
            text = ""

        if section:
            selected = self._extract_section(text, section)
        else:
            selected = text

        values: list[Any] = []
        if pattern:
            try:
                regex = re.compile(pattern)
            except re.error as exc:
                raise DocumentAdapterError("Pattern regex invalido.") from exc
            matches = []
            for found in regex.findall(selected):
                if isinstance(found, tuple):
                    matches.append(next((part for part in found if part), ""))
                else:
                    matches.append(str(found))
            values = [item for item in matches if item]
            content = "\n".join(values)
            targets = extract_targets_from_text(content)
        else:
            content = truncate_text(selected, max_chars)
            targets = extract_targets_from_text(selected)
            values = targets or [line.strip() for line in selected.splitlines() if line.strip()]

        return DocumentReadResult(
            path=display_path,
            format="pdf",
            content=content,
            values=values,
            targets=targets,
            rows=len(pages),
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
        raise ReadOnlyDocumentError(
            "PDF e somente leitura: nao e possivel gravar diretamente. "
            "Salve o resultado em .md, .txt, .csv, .json ou .xlsx."
        )

    @staticmethod
    def _extract_section(text: str, section: str) -> str:
        target = section.strip().lower()
        lowered = text.lower()
        index = lowered.find(target)
        if index < 0:
            raise DocumentAdapterError("Secao nao encontrada no PDF.")
        tail = text[index:]
        split = re.split(r"\n\s*\n", tail, maxsplit=1)
        return split[0].strip()
