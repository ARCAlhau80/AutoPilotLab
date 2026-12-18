"""Escada de automacao desktop: contrato, UIA (pywinauto), fallback PyAutoGUI e router."""

from .base import (
    DesktopAdapter,
    DesktopControlNotFoundError,
    DesktopError,
    DesktopFallbackUnsupportedError,
    DesktopUnavailableError,
    DesktopWindowNotFoundError,
)
from .pyautogui_adapter import PyAutoGuiDesktopAdapter
from .registry import FALLBACK_LOG_MESSAGE, DesktopRouter
from .uia_adapter import UiaDesktopAdapter

__all__ = [
    "DesktopAdapter",
    "DesktopControlNotFoundError",
    "DesktopError",
    "DesktopFallbackUnsupportedError",
    "DesktopRouter",
    "DesktopUnavailableError",
    "DesktopWindowNotFoundError",
    "FALLBACK_LOG_MESSAGE",
    "PyAutoGuiDesktopAdapter",
    "UiaDesktopAdapter",
]
