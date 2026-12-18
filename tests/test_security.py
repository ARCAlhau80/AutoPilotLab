from __future__ import annotations

import logging
import re
from pathlib import Path

from src.autopilotlab.logging_config import JsonFormatter

ROOT = Path(__file__).resolve().parent.parent

_FORBIDDEN_PATTERNS = [
    re.compile(r"[A-Za-z]:" + r"\\" + r"Users" + r"\\", re.IGNORECASE),
    re.compile(r"/home/[A-Za-z0-9_.-]+/"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"gho_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*" + "PRIVATE KEY-----"),
]


def _tracked_like_files() -> list[Path]:
    candidates: list[Path] = []
    for name in ["README.md", "opencode.json", ".env.example", ".gitignore", "pyproject.toml", "requirements.txt"]:
        path = ROOT / name
        if path.is_file():
            candidates.append(path)
    for folder in ["src", "examples", "specs", "tests", ".vscode", ".github"]:
        base = ROOT / folder
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".py", ".json", ".md", ".yml", ".yaml", ".toml", ".txt"}:
                if "node_modules" in path.parts or "__pycache__" in path.parts:
                    continue
                candidates.append(path)
    return candidates


def test_repository_has_no_personal_paths_or_real_secret_patterns() -> None:
    offenders: list[str] = []
    for path in _tracked_like_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern in _FORBIDDEN_PATTERNS:
            match = pattern.search(text)
            if match:
                offenders.append(f"{path.relative_to(ROOT)}: {match.group(0)[:40]}")
    assert offenders == []


def test_no_user_name_in_published_files() -> None:
    user_name = "AR " + "CALHAU"
    offenders = []
    for path in _tracked_like_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
        except OSError:
            continue
        if user_name.lower() in text:
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_json_formatter_redacts_secrets() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="autopilotlab.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="api_key=supersecret123 " + "C:" + "\\" + "Users" + "\\alguem\\arquivo.txt",
        args=(),
        exc_info=None,
    )
    record.event = "teste"
    output = formatter.format(record)
    assert "supersecret123" not in output
    assert ("C:" + "\\" + "Users") not in output
    assert "teste" in output
