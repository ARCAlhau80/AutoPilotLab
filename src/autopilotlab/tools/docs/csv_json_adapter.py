"""Adapter para .csv e .json."""

from __future__ import annotations

import csv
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


def _column_to_index(column: str | int) -> int:
    if isinstance(column, int):
        return column - 1 if column >= 1 else 0
    cleaned = str(column).strip()
    if cleaned.isdigit():
        return max(int(cleaned) - 1, 0)
    index = 0
    for char in cleaned.upper():
        if not ("A" <= char <= "Z"):
            raise DocumentAdapterError("Coluna invalida.")
        index = index * 26 + (ord(char) - ord("A") + 1)
    return max(index - 1, 0)


def _normalize_rows(value: Any) -> list[list[Any]]:
    if isinstance(value, dict) and isinstance(value.get("results"), list):
        value = value["results"]
    if isinstance(value, dict):
        if "url" in value and "value" in value:
            return [["url", "title"], [value.get("url", ""), value.get("value", "")]]
        return [["key", "value"]] + [[k, v] for k, v in value.items()]
    if isinstance(value, list):
        if not value:
            return []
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
        if all(isinstance(item, (list, tuple)) for item in value):
            return [list(item) for item in value]
        return [[item] for item in value]
    return [[value]]


class CsvJsonAdapter(DocumentAdapter):
    name = "csv/json"
    extensions = (".csv", ".json")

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
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return self._read_csv(
                path,
                display_path=display_path,
                column=column,
                start_row=start_row,
                pattern=pattern,
                max_chars=max_chars,
            )
        return self._read_json(
            path,
            display_path=display_path,
            column=column,
            start_row=start_row,
            pattern=pattern,
            max_chars=max_chars,
        )

    def _read_csv(
        self,
        path: Path,
        *,
        display_path: str,
        column: str | int | None,
        start_row: int | None,
        pattern: str | None,
        max_chars: int,
    ) -> DocumentReadResult:
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.reader(handle))
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel ler o arquivo CSV.") from exc

        values: list[Any] = []
        column_index: int | None = None
        data_start = max((start_row or 1) - 1, 0)
        if column is not None:
            if rows:
                header = [cell.strip() for cell in rows[0]]
                if isinstance(column, str) and column.strip() in header:
                    column_index = header.index(column.strip())
                    data_start = max(data_start, 1)
                else:
                    column_index = _column_to_index(column)
            else:
                column_index = 0
            for row in rows[data_start:]:
                if column_index < len(row):
                    cell = row[column_index].strip()
                    if cell:
                        values.append(cell)
            content: Any = values
        else:
            data_rows = rows[data_start:]
            values = [" ".join(cell for cell in row if cell.strip()) for row in data_rows]
            content = data_rows

        if pattern:
            try:
                regex = re.compile(pattern)
            except re.error as exc:
                raise DocumentAdapterError("Pattern regex invalido.") from exc
            haystack = "\n".join(str(item) for item in values)
            matches = [m if isinstance(m, str) else next((p for p in m if p), "") for m in regex.findall(haystack)]
            values = [m for m in matches if m]
            content = values

        targets = extract_targets_from_value(content)
        if pattern:
            serialized = json.dumps(content, ensure_ascii=False)
            return DocumentReadResult(
                path=display_path,
                format="csv",
                content=truncate_text(serialized, max_chars),
                values=values,
                targets=targets,
                rows=len(values),
            )
        return DocumentReadResult(
            path=display_path,
            format="csv",
            content=content,
            values=values,
            targets=targets,
            rows=len(rows) - data_start,
        )

    def _read_json(
        self,
        path: Path,
        *,
        display_path: str,
        column: str | int | None,
        start_row: int | None,
        pattern: str | None,
        max_chars: int,
    ) -> DocumentReadResult:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DocumentAdapterError("Nao foi possivel ler/interpretar o arquivo JSON.") from exc

        values: list[Any] = []
        content: Any = data
        if column is not None and isinstance(data, list):
            key = str(column)
            values = [item.get(key) for item in data if isinstance(item, dict) and key in item]
            content = [value for value in values if value is not None]
        elif start_row is not None and isinstance(data, list):
            offset = max(start_row - 1, 0)
            content = data[offset:]
            values = content if all(not isinstance(item, (dict, list)) for item in content) else []

        targets = extract_targets_from_value(data)
        if pattern:
            try:
                regex = re.compile(pattern)
            except re.error as exc:
                raise DocumentAdapterError("Pattern regex invalido.") from exc
            serialized_source = json.dumps(data, ensure_ascii=False)
            matches = [m if isinstance(m, str) else next((p for p in m if p), "") for m in regex.findall(serialized_source)]
            values = [m for m in matches if m]
            content = values
            targets = extract_targets_from_value(content)

        if isinstance(content, (dict, list)):
            formatted = json.dumps(content, ensure_ascii=False, indent=2)
        else:
            formatted = str(content)
        rows = len(data) if isinstance(data, list) else 1
        return DocumentReadResult(
            path=display_path,
            format="json",
            content=truncate_text(formatted, max_chars),
            values=values,
            targets=targets,
            rows=rows,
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
        if path.suffix.lower() == ".csv":
            return self._write_csv(
                path,
                display_path=display_path,
                mode=mode,
                value=value,
                column=column,
                row=row,
                start_row=start_row,
            )
        return self._write_json(
            path,
            display_path=display_path,
            mode=mode,
            value=value,
            column=column,
            row=row,
            start_row=start_row,
        )

    def _write_csv(
        self,
        path: Path,
        *,
        display_path: str,
        mode: str,
        value: Any,
        column: str | int | None,
        row: int | None,
        start_row: int | None,
    ) -> dict[str, Any]:
        rows_to_write = _normalize_rows(value)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            existing: list[list[str]] = []
            if mode in ("append", "column_update") and path.exists():
                with path.open("r", encoding="utf-8-sig", newline="") as handle:
                    existing = list(csv.reader(handle))
            if mode == "column_update":
                if column is None:
                    raise DocumentAdapterError("column_update exige column.")
                col_index = _column_to_index(column)
                if existing:
                    header = [cell.strip() for cell in existing[0]]
                    if isinstance(column, str) and column.strip() in header:
                        col_index = header.index(column.strip())
                else:
                    header = []
                    existing = [header]
                flat_values = [item for row_values in rows_to_write for item in row_values]
                start = (start_row or row or 2) - 1
                for offset, cell_value in enumerate(flat_values):
                    target_idx = start + offset
                    while len(existing) <= target_idx:
                        existing.append([])
                    target_row = existing[target_idx]
                    while len(target_row) <= col_index:
                        target_row.append("")
                    target_row[col_index] = str(cell_value)
                final_rows = existing
            elif mode == "append":
                final_rows = existing
                if final_rows and len(final_rows[0]) > 1 and len(rows_to_write) == 1 and len(rows_to_write[0]) == 1:
                    # append de um valor unico nao deve criar coluna solta se houver header
                    final_rows.append([str(rows_to_write[0][0])])
                else:
                    final_rows.extend([[str(cell) for cell in row_values] for row_values in rows_to_write])
            else:
                final_rows = [[str(cell) for cell in row_values] for row_values in rows_to_write]

            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerows(final_rows)
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel gravar o arquivo CSV.") from exc
        return {"path": display_path, "format": "csv", "mode": mode, "rows": len(final_rows)}

    def _write_json(
        self,
        path: Path,
        *,
        display_path: str,
        mode: str,
        value: Any,
        column: str | int | None,
        row: int | None,
        start_row: int | None,
    ) -> dict[str, Any]:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            current: Any = None
            if mode in ("append", "column_update") and path.exists():
                try:
                    current = json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    raise DocumentAdapterError("JSON existente invalido para atualizacao.") from exc

            if mode == "column_update":
                if column is None:
                    raise DocumentAdapterError("column_update exige column.")
                if not isinstance(current, list):
                    raise DocumentAdapterError("column_update em JSON exige uma lista de objetos.")
                key = str(column)
                if isinstance(value, dict) and isinstance(value.get("values"), list):
                    update_values = value["values"]
                elif isinstance(value, list):
                    update_values = value
                else:
                    update_values = [value]
                start = (start_row or row or 1) - 1
                for offset, item in enumerate(update_values):
                    idx = start + offset
                    while len(current) <= idx:
                        current.append({})
                    if not isinstance(current[idx], dict):
                        current[idx] = {}
                    current[idx][key] = item
                data_to_dump = current
                rows_written = len(update_values)
            elif mode == "append":
                if current is None:
                    current = []
                if not isinstance(current, list):
                    raise DocumentAdapterError("append em JSON exige que o conteudo atual seja uma lista.")
                additions = value if isinstance(value, list) else [value]
                current.extend(additions)
                data_to_dump = current
                rows_written = len(additions)
            else:
                data_to_dump = value
                rows_written = len(value) if isinstance(value, (list, dict)) else 1

            path.write_text(json.dumps(data_to_dump, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            raise DocumentAdapterError("Nao foi possivel gravar o arquivo JSON.") from exc
        return {"path": display_path, "format": "json", "mode": mode, "rows": rows_written}
