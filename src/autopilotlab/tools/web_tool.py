"""Ferramenta web baseada em Playwright com validacao de URL (anti-SSRF basica)."""

from __future__ import annotations

import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urlparse, urlunparse


class WebToolError(Exception):
    """Erro generico da automacao web."""


class WebSecurityError(WebToolError):
    """URL bloqueada por politica de seguranca."""


class ToolUnavailableError(Exception):
    """Dependencia opcional indisponivel no ambiente."""


_HOST_RE = re.compile(r"^(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}(?::\d{1,5})?(?:/.*)?$")


def normalize_url(raw_url: str) -> str:
    """Normaliza URLs: aceita http/https e dominios sem esquema (assume https)."""
    if not isinstance(raw_url, str):
        raise WebSecurityError("URL invalida.")
    cleaned = raw_url.strip()
    if not cleaned or len(cleaned) > 2048 or any(ch in cleaned for ch in ("\n", "\r", "\x00", " ")):
        raise WebSecurityError("URL invalida.")
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", cleaned):
        if not _HOST_RE.match(cleaned):
            raise WebSecurityError("URL invalida.")
        cleaned = "https://" + cleaned
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https"):
        raise WebSecurityError("Apenas URLs http/https sao permitidas.")
    if parsed.username or parsed.password:
        raise WebSecurityError("URLs com credenciais embutidas nao sao permitidas.")
    if not parsed.hostname:
        raise WebSecurityError("URL sem host valido.")
    try:
        parsed.port
    except ValueError as exc:
        raise WebSecurityError("Porta invalida na URL.") from exc
    return urlunparse(parsed._replace(fragment=""))


def _is_forbidden_ip(ip: ipaddress._BaseAddress) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_url(raw_url: str, *, allow_private: bool = False) -> str:
    """Valida URL e bloqueia hosts privados/loopback por padrao (anti-SSRF)."""
    normalized = normalize_url(raw_url)
    host = urlparse(normalized).hostname or ""
    lowered = host.lower().rstrip(".")
    if not allow_private:
        if lowered == "localhost" or lowered.endswith(".localhost") or lowered.endswith(".local"):
            raise WebSecurityError(
                "URLs para localhost/rede privada sao bloqueadas por padrao. "
                "Defina AUTOPILOT_ALLOW_PRIVATE_URLS=true apenas em aulas locais."
            )
        try:
            literal_ip = ipaddress.ip_address(lowered)
        except ValueError:
            literal_ip = None
        if literal_ip is not None:
            if _is_forbidden_ip(literal_ip):
                raise WebSecurityError("URLs para enderecos IP privados/loopback nao sao permitidas.")
        else:
            try:
                infos = socket.getaddrinfo(lowered, None, type=socket.SOCK_STREAM)
            except OSError:
                # deixa a navegacao reportar indisponibilidade de rede
                infos = []
            for info in infos:
                address = info[4][0]
                try:
                    resolved_ip = ipaddress.ip_address(address)
                except ValueError:
                    continue
                if _is_forbidden_ip(resolved_ip):
                    raise WebSecurityError("URL resolve para endereco privado/loopback e foi bloqueada.")
    return normalized


class WebTool:
    """Extrai title/h1/text/css_selector de paginas com Playwright."""

    def __init__(self, *, default_headless: bool = False, timeout_ms: int = 15000, allow_private_urls: bool = False) -> None:
        self.default_headless = default_headless
        self.timeout_ms = timeout_ms
        self.allow_private_urls = allow_private_urls

    def extract(
        self,
        url: str,
        *,
        extract: str = "title",
        css_selector: str | None = None,
        headless: bool | None = None,
        timeout_ms: int | None = None,
    ) -> dict[str, Any]:
        safe_url = validate_url(url, allow_private=self.allow_private_urls)
        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except ImportError as exc:
            raise ToolUnavailableError(
                "Playwright nao esta instalado. Rode: pip install playwright && playwright install chromium"
            ) from exc

        use_headless = self.default_headless if headless is None else bool(headless)
        timeout = timeout_ms or self.timeout_ms
        value: Any
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=use_headless)
                try:
                    page = browser.new_page()
                    page.goto(safe_url, wait_until="domcontentloaded", timeout=timeout)
                    if css_selector:
                        locator = page.locator(css_selector).first
                        value = locator.inner_text(timeout=timeout)
                    elif extract == "title":
                        value = page.title()
                    elif extract == "h1":
                        locator = page.locator("h1").first
                        value = locator.inner_text(timeout=timeout) if page.locator("h1").count() else ""
                    elif extract == "text":
                        value = page.locator("body").inner_text(timeout=timeout)
                    elif extract == "css_selector":
                        if not css_selector:
                            raise WebToolError("extract=css_selector exige css_selector.")
                        value = page.locator(css_selector).first.inner_text(timeout=timeout)
                    else:
                        raise WebToolError("Campo de extracao invalido.")
                finally:
                    browser.close()
        except WebToolError:
            raise
        except Exception as exc:  # noqa: BLE001 - erros do Playwright
            raise WebToolError("Falha ao acessar ou extrair conteudo da pagina.") from exc

        if isinstance(value, str) and len(value) > 20000:
            value = value[:20000] + "\n...[truncado]"
        result: dict[str, Any] = {"url": safe_url, "extract": extract, "value": value}
        if css_selector:
            result["css_selector"] = css_selector
        return result
