"""Configuracao centralizada — todo segredo vem de variaveis de ambiente."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def load_dotenv(path: Path, *, override: bool = False) -> None:
    """Carrega pares KEY=VALUE de um arquivo .env local sem expor o conteudo."""
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not _ENV_KEY_RE.match(key):
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if override or key not in os.environ:
            os.environ[key] = value


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_float(name: str, default: float, *, minimum: float | None = None, maximum: float | None = None) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    if minimum is not None and value < minimum:
        return default
    if maximum is not None and value > maximum:
        return default
    return value


def _env_int(name: str, default: int, *, minimum: int | None = None, maximum: int | None = None) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    if minimum is not None and value < minimum:
        return default
    if maximum is not None and value > maximum:
        return default
    return value


def _validate_base_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("AUTOPILOT_LLM_BASE_URL deve ser uma URL http(s) valida.")
    return value.rstrip("/")


@dataclass(frozen=True)
class Settings:
    """Configuracao imutavel da aplicacao."""

    workspace_dir: Path
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str | None = field(default=None, repr=False)
    llm_model: str = "qwen2.5:7b"
    llm_timeout_seconds: float = 60.0
    headless: bool = False
    web_timeout_ms: int = 15000
    desktop_pause: float = 0.2
    desktop_allow_fallback: bool = True
    allow_private_urls: bool = False
    max_read_chars: int = 20000
    log_level: str = "INFO"
    llm_optional: bool = True

    @classmethod
    def from_env(cls, workspace_dir: str | Path | None = None, *, load_env_file: bool = True) -> "Settings":
        if workspace_dir is not None:
            workspace = Path(workspace_dir).expanduser()
        else:
            workspace = Path(os.environ.get("AUTOPILOT_WORKSPACE", ".")).expanduser()
        workspace = workspace.resolve()
        if load_env_file:
            load_dotenv(workspace / ".env")
            load_dotenv(Path.cwd() / ".env")

        base_url = (
            os.environ.get("AUTOPILOT_LLM_BASE_URL")
            or os.environ.get("LLM_BASE_URL")
            or "http://localhost:11434/v1"
        ).strip()
        base_url = _validate_base_url(base_url)

        api_key_raw = (
            os.environ.get("AUTOPILOT_LLM_API_KEY")
            or os.environ.get("LLM_API_KEY")
            or ""
        ).strip()
        api_key = api_key_raw or None

        model = (
            os.environ.get("AUTOPILOT_LLM_MODEL")
            or os.environ.get("LLM_MODEL")
            or "qwen2.5:7b"
        ).strip()

        return cls(
            workspace_dir=workspace,
            llm_base_url=base_url,
            llm_api_key=api_key,
            llm_model=model or "qwen2.5:7b",
            llm_timeout_seconds=_env_float("AUTOPILOT_LLM_TIMEOUT", 60.0, minimum=1.0, maximum=300.0),
            headless=_env_bool("AUTOPILOT_HEADLESS", False),
            web_timeout_ms=_env_int("AUTOPILOT_WEB_TIMEOUT_MS", 15000, minimum=500, maximum=120000),
            desktop_pause=_env_float("AUTOPILOT_DESKTOP_PAUSE", 0.2, minimum=0.0, maximum=5.0),
            desktop_allow_fallback=_env_bool("AUTOPILOT_DESKTOP_ALLOW_FALLBACK", True),
            allow_private_urls=_env_bool("AUTOPILOT_ALLOW_PRIVATE_URLS", False),
            max_read_chars=_env_int("AUTOPILOT_MAX_READ_CHARS", 20000, minimum=100, maximum=500000),
            log_level=(os.environ.get("AUTOPILOT_LOG_LEVEL") or "INFO").strip().upper(),
            llm_optional=_env_bool("AUTOPILOT_LLM_OPTIONAL", True),
        )
