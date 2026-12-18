"""Planner: converte instrucao em linguagem natural em plano JSON validado via LLM."""

from __future__ import annotations

import json
import re
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx
from pydantic import ValidationError

from .config import Settings
from .schemas import ActionType, Plan


class PlannerError(Exception):
    """Erro ao gerar ou validar o plano."""


class PlannerConfigError(PlannerError):
    """Configuracao de LLM ausente ou invalida."""


class PlannerUnavailableError(PlannerError):
    """LLM local (ex.: Ollama) ou remoto indisponivel no momento."""


class PlanValidationError(PlannerError):
    """Saida do LLM nao corresponde ao schema Plan."""


class LLMClient(Protocol):
    def chat(self, messages: list[dict[str, str]]) -> str: ...


def build_system_prompt() -> str:
    actions = "\n".join(f"- {action.value}" for action in ActionType)
    return (
        "Voce e um planejador de automacao RPA educacional. Converta a instrucao do usuario "
        "em um plano JSON ESTRITO, sem texto extra, no formato:\n"
        '{"goal": "objetivo curto", "steps": [{"id": "opcional_alfanumerico", "action": "...", ...}]}\n\n'
        "Acoes permitidas:\n"
        f"{actions}\n\n"
        "Regras obrigatorias:\n"
        "1. Use caminhos RELATIVOS dentro do workspace (ex.: data/links.xlsx). Nunca use caminhos absolutos ou '..'.\n"
        "2. doc_read: path + opcionais sheet, column, start_row, pattern, section.\n"
        "3. web_extract: url (http/https ou dominio) + extract = title|h1|text|css_selector + css_selector se preciso.\n"
        "   Para iterar sobre alvos lidos em um passo anterior use url: \"{{id_do_passo.targets}}\".\n"
        "4. doc_write: path + mode = overwrite|append|column_update + value + opcionais sheet, column, row, start_row.\n"
        "   Para gravar resultados de web_extract use value: \"{{id_web.values}}\".\n"
        "   PDF e somente leitura: se pedirem saida em PDF, grave em .md/.txt/.csv/.json/.xlsx.\n"
        "5. desktop_notify_or_open: path e/ou message.\n"
        "6. desktop_copy_paste_demo: value (texto) e pause opcional.\n"
        "7. desktop_action: desktop_action = open_app|click_control|type_text|read_control|notify.\n"
        "   Campos: window_title (regex do titulo), control_name ou automation_id, value, path (opcional em open_app), allow_fallback (bool), pause.\n"
        "   Ex.: {\"action\": \"desktop_action\", \"desktop_action\": \"notify\", \"value\": \"Automacao concluida!\"}.\n"
        "   O DesktopRouter tenta UIA (pywinauto) primeiro e, se allow_fallback=true, cai para PyAutoGUI.\n"
        "8. Nunca inclua senhas, tokens, chaves de API ou credenciais nos parametros.\n"
        "9. Responda SOMENTE com o objeto JSON, sem markdown."
    )


def extract_json_object(text: str) -> dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        raise PlanValidationError("Resposta vazia do LLM.")
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise PlanValidationError("O LLM nao retornou um objeto JSON valido.") from None
        try:
            data = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise PlanValidationError("O LLM nao retornou um objeto JSON valido.") from exc
    if not isinstance(data, dict):
        raise PlanValidationError("O plano deve ser um objeto JSON.")
    return data


class OpenAICompatibleClient:
    """Cliente HTTP para endpoints OpenAI-compatible (Ollama, KingIA, OpenRouter, etc.)."""

    def __init__(self, *, base_url: str, api_key: str | None, model: str, timeout_seconds: float = 60.0) -> None:
        parsed = urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise PlannerConfigError("AUTOPILOT_LLM_BASE_URL invalida (use http ou https).")
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def chat(self, messages: list[dict[str, str]]) -> str:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0,
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise PlannerUnavailableError("Tempo esgotado ao contatar o provedor LLM.") from exc
        except httpx.HTTPStatusError as exc:
            raise PlannerUnavailableError(
                f"Provedor LLM respondeu com status {exc.response.status_code}."
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise PlannerUnavailableError("Nao foi possivel contatar o provedor LLM configurado.") from exc
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise PlannerError("Resposta do provedor LLM em formato inesperado.") from exc
        if not isinstance(content, str):
            raise PlannerError("Resposta do provedor LLM sem conteudo textual.")
        return content


class LLMPlanner:
    """Gera Plan validado a partir de linguagem natural."""

    def __init__(self, settings: Settings, *, client: LLMClient | None = None) -> None:
        self.settings = settings
        self.client = client or OpenAICompatibleClient(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )

    def generate_plan(self, instruction: str) -> Plan:
        if not isinstance(instruction, str) or not instruction.strip():
            raise PlanValidationError("A instrucao nao pode ser vazia.")
        messages = [
            {"role": "system", "content": build_system_prompt()},
            {"role": "user", "content": instruction.strip()[:4000]},
        ]
        raw = self.client.chat(messages)
        data = extract_json_object(raw)
        try:
            return Plan.model_validate(data)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(str(part) for part in err.get('loc', []))}: {err.get('msg', 'invalido')}"
                for err in exc.errors(include_url=False, include_input=False, include_context=False)
            )
            raise PlanValidationError(f"Plano gerado pelo LLM e invalido: {details}") from exc
