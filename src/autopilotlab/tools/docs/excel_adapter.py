"""Adapter para planilhas Excel (.xlsx/.xlsm) via openpyxl."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .base import (
    DocumentAdapter,
    DocumentAdapterError,
    DocumentReadResult,
    extract_targets_from_value,
    truncate_text,
)


def _column_index(column: str | int) -> int:
    if isinstance(column, int):
        return column
    cleaned = str(column).strip()
    if cleaned.isdigit():
        return int(cleaned)
    index = 0
    for char in cleaned.upper():
        if not ("A" <= char <= "Z"):
            raise DocumentAdapterError("Coluna Excel invalida.")
        index = index * 26 + (ord(char) - ord("A") + 1)
    if index == 0:
        raise DocumentAdapterError("Coluna Excel invalida.")
    return index


def _column_letter(index: int) -> str:
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


def _load_openpyxl():
    try:
        import openpyxl  # type: ignore
    except ImportError as exc:
        raise DocumentAdapterError(
            "openpyxl nao esta instalado; instale requirements.txt para usar Excel."
        ) from exc
    return openpyxl


def _is_scalar(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool)) or value is None


class ExcelAdapter(DocumentAdapter):
    name = "excel"
    extensions = (".xlsx", ".xlsm")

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
        openpyxl = _load_openpyxl()
        try:
            workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
        except Exception as exc:  # noqa: BLE001 - biblioteca externa
            raise DocumentAdapterError("Nao foi possivel abrir a planilha Excel.") from exc
        try:
            if sheet:
                if sheet not in workbook.sheetnames:
                    raise DocumentAdapterError("Aba nao encontrada na planilha.")
                worksheet = workbook[sheet]
            else:
                worksheet = workbook.active

            start = start_row or 1
            values: list[Any] = []
            rows_snapshot: list[list[Any]] = []
            if column is not None:
                col_index = _column_index(column)
                for row_cells in worksheet.iter_rows(min_row=start, min_col=col_index, max_col=col_index, values_only=True):
                    cell = row_cells[0] if row_cells else None
                    if cell is not None and str(cell).strip() != "":
                        values.append(cell)
                content: Any = values
                rows_count = len(values)
            else:
                for row_cells in worksheet.iter_rows(min_row=start, values_only=True):
                    row_list = [cell for cell in row_cells]
                    if any(cell is not None and str(cell).strip() != "" for cell in row_list):
                        rows_snapshot.append(row_list)
                    if len(rows_snapshot) >= 500:
                        break
                content = rows_snapshot
                rows_count = len(rows_snapshot)
                values = [
                    cell
                    for row_list in rows_snapshot
                    for cell in row_list
                    if cell is not None and str(cell).strip() != ""
                ]

            if pattern:
                try:
                    regex = re.compile(pattern)
                except re.error as exc:
                    raise DocumentAdapterError("Pattern regex invalido.") from exc
                haystack = "\n".join(str(item) for item in values)
                matches = []
                for found in regex.findall(haystack):
                    if isinstance(found, tuple):
                        matches.append(next((part for part in found if part), ""))
                    else:
                        matches.append(str(found))
                values = [item for item in matches if item]
                content = values

            if column is None and not pattern:
                content_text = json.dumps(rows_snapshot, ensure_ascii=False, default=str)
                content = truncate_text(content_text, max_chars)
            elif not pattern:
                content = [str(item) for item in values]

            targets = extract_targets_from_value(values)
            return DocumentReadResult(
                path=display_path,
                format="excel",
                content=content,
                values=values,
                targets=targets,
                rows=rows_count,
            )
        finally:
            try:
                workbook.close()
            except Exception:  # noqa: BLE001
                pass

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
        openpyxl = _load_openpyxl()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            workbook = None
            if mode in ("append", "column_update") and path.exists():
                workbook = openpyxl.load_workbook(path)
            if workbook is None:
                workbook = openpyxl.Workbook()
                if sheet:
                    workbook.active.title = sheet
            if sheet:
                if sheet in workbook.sheetnames:
                    worksheet = workbook[sheet]
                else:
                    worksheet = workbook.create_sheet(sheet)
            else:
                worksheet = workbook.active

            if isinstance(value, dict) and isinstance(value.get("results"), list):
                value = value["results"]

            written = 0
            if mode == "column_update":
                if column is None:
                    raise DocumentAdapterError("column_update exige column.")
                col_index = _column_index(column)
                if isinstance(value, dict) and isinstance(value.get("values"), list):
                    items = value["values"]
                elif isinstance(value, list):
                    items = [item.get("value", item) if isinstance(item, dict) else item for item in value]
                else:
                    items = [value]
                target_row = row if row is not None else (start_row if start_row is not None else 2)
                for offset, item in enumerate(items):
                    worksheet.cell(row=target_row + offset, column=col_index, value=self._cell_value(item))
                    written += 1
            elif mode == "append":
                base_row = worksheet.max_row + 1 if worksheet.max_row else 1
                rows = self._as_rows(value)
                for r_offset, row_values in enumerate(rows):
                    for c_offset, cell in enumerate(row_values):
                        worksheet.cell(row=base_row + r_offset, column=c_offset + 1, value=self._cell_value(cell))
                    written += 1
            else:
                base_row = row or start_row or 1
                if isinstance(value, list) and value and all(not isinstance(item, (list, tuple, dict)) for item in value):
                    col_index = _column_index(column) if column is not None else 1
                    for offset, item in enumerate(value):
                        worksheet.cell(row=base_row + offset, column=col_index, value=self._cell_value(item))
                        written += 1
                else:
                    rows = self._as_rows(value)
                    for r_offset, row_values in enumerate(rows):
                        for c_offset, cell in enumerate(row_values):
                            worksheet.cell(row=base_row + r_offset, column=c_offset + 1, value=self._cell_value(cell))
                        written += 1

            workbook.save(path)
            column_label = _column_letter(_column_index(column)) if column is not None else None
        except DocumentAdapterError:
            raise
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel gravar a planilha Excel.") from exc
        except Exception as exc:  # noqa: BLE001
            raise DocumentAdapterError("Falha ao atualizar a planilha Excel.") from exc
        return {
            "path": display_path,
            "format": "excel",
            "mode": mode,
            "rows": written,
            "sheet": sheet or worksheet.title,
            "column": column_label,
        }

    @staticmethod
    def _cell_value(value: Any) -> Any:
        if _is_scalar(value):
            return value
        if isinstance(value, dict) and "value" in value:
            return ExcelAdapter._cell_value(value["value"])
        return json.dumps(value, ensure_ascii=False, default=str)

    @staticmethod
    def _as_rows(value: Any) -> list[list[Any]]:
        if isinstance(value, list):
            if not value:
                return [[]]
            if all(isinstance(item, (list, tuple)) for item in value):
                return [list(item) for item in value]
            if all(isinstance(item, dict) for item in value):
                headers: list[str] = []
                for item in value:
                    for key in item.keys():
                        if key not in headers:
                            headers.append(str(key))
                rows: list[list[Any]] = [headers]
                for item in value:
                    rows.append([item.get(header, "") for header in headers])
                return rows
            return [[item] for item in value]
        if isinstance(value, dict):
            return [["key", "value"]] + [[key, val] for key, val in value.items()]
        return [[value]]
