"""Registry de adapters de documentos resolvido por extensao."""

from __future__ import annotations

from pathlib import Path

from .base import DocumentAdapter, UnsupportedFormatError
from .csv_json_adapter import CsvJsonAdapter
from .excel_adapter import ExcelAdapter
from .pdf_adapter import PdfAdapter
from .text_adapter import TextAdapter


class DocumentRegistry:
    """Resolve o DocumentAdapter adequado para cada extensao."""

    def __init__(self, adapters: list[DocumentAdapter] | None = None) -> None:
        self._adapters: dict[str, DocumentAdapter] = {}
        for adapter in adapters or [
            ExcelAdapter(),
            TextAdapter(),
            CsvJsonAdapter(),
            PdfAdapter(),
        ]:
            for extension in adapter.extensions:
                self._adapters[extension.lower()] = adapter

    def for_path(self, path: Path | str) -> DocumentAdapter:
        extension = Path(path).suffix.lower()
        adapter = self._adapters.get(extension)
        if adapter is None:
            supported = ", ".join(sorted(self._adapters))
            raise UnsupportedFormatError(
                f"Formato '{extension or '(sem extensao)'}' nao suportado. Formatos: {supported}."
            )
        return adapter

    def supported_extensions(self) -> tuple[str, ...]:
        return tuple(sorted(self._adapters))

    def register(self, adapter: DocumentAdapter) -> None:
        for extension in adapter.extensions:
            self._adapters[extension.lower()] = adapter


default_registry = DocumentRegistry()
