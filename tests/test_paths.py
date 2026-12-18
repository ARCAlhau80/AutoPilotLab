from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.autopilotlab.paths import (
    WorkspacePathError,
    redact_text,
    relative_display,
    resolve_workspace_path,
    safe_error_message,
)


def test_resolve_relative_path(tmp_path: Path) -> None:
    target = tmp_path / "data" / "notas.txt"
    target.parent.mkdir(parents=True)
    target.write_text("ok", encoding="utf-8")
    resolved = resolve_workspace_path(tmp_path, "data/notas.txt", must_exist=True)
    assert resolved == target.resolve()
    assert relative_display(tmp_path, resolved) == "data/notas.txt"


def test_reject_absolute_path(tmp_path: Path) -> None:
    with pytest.raises(WorkspacePathError):
        resolve_workspace_path(tmp_path, r"C:\Windows\win.ini")
    with pytest.raises(WorkspacePathError):
        resolve_workspace_path(tmp_path, "/etc/passwd")


@pytest.mark.parametrize("raw", ["../secret.txt", "data/../../secret.txt", "..\\secret.txt", ".", ""])
def test_reject_traversal_and_empty(tmp_path: Path, raw: str) -> None:
    with pytest.raises(WorkspacePathError):
        resolve_workspace_path(tmp_path, raw)


def test_symlink_escape_blocked(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside_autopilotlab.txt"
    outside.write_text("secret", encoding="utf-8")
    inside = tmp_path / "link.txt"
    try:
        os.symlink(outside, inside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink nao disponivel neste ambiente")
    with pytest.raises(WorkspacePathError):
        resolve_workspace_path(tmp_path, "link.txt", must_exist=True)


def test_redact_text_hides_paths_and_tokens(tmp_path: Path) -> None:
    fake_gh = "ghp_" + "abcdefghijklmnopqrstuvwx"
    raw = (
        f"falha em {tmp_path / 'arquivo.txt'} api_key=abcd1234 "
        "Authorization: Bearer abcdefgh12345678 sk-supersecret123456 " + fake_gh
    )
    redacted = redact_text(raw, workspace=tmp_path)
    assert str(tmp_path) not in redacted
    assert "abcd1234" not in redacted
    assert "abcdefgh12345678" not in redacted
    assert "sk-supersecret123456" not in redacted
    assert fake_gh not in redacted


def test_safe_error_message_truncates(tmp_path: Path) -> None:
    message = safe_error_message(RuntimeError("x" * 1000), tmp_path, limit=50)
    assert len(message) <= 53
    assert message.endswith("...")
