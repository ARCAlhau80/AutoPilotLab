"""Planos deterministicos de fallback (sem LLM/Ollama) e demo comparativa.

O Ollama local e opcional: quando o provedor LLM nao esta disponivel, o
AutoPilotLab tenta reconhecer cenarios didaticos conhecidos e monta o plano
diretamente, sem rede e sem chaves.
"""

from __future__ import annotations

import unicodedata
from typing import Any

from .schemas import Plan


def build_training_demo_plan() -> Plan:
    """Demo comparativa de 3 minutos: docs -> web -> docs -> UIA/Notepad -> alerta."""
    data: dict[str, Any] = {
        "goal": "Demo comparativa: Excel/TXT -> Web -> Excel/MD -> Notepad (UIA) -> alerta PyAutoGUI",
        "steps": [
            {"id": "read_txt", "action": "doc_read", "path": "data/notas.txt"},
            {
                "id": "fetch_txt",
                "action": "web_extract",
                "url": "{{read_txt.targets}}",
                "extract": "title",
            },
            {
                "id": "write_md",
                "action": "doc_write",
                "path": "demo_output/resumo.md",
                "mode": "overwrite",
                "value": "{{fetch_txt.results}}",
            },
            {
                "id": "read_xlsx",
                "action": "doc_read",
                "path": "data/links.xlsx",
                "sheet": "Links",
                "column": "A",
                "start_row": 2,
            },
            {
                "id": "fetch_xlsx",
                "action": "web_extract",
                "url": "{{read_xlsx.targets}}",
                "extract": "title",
            },
            {
                "id": "create_xlsx",
                "action": "doc_write",
                "path": "demo_output/links_resultado.xlsx",
                "mode": "overwrite",
                "sheet": "Links",
                "value": [["URLs", "Titulo"]],
            },
            {
                "id": "fill_urls",
                "action": "doc_write",
                "path": "demo_output/links_resultado.xlsx",
                "mode": "column_update",
                "sheet": "Links",
                "column": "A",
                "start_row": 2,
                "value": "{{read_xlsx.values}}",
            },
            {
                "id": "fill_titles",
                "action": "doc_write",
                "path": "demo_output/links_resultado.xlsx",
                "mode": "column_update",
                "sheet": "Links",
                "column": "B",
                "start_row": 2,
                "value": "{{fetch_xlsx.values}}",
            },
            {
                "id": "open_notepad",
                "action": "desktop_action",
                "desktop_action": "open_app",
                "value": "notepad.exe",
                "path": "demo_output/resumo.md",
                "window_title": ".*(Notepad|Bloco de Notas).*",
                "allow_fallback": True,
            },
            {
                "id": "read_notepad",
                "action": "desktop_action",
                "desktop_action": "read_control",
                "window_title": ".*(Notepad|Bloco de Notas).*",
                "allow_fallback": True,
            },
            {
                "id": "type_notepad",
                "action": "desktop_action",
                "desktop_action": "type_text",
                "window_title": ".*(Notepad|Bloco de Notas).*",
                "value": "\n\n[AutoPilotLab] Digitado via UIA",
                "allow_fallback": True,
            },
            {
                "id": "notify_done",
                "action": "desktop_action",
                "desktop_action": "notify",
                "value": "Automacao concluida! UIA leu {{read_notepad.chars}} caracteres do Notepad.",
                "allow_fallback": True,
            },
        ],
    }
    return Plan.model_validate(data)


def _plan_excel_web_excel() -> Plan:
    return Plan.model_validate(
        {
            "goal": "Ler URLs da coluna A da aba Links, visitar cada uma e gravar os titulos na coluna B",
            "steps": [
                {
                    "id": "read_links",
                    "action": "doc_read",
                    "path": "data/links.xlsx",
                    "sheet": "Links",
                    "column": "A",
                    "start_row": 2,
                },
                {
                    "id": "fetch_titles",
                    "action": "web_extract",
                    "url": "{{read_links.targets}}",
                    "extract": "title",
                },
                {
                    "id": "write_titles",
                    "action": "doc_write",
                    "path": "data/links.xlsx",
                    "mode": "column_update",
                    "sheet": "Links",
                    "column": "B",
                    "start_row": 2,
                    "value": "{{fetch_titles.values}}",
                },
            ],
        }
    )


def _plan_text_web_markdown() -> Plan:
    return Plan.model_validate(
        {
            "goal": "Extrair os links de data/notas.txt, visitar cada pagina e salvar um resumo em data/resumo.md",
            "steps": [
                {"id": "read_links", "action": "doc_read", "path": "data/notas.txt"},
                {
                    "id": "fetch_titles",
                    "action": "web_extract",
                    "url": "{{read_links.targets}}",
                    "extract": "title",
                },
                {
                    "id": "write_resumo",
                    "action": "doc_write",
                    "path": "data/resumo.md",
                    "mode": "overwrite",
                    "value": "{{fetch_titles.results}}",
                },
            ],
        }
    )


def _plan_pdf_web_csv() -> Plan:
    return Plan.model_validate(
        {
            "goal": "Ler os dominios citados em data/relatorio.pdf, consultar o titulo de cada site e exportar para data/resultado.csv",
            "steps": [
                {"id": "read_domains", "action": "doc_read", "path": "data/relatorio.pdf"},
                {
                    "id": "fetch_titles",
                    "action": "web_extract",
                    "url": "{{read_domains.targets}}",
                    "extract": "title",
                },
                {
                    "id": "write_csv",
                    "action": "doc_write",
                    "path": "data/resultado.csv",
                    "mode": "overwrite",
                    "value": "{{fetch_titles.results}}",
                },
            ],
        }
    )


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def plan_from_instruction(instruction: str) -> Plan | None:
    """Reconhece instrucoes didaticas conhecidas e retorna um plano deterministico."""
    if not isinstance(instruction, str) or not instruction.strip():
        return None
    text = _normalize(instruction)

    mentions_pdf = "pdf" in text
    mentions_csv = "csv" in text
    mentions_excel = any(token in text for token in ("excel", "xlsx", "planilha", "aba "))
    mentions_text = any(token in text for token in ("notas.txt", "txt", "markdown", ".md", "bloco de notas"))
    mentions_web = any(token in text for token in ("web", "site", "links", "url", "titulo", "pagina"))

    if mentions_pdf and (mentions_csv or mentions_web):
        return _plan_pdf_web_csv()
    if mentions_excel and mentions_web:
        return _plan_excel_web_excel()
    if mentions_text and mentions_web:
        return _plan_text_web_markdown()
    if any(token in text for token in ("demo", "treinamento", "escada", "comparativ", "notepad")):
        return build_training_demo_plan()
    return None


__all__ = ["build_training_demo_plan", "plan_from_instruction"]
