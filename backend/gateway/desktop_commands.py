from __future__ import annotations

import re
import unicodedata
from typing import Any


_APP_ALIASES: tuple[tuple[str, str], ...] = (
    ("visual studio code", "code.exe"),
    ("vs code", "code.exe"),
    ("google chrome", "chrome.exe"),
    ("microsoft edge", "msedge.exe"),
    ("docker desktop", "docker desktop.exe"),
    ("explorador de arquivos", "explorer.exe"),
    ("terminal", "windowsterminal.exe"),
    ("spotify", "spotify.exe"),
    ("discord", "discord.exe"),
    ("notion", "notion.exe"),
    ("steam", "steam.exe"),
    ("chrome", "chrome.exe"),
    ("edge", "msedge.exe"),
    ("codigo", "code.exe"),
)


def _plain(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _has(text: str, *terms: str) -> bool:
    return any(re.search(rf"\b{re.escape(term)}\b", text) for term in terms)


def parse_desktop_command(content: str) -> dict[str, Any] | None:
    """Map only explicit, allowlisted Portuguese commands to desktop actions.

    The model never receives a shell/tool interface. This parser is the narrow
    bridge from chat to the existing desktop-action allowlist.
    """
    text = _plain(content.strip())
    if not text:
        return None

    if _has(text, "desligar", "desligue", "desliga") and _has(text, "pc", "computador", "maquina"):
        return {"action": "shutdown_pc", "process": None}
    if _has(text, "reiniciar", "reinicie", "reinicia") and _has(text, "pc", "computador", "maquina"):
        return {"action": "restart_pc", "process": None}
    if _has(text, "bloquear", "bloqueie", "bloqueia") and _has(text, "pc", "computador", "maquina", "tela"):
        return {"action": "lock_pc", "process": None}
    if _has(text, "suspender", "suspenda", "suspende", "apagar") and _has(text, "tela", "monitor", "monitores"):
        return {"action": "suspend_display", "process": None}

    if _has(text, "proxima", "seguinte") and _has(text, "musica", "faixa"):
        return {"action": "media_next", "process": None}
    if _has(text, "anterior", "voltar") and _has(text, "musica", "faixa"):
        return {"action": "media_previous", "process": None}
    if _has(text, "pausar", "pause", "tocar", "reproduzir", "play") and _has(text, "musica", "spotify", "som"):
        return {"action": "media_play_pause", "process": None}

    for alias, process in _APP_ALIASES:
        if not re.search(rf"\b{re.escape(alias)}\b", text):
            continue
        if _has(text, "minimizar", "minimiza", "minimize", "recolher"):
            return {"action": "minimize_app", "process": process}
        if _has(text, "fechar", "feche", "fecha", "encerrar", "encerre"):
            return {"action": "close_app", "process": process}
        if _has(text, "abrir", "abra", "abre", "iniciar", "inicie", "inicia", "focar", "foque", "mostrar", "mostre"):
            return {"action": "open_app", "process": process}
    return None
