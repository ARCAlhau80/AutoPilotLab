"""Utilitarios de seguranca: confinamento de caminhos e redacao de segredos."""

from __future__ import annotations

import re
import os
from pathlib import Path


class WorkspacePathError(ValueError):
    """Caminho fora do workspace ou invalido."""


_HOME_WINDOWS_RE = re.compile(r"[A-Za-z]:\\Users\\[^\\\s\"']+", re.IGNORECASE)
_HOME_POSIX_RE = re.compile(r"/home/[^/\s\"']+")
_BEARER_RE = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-]{8,}")
_KEYVAL_RE = re.compile(r"(?i)\b(api[_-]?key|token|secret|password|senha|authorization)\b\s*[=:]\s*[\"']?[^\s,;\"']+[\"']?")
_PREFIX_SECRET_PATTERNS = [
    re.compile(r"\b(?:sk|pk)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{12,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
]


def redact_text(text: str, workspace: Path | None = None) -> str:
    """Remove segredos e caminhos pessoais de mensagens antes de logar/retornar."""
    if not text:
        return text
    result = str(text)
    if workspace is not None:
        try:
            result = result.replace(str(workspace.resolve()), "<workspace>")
        except OSError:
            pass
    home = str(Path.home())
    if home and home not in (".", "/", "\\"):
        result = result.replace(home, "~")
    result = _HOME_WINDOWS_RE.sub("~", result)
    result = _HOME_POSIX_RE.sub("~", result)
    result = _BEARER_RE.sub(lambda m: f"{m.group(1)} [REDACTED]", result)
    result = _KEYVAL_RE.sub(lambda m: f"{m.group(1)}=[REDACTED]", result)
    for pattern in _PREFIX_SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def safe_error_message(exc: BaseException, workspace: Path | None = None, *, limit: int = 400) -> str:
    """Mensagem de erro sanitizada para retornar a API/CLI."""
    message = redact_text(str(exc).strip() or type(exc).__name__, workspace)
    message = re.sub(r"0x[0-9a-fA-F]{6,}", "0x***", message)
    if len(message) > limit:
        message = message[:limit] + "..."
    return message


def resolve_workspace_path(workspace: Path, raw_path: str, *, must_exist: bool = False) -> Path:
    """Resolve um caminho relativo confinado ao workspace (bloqueia traversal e absolutos)."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise WorkspacePathError("Informe um caminho de arquivo relativo dentro do workspace.")
    cleaned = raw_path.strip()
    if "\x00" in cleaned:
        raise WorkspacePathError("Caminho invalido.")
    candidate = Path(cleaned)
    if candidate.is_absolute() or candidate.drive or cleaned.startswith(("/", "\\")):
        raise WorkspacePathError("Use um caminho relativo dentro do workspace.")
    if cleaned in (".", "./") or candidate == Path("."):
        raise WorkspacePathError("Informe um caminho de arquivo valido.")
    root = workspace.resolve()
    try:
        resolved = (root / candidate).resolve()
    except (OSError, RuntimeError) as exc:
        raise WorkspacePathError("Nao foi possivel resolver o caminho informado.") from exc
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise WorkspacePathError("Caminho fora do workspace nao e permitido.") from exc
    if must_exist and not resolved.is_file():
        raise WorkspacePathError("Arquivo nao encontrado no workspace.")
    return resolved


def relative_display(workspace: Path, path: Path) -> str:
    """Retorna caminho relativo POSIX sem expor o caminho absoluto do usuario."""
    try:
        return path.resolve().relative_to(workspace.resolve()).as_posix()
    except (ValueError, OSError):
        return path.name


def ensure_within_workspace(workspace: Path, path: Path) -> Path:
    """Garante que um Path ja resolvido permanece dentro do workspace."""
    root = workspace.resolve()
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise WorkspacePathError("Caminho fora do workspace nao e permitido.") from exc
    return resolved
