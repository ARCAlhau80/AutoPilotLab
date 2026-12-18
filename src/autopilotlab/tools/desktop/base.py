"""Contrato base da escada de automacao desktop (UIA -> fallback PyAutoGUI)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class DesktopError(Exception):
    """Erro base da automacao desktop."""


class DesktopUnavailableError(DesktopError):
    """Adapter/dependencia indisponivel no ambiente (ex.: sem display ou sem pywinauto)."""


class DesktopWindowNotFoundError(DesktopError):
    """Janela alvo nao encontrada."""


class DesktopControlNotFoundError(DesktopError):
    """Controle UIA nao encontrado na arvore da janela."""


class DesktopFallbackUnsupportedError(DesktopError):
    """Operacao nao suportada pelo fallback cego (ex.: ler arvore de controles)."""


class DesktopAdapter(ABC):
    """Interface comum para adapters desktop (UIA e fallback PyAutoGUI)."""

    name: str = "base"

    @abstractmethod
    def open_app(
        self,
        app: str,
        *,
        path: Path | None = None,
        window_title: str | None = None,
    ) -> dict[str, Any]:
        """Abre um aplicativo, opcionalmente com um arquivo, e retorna metadados."""

    @abstractmethod
    def focus(self, window_title: str) -> dict[str, Any]:
        """Traz a janela correspondente ao titulo/regex para foco."""

    @abstractmethod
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
        """Digita texto na janela/controle informado."""

    @abstractmethod
    def click(
        self,
        window_title: str,
        control_name: str | None = None,
        *,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        """Aciona um controle (por nome ou automation_id) na janela informada."""

    @abstractmethod
    def read_text(
        self,
        window_title: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        """Le o texto de um controle (ou do primeiro controle editavel) da janela."""

    def list_controls(self, window_title: str) -> dict[str, Any]:
        """Lista controles expostos pela arvore de acessibilidade."""
        raise DesktopUnavailableError(f"{self.name} nao lista controles neste ambiente.")

    def notify(self, message: str, *, title: str = "AutoPilotLab") -> dict[str, Any]:
        """Exibe um alerta visual para o usuario."""
        raise DesktopUnavailableError(f"{self.name} nao exibe alertas visuais.")


__all__ = [
    "DesktopAdapter",
    "DesktopControlNotFoundError",
    "DesktopError",
    "DesktopFallbackUnsupportedError",
    "DesktopUnavailableError",
    "DesktopWindowNotFoundError",
]
