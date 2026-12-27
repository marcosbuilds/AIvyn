from __future__ import annotations

import argparse
import asyncio
import ctypes
import json
import logging
import os
import re
import subprocess
import ssl
from pathlib import Path

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from backend.gateway.system import snapshot as desktop_snapshot
from shared.pairing import display_pairing_code, generate_pairing_code, hash_pairing_code


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("orbit.desktop-agent")

ALLOWED_FOCUS_PROCESSES = {
    "spotify.exe",
    "chrome.exe",
    "msedge.exe",
    "code.exe",
    "explorer.exe",
    "windowsterminal.exe",
    "wt.exe",
    "discord.exe",
    "notion.exe",
    "steam.exe",
    "docker desktop.exe",
}

ALLOWED_LAUNCH_TARGETS = {
    "spotify.exe": "spotify:",
    "chrome.exe": "chrome.exe",
    "msedge.exe": "msedge.exe",
    "code.exe": "code.exe",
    "explorer.exe": "explorer.exe",
    "windowsterminal.exe": "wt.exe",
    "wt.exe": "wt.exe",
    "discord.exe": "discord.exe",
    "notion.exe": "notion.exe",
    "steam.exe": "steam.exe",
    "docker desktop.exe": "Docker Desktop.exe",
}


def _approval_prompt(request: dict) -> bool:
    """Show a native Windows approval dialog; keep terminal input as a fallback."""
    title = "aivyn — aprovação de dispositivo"
    message = (
        "Um novo dispositivo quer acessar este PC pela rede local.\n\n"
        f"Dispositivo: {request.get('device_name', 'desconhecido')}\n"
        f"Plataforma: {request.get('platform', 'desconhecida')}\n"
        f"IP: {request.get('ip_address') or 'indisponível'}\n\n"
        "Escolha Sim para aceitar ou Não para recusar."
    )
    if os.name == "nt":
        # MB_DEFBUTTON2 makes the safe answer (No) the default selection.
        flags = 0x00000004 | 0x00000020 | 0x00000100 | 0x00001000
        return ctypes.windll.user32.MessageBoxW(0, message, title, flags) == 6
    answer = input("[A] Aprovar  [D] Negar: ").strip().lower()
    return answer in {"a", "approve", "s", "sim"}


def _window_handle(process: str | None) -> tuple[int | None, str | None]:
    process_name = (process or "").strip().lower()
    if process_name not in ALLOWED_FOCUS_PROCESSES:
        return None, "processo não permitido"
    stem = Path(process_name).stem
    if not re.fullmatch(r"[a-z0-9 ._-]+", stem, re.IGNORECASE):
        return None, "processo inválido"
    command = (
        f"$p=Get-Process -Name '{stem}' -ErrorAction SilentlyContinue | "
        "Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1; "
        "if ($p) { $p.MainWindowHandle }"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, f"não foi possível localizar {process_name} a tempo"
    try:
        handle = int(result.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None, f"{process_name} não está com uma janela aberta"
    return handle, None


def _focus_process(process: str | None) -> tuple[bool, str]:
    process_name = (process or "").strip().lower()
    handle, error = _window_handle(process_name)
    if error or handle is None:
        return False, error or f"{process_name} não está com uma janela aberta"
    ctypes.windll.user32.ShowWindow(handle, 5)
    if not ctypes.windll.user32.SetForegroundWindow(handle):
        return False, f"não foi possível focar {process_name}"
    return True, f"{process_name} está em foco"


def _close_process(process: str | None) -> tuple[bool, str]:
    process_name = (process or "").strip().lower()
    handle, error = _window_handle(process_name)
    if error or handle is None:
        return False, error or f"{process_name} não está com uma janela aberta"
    stem = Path(process_name).stem
    command = (
        f"$p=Get-Process -Name '{stem}' -ErrorAction SilentlyContinue | "
        "Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1; "
        "if (-not $p) { 'missing'; exit }; "
        "$closed=$p.CloseMainWindow(); if ($closed) { $p.WaitForExit(3000) }; "
        "if ($p.HasExited) { 'closed' } else { 'running' }"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"não foi possível fechar {process_name} a tempo"
    status = result.stdout.strip().splitlines()[-1].lower() if result.stdout.strip() else ""
    if status == "closed":
        return True, f"{process_name} fechado"
    if status == "missing":
        return False, f"{process_name} não está com uma janela aberta"
    return False, f"{process_name} não aceitou o fechamento gracioso"


def _minimize_process(process: str | None) -> tuple[bool, str]:
    process_name = (process or "").strip().lower()
    handle, error = _window_handle(process_name)
    if error or handle is None:
        return False, error or f"{process_name} não está com uma janela aberta"
    ctypes.windll.user32.ShowWindow(handle, 6)  # SW_MINIMIZE
    return True, f"{process_name} minimizado"


def _open_process(process: str | None) -> tuple[bool, str]:
    process_name = (process or "").strip().lower()
    if process_name not in ALLOWED_LAUNCH_TARGETS:
        return False, "processo não permitido"
    handle, _ = _window_handle(process_name)
    if handle is not None:
        return _focus_process(process_name)
    target = ALLOWED_LAUNCH_TARGETS[process_name]
    try:
        os.startfile(target)
    except OSError:
        try:
            subprocess.Popen([target], close_fds=True)
        except OSError:
            return False, f"{process_name} não está instalado ou não pode ser aberto"
    return True, f"{process_name} aberto"


def _media_key(vk_code: int) -> tuple[bool, str]:
    keybd_event = ctypes.windll.user32.keybd_event
    keybd_event(vk_code, 0, 0, 0)
    keybd_event(vk_code, 0, 0x0002, 0)
    labels = {0xB1: "faixa anterior", 0xB3: "reprodução alternada", 0xB0: "próxima faixa"}
    return True, labels[vk_code]


def _approve_desktop_action(request: dict) -> bool:
    """Require a local, default-deny decision before any desktop side effect."""
    action = request.get("action", "")
    process = (request.get("process") or "").strip().lower()
    app_labels = {
        "spotify.exe": "Spotify",
        "chrome.exe": "Google Chrome",
        "msedge.exe": "Microsoft Edge",
        "code.exe": "Visual Studio Code",
        "explorer.exe": "Explorador de Arquivos",
        "windowsterminal.exe": "Terminal do Windows",
        "wt.exe": "Terminal do Windows",
        "discord.exe": "Discord",
        "notion.exe": "Notion",
        "steam.exe": "Steam",
        "docker desktop.exe": "Docker Desktop",
    }
    actions = {
        "focus_app": ("focar", False),
        "open_app": ("abrir ou focar", False),
        "close_app": ("fechar", True),
        "minimize_app": ("minimizar", False),
        "suspend_display": ("suspender os monitores", False),
        "lock_pc": ("bloquear o computador", True),
        "restart_pc": ("reiniciar o computador", True),
        "shutdown_pc": ("desligar o computador", True),
        "open_spotify": ("abrir o Spotify", False),
        "open_spotify_library": ("abrir a biblioteca do Spotify", False),
        "media_previous": ("voltar uma faixa", False),
        "media_play_pause": ("alternar reprodução de mídia", False),
        "media_next": ("avançar uma faixa", False),
    }
    details = actions.get(action)
    if not details:
        return False

    operation, high_impact = details
    if action in {"focus_app", "open_app", "close_app", "minimize_app"}:
        if process not in app_labels:
            return False
        operation = f"{operation} {app_labels[process]}"

    if os.name != "nt":
        return False

    severity = "Ação com impacto no computador." if high_impact else "A solicitação precisa ser aprovada no PC."
    flags = 0x00000004 | 0x00000100 | 0x00001000 | (0x00000030 if high_impact else 0x00000020)
    answer = ctypes.windll.user32.MessageBoxW(
        0,
        f"A Vyn pediu para {operation}.\n\n{severity}\n\nPermitir esta ação agora?",
        "AIvyn — confirmar ação local",
        flags,
    )
    return answer == 6


def _execute_action(action: str, process: str | None) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "ações locais disponíveis somente no Windows"
    if action == "focus_app":
        return _focus_process(process)
    if action == "open_app":
        return _open_process(process)
    if action == "close_app":
        return _close_process(process)
    if action == "minimize_app":
        return _minimize_process(process)
    if action == "suspend_display":
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
        return True, "monitores suspensos"
    if action == "lock_pc":
        return (bool(ctypes.windll.user32.LockWorkStation()), "computador bloqueado")
    if action == "restart_pc":
        subprocess.Popen(["shutdown.exe", "/r", "/t", "0"], close_fds=True)
        return True, "computador reiniciando"
    if action == "shutdown_pc":
        subprocess.Popen(["shutdown.exe", "/s", "/t", "0"], close_fds=True)
        return True, "computador desligando"
    if action == "open_spotify":
        try:
            os.startfile("spotify:")
        except OSError:
            try:
                subprocess.Popen(["spotify.exe"], close_fds=True)
            except OSError:
                return False, "Spotify não está instalado ou não pode ser aberto"
        return True, "Spotify aberto"
    if action == "open_spotify_library":
        try:
            os.startfile("spotify:collection")
        except OSError:
            return False, "Spotify não está instalado ou não pode abrir a biblioteca"
        return True, "Biblioteca do Spotify aberta"
    if action == "media_previous":
        return _media_key(0xB1)
    if action == "media_play_pause":
        return _media_key(0xB3)
    if action == "media_next":
        return _media_key(0xB0)
    return False, "ação desconhecida"


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="aivyn Windows approval agent")
    result.add_argument("--url", default="wss://127.0.0.1:8765/ws/agent")
    result.add_argument("--token-file", default="data/agent-token")
    result.add_argument("--certificate", default=None, help="CA/certificate file for a local self-signed gateway")
    return result


def _compact_telemetry(payload: dict) -> dict:
    """Keep the desktop snapshot under the gateway websocket frame limit."""
    snapshot = dict(payload)
    for key in ("apps", "app_catalog"):
        snapshot[key] = [
            {**item, "icon_data_uri": None}
            for item in snapshot.get(key, [])
            if isinstance(item, dict)
        ]
    spotify = dict(snapshot.get("spotify") or {})
    spotify["cover_data_uri"] = None
    snapshot["spotify"] = spotify
    return snapshot


async def run(args: argparse.Namespace) -> None:
    token = Path(args.token_file).read_text(encoding="utf-8").strip()
    pairing_code = generate_pairing_code()
    pairing_code_hash = hash_pairing_code(pairing_code)
    print(
        f"[AIVYN] código de conexão do PC: {display_pairing_code(pairing_code)} "
        "(válido enquanto este agente estiver conectado)",
        flush=True,
    )
    if args.certificate and Path(args.certificate).is_file():
        tls = ssl.create_default_context(cafile=args.certificate)
    else:
        tls = ssl.create_default_context()
    prompt_lock = asyncio.Lock()
    send_lock = asyncio.Lock()

    async with connect(args.url, ssl=tls, max_size=64 * 1024) as websocket:
        async def send(payload: dict) -> None:
            async with send_lock:
                await websocket.send(json.dumps(payload))

        await send(
            {
                "type": "agent_hello",
                "protocol": "1",
                "token": token,
                "agent_name": "ORBIT Windows Desktop Agent",
                "pairing_code_hash": pairing_code_hash,
                "pairing_code": pairing_code,
            }
        )
        print("[AIVYN] PC conectado; aguardando dispositivos.", flush=True)

        async def send_telemetry() -> None:
            while True:
                try:
                    snapshot = await asyncio.to_thread(desktop_snapshot)
                    await send({"type": "agent_telemetry", "snapshot": _compact_telemetry(snapshot)})
                except (ConnectionClosed, OSError, RuntimeError):
                    return
                except Exception as exc:  # telemetry must not stop approval/control
                    logger.warning("não foi possível enviar telemetria do PC: %s", exc)
                await asyncio.sleep(4)

        telemetry_task = asyncio.create_task(send_telemetry())

        async def approve_request(request: dict) -> None:
            async with prompt_lock:
                print("\n[AIVYN]", flush=True)
                print("NOVO DISPOSITIVO DETECTADO", flush=True)
                print(f"Dispositivo: {request.get('device_name')}", flush=True)
                print(f"Plataforma: {request.get('platform')}", flush=True)
                print(f"IP: {request.get('ip_address') or 'indisponível'}", flush=True)
                print(f"ID: {request.get('device_id')}", flush=True)
                print("Status: PENDENTE DE APROVAÇÃO", flush=True)
                approved = await asyncio.to_thread(_approval_prompt, request)
                decision = "approve" if approved else "deny"
                await send(
                    {
                        "type": "pairing_decision",
                        "request_id": request["request_id"],
                        "decision": decision,
                    }
                )
                print(
                    "[AIVYN] dispositivo aprovado." if decision == "approve" else "[AIVYN] dispositivo negado.",
                    flush=True,
                )

        try:
            async for raw in websocket:
                try:
                    message = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if message.get("type") == "agent_ready":
                    print("[AIVYN] conexão do PC confirmada.", flush=True)
                elif message.get("type") == "pairing_request":
                    asyncio.create_task(approve_request(message))
                elif message.get("type") == "desktop_action":
                    approved = await asyncio.to_thread(_approve_desktop_action, message)
                    if approved:
                        ok, result_message = await asyncio.to_thread(
                            _execute_action, message.get("action", ""), message.get("process")
                        )
                        result_state = "complete" if ok else "failed"
                    else:
                        ok = False
                        result_message = "A ação foi negada ou não pôde ser aprovada neste computador."
                        result_state = "denied"
                    await send(
                        {
                            "type": "action_result",
                            "request_id": message.get("request_id", ""),
                            "ok": ok,
                            "message": result_message,
                            "state": result_state,
                        }
                    )
                elif message.get("type") == "pairing_approved":
                    print("[AIVYN] aprovação registrada.", flush=True)
                elif message.get("type") == "error":
                    logger.warning("gateway: %s", message.get("message"))
        finally:
            telemetry_task.cancel()
            await asyncio.gather(telemetry_task, return_exceptions=True)


def main() -> None:
    args = parser().parse_args()
    try:
        asyncio.run(run(args))
    except (ConnectionClosed, OSError, FileNotFoundError) as exc:
        raise SystemExit(f"aivyn desktop agent encerrado: {exc}") from exc


if __name__ == "__main__":
    main()

