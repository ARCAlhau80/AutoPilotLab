"""Fallback cego da escada desktop usando PyAutoGUI.

Regras de seguranca: FAILSAFE = True e PAUSE = 0.5 sao sempre reaplicados ao
carregar o modulo (import lazy). Ideal para alertas, atalhos e digitacao quando
nao ha arvore de acessibilidade disponivel.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from .base import (
    DesktopAdapter,
    DesktopError,
    DesktopFallbackUnsupportedError,
    DesktopUnavailableError,
    DesktopWindowNotFoundError,
)


class PyAutoGuiDesktopAdapter(DesktopAdapter):
    """Nivel 3 da escada: fallback cego (sem enxergar controles)."""

    name = "pyautogui"
    FAILSAFE = True
    PAUSE = 0.5

    def __init__(self, *, hotkey_pause: float = 0.5) -> None:
        # PAUSE e fixado em 0.5 (requisito de seguranca do fallback).
        self.hotkey_pause = max(0.0, min(float(hotkey_pause), 5.0))

    def _load(self):
        try:
            import pyautogui  # type: ignore
        except Exception as exc:  # noqa: BLE001 - import falha sem display/GUI
            raise DesktopUnavailableError(
                "PyAutoGUI indisponivel neste ambiente (requer interface grafica)."
            ) from exc
        pyautogui.FAILSAFE = self.FAILSAFE
        pyautogui.PAUSE = self.PAUSE
        return pyautogui

    def notify(self, message: str, *, title: str = "AutoPilotLab") -> dict[str, Any]:
        pyautogui = self._load()
        safe_message = (str(message) if message is not None else "AutoPilotLab")[:1000]
        safe_title = (title or "AutoPilotLab")[:120]
        try:
            pyautogui.alert(text=safe_message, title=safe_title)
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel exibir o alerta via PyAutoGUI.") from exc
        return {
            "action": "notify",
            "adapter": self.name,
            "title": safe_title,
            "message": safe_message,
            "displayed": True,
        }

    def open_app(
        self,
        app: str,
        *,
        path: Path | None = None,
        window_title: str | None = None,
    ) -> dict[str, Any]:
        # Garante que o fallback so roda onde o PyAutoGUI consegue operar.
        self._load()
        app_name = (app or "").strip()
        if not app_name:
            raise DesktopError("Informe o aplicativo (app) para open_app.")
        command = [app_name]
        if path is not None:
            command.append(str(path))
        try:
            proc = subprocess.Popen(command)  # noqa: S603 - comando allowlisted pelo plano
        except OSError as exc:
            raise DesktopError("Nao foi possivel abrir o aplicativo no fallback PyAutoGUI.") from exc
        result: dict[str, Any] = {
            "action": "open_app",
            "adapter": self.name,
            "app": app_name,
            "path": path.name if path else None,
            "started": True,
            "pid": proc.pid,
            "fallback": "blind",
        }
        if window_title:
            try:
                focused = self.focus(window_title)
                result["focused"] = bool(focused.get("focused"))
            except DesktopError:
                result["focused"] = False
        return result

    def focus(self, window_title: str) -> dict[str, Any]:
        self._load()
        pattern_text = (window_title or "").strip()
        if not pattern_text:
            raise DesktopWindowNotFoundError("Informe window_title para focar a janela.")
        try:
            pattern = re.compile(pattern_text)
        except re.error as exc:
            raise DesktopError("window_title contem regex invalido.") from exc
        try:
            import pygetwindow  # type: ignore
        except Exception:  # noqa: BLE001 - disponivel tipicamente apenas no Windows
            return {
                "action": "focus",
                "adapter": self.name,
                "window_title": pattern_text,
                "focused": False,
                "note": "Fallback cego: foque a janela manualmente (pygetwindow indisponivel).",
            }
        try:
            titles = [title for title in pygetwindow.getAllTitles() if title]
        except Exception:  # noqa: BLE001
            titles = []
        matched = next((title for title in titles if pattern.search(title)), None)
        if matched is None:
            raise DesktopWindowNotFoundError("Janela nao encontrada no fallback PyAutoGUI.")
        try:
            windows = pygetwindow.getWindowsWithTitle(matched)
            if windows:
                windows[0].activate()
        except Exception:  # noqa: BLE001 - activate pode falhar em alguns gerenciadores
            pass
        return {
            "action": "focus",
            "adapter": self.name,
            "window_title": pattern_text,
            "matched": matched[:120],
            "focused": True,
            "fallback": "blind",
        }

    def type_text(
        self,
        window_title: str,
        text: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
        clear: bool = False,
        pause: float | None = None,
    ) -> dict[str, Any]:
        pyautogui = self._load()
        focused = False
        if window_title:
            try:
                focus_result = self.focus(window_title)
                focused = bool(focus_result.get("focused"))
            except DesktopError:
                focused = False
        safe_text = "" if text is None else str(text)
        interval = 0.05 if pause is None else max(0.0, min(float(pause), 0.5))
        try:
            if clear:
                pyautogui.hotkey("ctrl", "a")
                pyautogui.press("backspace")
            lines = safe_text.split("\n")
            for index, line in enumerate(lines):
                if line:
                    pyautogui.write(line, interval=interval)
                if index < len(lines) - 1:
                    pyautogui.press("enter")
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel digitar via fallback PyAutoGUI.") from exc
        return {
            "action": "type_text",
            "adapter": self.name,
            "window_title": window_title,
            "chars": len(safe_text),
            "clear": bool(clear),
            "focused": focused,
            "fallback": "blind",
        }

    def click(
        self,
        window_title: str,
        control_name: str | None = None,
        *,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        pyautogui = self._load()
        focused = False
        if window_title:
            try:
                focus_result = self.focus(window_title)
                focused = bool(focus_result.get("focused"))
            except DesktopError:
                focused = False
        try:
            # Fallback cego: clica na posicao atual do cursor (sem coordenadas de controle).
            pyautogui.click()
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel clicar via fallback PyAutoGUI.") from exc
        return {
            "action": "click",
            "adapter": self.name,
            "window_title": window_title,
            "control_name": control_name or automation_id or "",
            "focused": focused,
            "fallback": "blind_click_at_cursor",
        }

    def read_text(
        self,
        window_title: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        raise DesktopFallbackUnsupportedError(
            "PyAutoGUI (fallback cego) nao le a arvore de controles; use UIA no Windows."
        )

    def list_controls(self, window_title: str) -> dict[str, Any]:
        return {
            "action": "list_controls",
            "adapter": self.name,
            "window_title": window_title,
            "controls": [],
            "count": 0,
            "note": "Fallback PyAutoGUI nao lista controles (cego).",
        }

    def hotkey(self, *keys: str) -> dict[str, Any]:
        """Atalho de teclado global (ex.: hotkey('ctrl', 's'))."""
        pyautogui = self._load()
        clean_keys = [str(key) for key in keys if str(key).strip()]
        if not clean_keys:
            raise DesktopError("Informe ao menos uma tecla para o atalho.")
        try:
            pyautogui.hotkey(*clean_keys)
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel executar o atalho via PyAutoGUI.") from exc
        return {"action": "hotkey", "adapter": self.name, "keys": clean_keys}


__all__ = ["PyAutoGuiDesktopAdapter"]
