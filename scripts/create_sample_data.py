"""Gera os arquivos de exemplo em data/ (portatil, sem caminhos absolutos)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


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


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "notas.txt").write_text(
        "Links de exemplo para a aula:\n"
        "https://example.com\n"
        "https://www.python.org\n"
        "https://github.com\n",
        encoding="utf-8",
    )
    (DATA / "relatorio.pdf").write_bytes(
        make_minimal_pdf(
            [
                "Relatorio de dominios para treino de RPA",
                "example.com",
                "python.org",
                "github.com",
            ]
        )
    )
    try:
        from openpyxl import Workbook

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Links"
        sheet["A1"] = "URLs"
        sheet["B1"] = "Titulo"
        for index, url in enumerate(
            ["https://example.com", "https://www.python.org", "https://github.com"], start=2
        ):
            sheet.cell(row=index, column=1, value=url)
        workbook.save(DATA / "links.xlsx")
    except ImportError:
        print("openpyxl ausente: data/links.xlsx nao foi gerado.", file=sys.stderr)
    print("Arquivos de exemplo gerados em data/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
