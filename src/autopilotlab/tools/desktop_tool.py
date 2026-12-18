"""Ferramenta desktop com PyAutoGUI (FAILSAFE=True) + abertura segura de arquivos."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from .web_tool import ToolUnavailableError


class DesktopToolError(Exception):
    """Erro da automacao desktop."""


class DesktopTool:
    """Notificacoes/abertura de arquivos e demo de digitacao com PyAutoGUI."""

    def __init__(self, *, default_pause: float = 0.2) -> None:
        self.default_pause = default_pause

    def _load_pyautogui(self, pause: float | None = None):
        try:
            import pyautogui  # type: ignore
        except Exception as exc:  # noqa: BLE001 - import pode falhar sem display
            raise ToolUnavailableError(
                "PyAutoGUI indisponivel neste ambiente (requer interface grafica)."
            ) from exc
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = self.default_pause if pause is None else max(0.0, min(float(pause), 5.0))
        return pyautogui

    def notify_or_open(
        self,
        *,
        path: Path | None = None,
        display_path: str | None = None,
        message: str | None = None,
    ) -> dict[str, Any]:
        actions: list[str] = []
        if message:
            pyautogui = self._load_pyautogui()
            pyautogui.alert(text=message, title="AutoPilotLab")
            actions.append("alert")
        if path is not None:
            if not path.is_file():
                raise DesktopToolError("Arquivo nao encontrado para abrir.")
            if sys.platform.startswith("win"):
                os.startfile(str(path))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.run(["open", str(path)], check=False)
            else:
                subprocess.run(["xdg-open", str(path)], check=False)
            actions.append("open")
        if not actions:
            raise DesktopToolError("Informe path ou message para a acao desktop.")
        return {"actions": actions, "path": display_path or (path.name if path else None), "message": message}

    def copy_paste_demo(self, text: str = "AutoPilotLab", pause: float | None = None) -> dict[str, Any]:
        pyautogui = self._load_pyautogui(pause)
        safe_text = (text or "AutoPilotLab")[:200]
        interval = max(0.0, min(float(pyautogui.PAUSE), 0.5))
        pyautogui.write(safe_text, interval=interval)
        return {"action": "write_demo", "chars": len(safe_text), "pause": pyautogui.PAUSE}
