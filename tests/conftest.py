from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from src.autopilotlab.config import Settings


class FakeWebTool:
    """WebTool fake para testes/integracoes sem rede."""

    def __init__(self, titles: dict[str, str] | None = None) -> None:
        self.titles = titles or {}
        self.calls: list[str] = []

    def extract(self, url: str, *, extract: str = "title", css_selector: str | None = None, headless=None, timeout_ms=None) -> dict[str, Any]:
        self.calls.append(url)
        value = self.titles.get(url, f"Titulo de {url}")
        return {"url": url, "extract": extract, "value": value}


class FakeDesktopTool:
    def __init__(self, *, control_text: str = "") -> None:
        self.opened: list[dict[str, Any]] = []
        self.typed: list[dict[str, Any]] = []
        self.actions: list[dict[str, Any]] = []
        self.control_text = control_text

    def notify_or_open(self, *, path=None, display_path=None, message=None) -> dict[str, Any]:
        self.opened.append({"path": str(path) if path else None, "display_path": display_path, "message": message})
        return {"actions": ["alert"] if message else ["open"], "path": display_path, "message": message}

    def copy_paste_demo(self, text: str = "AutoPilotLab", pause: float | None = None) -> dict[str, Any]:
        self.typed.append({"text": text, "pause": pause})
        return {"action": "write_demo", "chars": len(text), "pause": pause}

    def desktop_action(
        self,
        action: str,
        *,
        window_title: str | None = None,
        control_name: str | None = None,
        automation_id: str | None = None,
        value: Any = None,
        path=None,
        display_path: str | None = None,
        allow_fallback: bool | None = None,
        pause: float | None = None,
        clear: bool = False,
    ) -> dict[str, Any]:
        record = {
            "action": action,
            "window_title": window_title,
            "control_name": control_name,
            "automation_id": automation_id,
            "value": value,
            "path": display_path or (str(path) if path else None),
            "allow_fallback": allow_fallback,
            "pause": pause,
            "clear": clear,
        }
        self.actions.append(record)
        if action == "read_control":
            text = str(self.control_text)
            return {
                "action": "read_control",
                "adapter": "fake",
                "window_title": window_title,
                "control_name": control_name or "",
                "value": text,
                "chars": len(text),
            }
        if action == "type_text":
            text = "" if value is None else str(value)
            self.typed.append({"text": text, "pause": pause, "window_title": window_title})
            return {"action": "type_text", "adapter": "fake", "window_title": window_title, "chars": len(text)}
        if action == "notify":
            return {"action": "notify", "adapter": "fake", "message": value, "displayed": True}
        if action == "open_app":
            return {
                "action": "open_app",
                "adapter": "fake",
                "app": value,
                "path": display_path or (getattr(path, "name", None) if path else None),
                "started": True,
            }
        if action == "click_control":
            return {
                "action": "click_control",
                "adapter": "fake",
                "window_title": window_title,
                "control_name": control_name or automation_id or "",
                "via": "fake",
            }
        return {"action": action, "adapter": "fake"}


class FakePlanner:
    def __init__(self, plan=None) -> None:
        self.plan = plan
        self.instructions: list[str] = []

    def generate_plan(self, instruction: str):
        self.instructions.append(instruction)
        if isinstance(self.plan, Exception):
            raise self.plan
        return self.plan


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def settings(workspace: Path) -> Settings:
    return Settings(workspace_dir=workspace, llm_api_key=None)
