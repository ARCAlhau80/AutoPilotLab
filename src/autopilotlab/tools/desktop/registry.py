"""DesktopRouter: tenta UIA primeiro e cai para o fallback PyAutoGUI."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ...logging_config import get_logger
from .base import DesktopAdapter, DesktopError
from .pyautogui_adapter import PyAutoGuiDesktopAdapter
from .uia_adapter import UiaDesktopAdapter

FALLBACK_LOG_MESSAGE = "[DESKTOP] UIA não encontrou o controle -> usando fallback PyAutoGUI."


class DesktopRouter(DesktopAdapter):
    """Orquestra a escada desktop: UIA (Nivel 1) -> PyAutoGUI (Nivel 3)."""

    name = "router"

    def __init__(
        self,
        *,
        uia_adapter: DesktopAdapter | None = None,
        pyautogui_adapter: DesktopAdapter | None = None,
        default_allow_fallback: bool = True,
        logger: logging.Logger | None = None,
    ) -> None:
        self.uia = uia_adapter if uia_adapter is not None else UiaDesktopAdapter()
        self.pyautogui = (
            pyautogui_adapter if pyautogui_adapter is not None else PyAutoGuiDesktopAdapter()
        )
        self.default_allow_fallback = bool(default_allow_fallback)
        self.logger = logger or get_logger("autopilotlab.desktop")
        self.fallback_events: list[dict[str, Any]] = []

    def _log_fallback(self, operation: str, reason: Exception) -> None:
        event = {
            "event": "desktop_fallback",
            "operation": operation,
            "from_adapter": self.uia.name,
            "to_adapter": self.pyautogui.name,
            "reason_type": type(reason).__name__,
        }
        self.fallback_events.append(event)
        # Mensagem exata pedida na especificacao da escada desktop.
        self.logger.warning(FALLBACK_LOG_MESSAGE, extra=event)

    def _dispatch(self, operation: str, *args: Any, allow_fallback: bool | None = None, **kwargs: Any) -> Any:
        allow = self.default_allow_fallback if allow_fallback is None else bool(allow_fallback)
        try:
            return getattr(self.uia, operation)(*args, **kwargs)
        except DesktopError as exc:
            if not allow:
                raise
            self._log_fallback(operation, exc)
            return getattr(self.pyautogui, operation)(*args, **kwargs)

    def open_app(
        self,
        app: str,
        *,
        path: Path | None = None,
        window_title: str | None = None,
        allow_fallback: bool | None = None,
    ) -> dict[str, Any]:
        return self._dispatch(
            "open_app",
            app,
            path=path,
            window_title=window_title,
            allow_fallback=allow_fallback,
        )

    def focus(self, window_title: str, *, allow_fallback: bool | None = None) -> dict[str, Any]:
        return self._dispatch("focus", window_title, allow_fallback=allow_fallback)

    def type_text(
        self,
        window_title: str,
        text: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
        clear: bool = False,
        pause: float | None = None,
        allow_fallback: bool | None = None,
    ) -> dict[str, Any]:
        return self._dispatch(
            "type_text",
            window_title,
            text,
            control_name=control_name,
            automation_id=automation_id,
            clear=clear,
            pause=pause,
            allow_fallback=allow_fallback,
        )

    def click(
        self,
        window_title: str,
        control_name: str | None = None,
        *,
        automation_id: str | None = None,
        allow_fallback: bool | None = None,
    ) -> dict[str, Any]:
        return self._dispatch(
            "click",
            window_title,
            control_name,
            automation_id=automation_id,
            allow_fallback=allow_fallback,
        )

    def read_text(
        self,
        window_title: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
        allow_fallback: bool | None = None,
    ) -> dict[str, Any]:
        return self._dispatch(
            "read_text",
            window_title,
            control_name=control_name,
            automation_id=automation_id,
            allow_fallback=allow_fallback,
        )

    def list_controls(
        self,
        window_title: str,
        *,
        allow_fallback: bool | None = None,
    ) -> dict[str, Any]:
        return self._dispatch("list_controls", window_title, allow_fallback=allow_fallback)

    def notify(self, message: str, *, title: str = "AutoPilotLab") -> dict[str, Any]:
        # Alertas visuais sao responsabilidade do fallback PyAutoGUI por design.
        return self.pyautogui.notify(message, title=title)


__all__ = ["DesktopRouter", "FALLBACK_LOG_MESSAGE"]
