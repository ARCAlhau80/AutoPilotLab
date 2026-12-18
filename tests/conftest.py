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
    def __init__(self) -> None:
        self.opened: list[dict[str, Any]] = []
        self.typed: list[dict[str, Any]] = []

    def notify_or_open(self, *, path=None, display_path=None, message=None) -> dict[str, Any]:
        self.opened.append({"path": str(path) if path else None, "display_path": display_path, "message": message})
        return {"actions": ["alert"] if message else ["open"], "path": display_path, "message": message}

    def copy_paste_demo(self, text: str = "AutoPilotLab", pause: float | None = None) -> dict[str, Any]:
        self.typed.append({"text": text, "pause": pause})
        return {"action": "write_demo", "chars": len(text), "pause": pause}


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
