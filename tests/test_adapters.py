from __future__ import annotations

from pathlib import Path

import pytest

from src.autopilotlab.tools.docs import (
    DocumentAdapterError,
    ReadOnlyDocumentError,
    UnsupportedFormatError,
    default_registry,
)
from src.autopilotlab.tools.docs.csv_json_adapter import CsvJsonAdapter
from src.autopilotlab.tools.docs.excel_adapter import ExcelAdapter
from src.autopilotlab.tools.docs.pdf_adapter import PdfAdapter
from src.autopilotlab.tools.docs.text_adapter import TextAdapter


def make_minimal_pdf(lines: list[str]) -> bytes:
    escaped_lines = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines]
    content_parts = ["BT", "/F1 12 Tf", "72 720 Td", "16 TL"]
    for line in escaped_lines:
        content_parts.append(f"({line}) Tj T*")
    content_parts.append("ET")
    content = "\n".join(content_parts).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode())
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode()
    )
    return bytes(output)


def test_text_adapter_read_section_pattern_and_write(tmp_path: Path) -> None:
    adapter = TextAdapter()
    path = tmp_path / "notas.md"
    path.write_text(
        "# Titulo\n\n## Links\nhttps://example.com\nhttps://python.org\n\n## Outro\nfim\n",
        encoding="utf-8",
    )
    result = adapter.read(path, display_path="notas.md", section="Links")
    assert "https://example.com" in result.targets
    assert "https://python.org" in result.targets
    assert "Outro" not in result.content

    matched = adapter.read(path, display_path="notas.md", pattern=r"https?://\S+")
    assert matched.values == ["https://example.com", "https://python.org"]

    out = tmp_path / "resumo.md"
    written = adapter.write(out, display_path="resumo.md", mode="overwrite", value=[{"url": "https://example.com", "value": "Example"}])
    assert written["chars"] > 0
    assert "- [Example](https://example.com)" in out.read_text(encoding="utf-8")
    adapter.write(out, display_path="resumo.md", mode="append", value="linha extra")
    assert "linha extra" in out.read_text(encoding="utf-8")
    with pytest.raises(DocumentAdapterError):
        adapter.write(out, display_path="resumo.md", mode="column_update", value="x", column="A")


def test_csv_adapter_read_and_write_modes(tmp_path: Path) -> None:
    adapter = CsvJsonAdapter()
    path = tmp_path / "links.csv"
    path.write_text("url,titulo\nhttps://example.com,\nhttps://python.org,\n", encoding="utf-8")

    read = adapter.read(path, display_path="links.csv", column="url")
    assert read.values == ["https://example.com", "https://python.org"]
    assert read.targets == ["https://example.com", "https://python.org"]

    adapter.write(
        path,
        display_path="links.csv",
        mode="column_update",
        column="titulo",
        start_row=2,
        value=["Example", "Python"],
    )
    content = path.read_text(encoding="utf-8")
    assert "https://example.com,Example" in content
    assert "https://python.org,Python" in content

    overwrite = tmp_path / "out.csv"
    adapter.write(overwrite, display_path="out.csv", mode="overwrite", value=[{"url": "https://a.com", "value": "A"}])
    assert overwrite.read_text(encoding="utf-8").splitlines()[0] == "url,value"
    adapter.write(overwrite, display_path="out.csv", mode="append", value=[["https://b.com", "B"]])
    assert "https://b.com,B" in overwrite.read_text(encoding="utf-8")


def test_json_adapter_read_write_append_column_update(tmp_path: Path) -> None:
    adapter = CsvJsonAdapter()
    path = tmp_path / "dados.json"
    adapter.write(
        path,
        display_path="dados.json",
        mode="overwrite",
        value=[{"url": "https://example.com", "titulo": ""}],
    )
    adapter.write(path, display_path="dados.json", mode="column_update", column="titulo", row=1, value="Example")
    read = adapter.read(path, display_path="dados.json", column="titulo")
    assert read.values == ["Example"]
    assert "https://example.com" in read.targets

    adapter.write(path, display_path="dados.json", mode="append", value={"url": "https://python.org", "titulo": "Python"})
    assert "https://python.org" in path.read_text(encoding="utf-8")


def test_excel_adapter_create_read_update(tmp_path: Path) -> None:
    adapter = ExcelAdapter()
    path = tmp_path / "links.xlsx"
    adapter.write(
        path,
        display_path="links.xlsx",
        mode="overwrite",
        sheet="Links",
        value=[["URLs", "Titulo"], ["https://example.com", ""], ["https://python.org", ""]],
    )
    read = adapter.read(path, display_path="links.xlsx", sheet="Links", column="A", start_row=2)
    assert read.values == ["https://example.com", "https://python.org"]
    assert read.targets == ["https://example.com", "https://python.org"]

    written = adapter.write(
        path,
        display_path="links.xlsx",
        mode="column_update",
        sheet="Links",
        column="B",
        start_row=2,
        value=["Example", "Python"],
    )
    assert written["rows"] == 2
    titles = adapter.read(path, display_path="links.xlsx", sheet="Links", column="B", start_row=2)
    assert titles.values == ["Example", "Python"]

    adapter.write(path, display_path="links.xlsx", mode="append", sheet="Links", value=["https://a.com", "A"])
    sheet = adapter.read(path, display_path="links.xlsx", sheet="Links", column="A", start_row=2)
    assert "https://a.com" in sheet.values


def test_pdf_adapter_read_only_and_extract(tmp_path: Path) -> None:
    adapter = PdfAdapter()
    path = tmp_path / "relatorio.pdf"
    path.write_bytes(make_minimal_pdf(["Relatorio de dominios", "example.com e https://python.org/docs"]))

    read = adapter.read(path, display_path="relatorio.pdf")
    assert "Relatorio" in read.content
    assert "https://example.com" in read.targets
    assert "https://python.org/docs" in read.targets

    with pytest.raises(ReadOnlyDocumentError) as exc_info:
        adapter.write(path, display_path="relatorio.pdf", mode="overwrite", value="x")
    assert ".md" in str(exc_info.value)


def test_registry_resolves_and_rejects_unknown() -> None:
    assert default_registry.for_path("a.xlsx").name == "excel"
    assert default_registry.for_path("a.md").name == "text"
    assert default_registry.for_path("a.csv").name == "csv/json"
    assert default_registry.for_path("a.pdf").name == "pdf"
    with pytest.raises(UnsupportedFormatError):
        default_registry.for_path("a.exe")
