from __future__ import annotations

import csv
import io
import json
import os
import platform
import shutil
import subprocess
import time
from datetime import datetime, timezone
from typing import Any

from . import config


APP_CATALOG: tuple[dict[str, str], ...] = (
    {"process": "spotify.exe", "name": "Spotify", "icon": "spotify", "launch": "spotify:"},
    {"process": "chrome.exe", "name": "Google Chrome", "icon": "google-chrome", "launch": "chrome.exe"},
    {"process": "msedge.exe", "name": "Microsoft Edge", "icon": "microsoft-edge", "launch": "msedge.exe"},
    {"process": "code.exe", "name": "Visual Studio Code", "icon": "visual-studio-code", "launch": "code.exe"},
    {"process": "explorer.exe", "name": "Explorador de Arquivos", "icon": "windows", "launch": "explorer.exe"},
    {"process": "windowsterminal.exe", "name": "Terminal", "icon": "windows-terminal", "launch": "wt.exe"},
    {"process": "discord.exe", "name": "Discord", "icon": "discord", "launch": "discord.exe"},
    {"process": "notion.exe", "name": "Notion", "icon": "notion", "launch": "notion.exe"},
    {"process": "steam.exe", "name": "Steam", "icon": "steam", "launch": "steam.exe"},
    {"process": "docker desktop.exe", "name": "Docker Desktop", "icon": "docker", "launch": "Docker Desktop.exe"},
)

# This map remains the single allowlist shared by the HTTP boundary and the
# desktop agent. ``wt.exe`` is an alias accepted by existing clients.
KNOWN_APPS: dict[str, tuple[str, str]] = {
    item["process"]: (item["name"], item["icon"]) for item in APP_CATALOG
}
KNOWN_APPS["wt.exe"] = ("Terminal", "windows-terminal")


def _filetime_value(filetime: Any) -> int:
    return (int(filetime.dwHighDateTime) << 32) + int(filetime.dwLowDateTime)


def _cpu_percent() -> float | None:
    if os.name != "nt":
        return None
    import ctypes

    class FileTime(ctypes.Structure):
        _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    first_idle, first_kernel, first_user = FileTime(), FileTime(), FileTime()
    if not kernel.GetSystemTimes(ctypes.byref(first_idle), ctypes.byref(first_kernel), ctypes.byref(first_user)):
        return None
    time.sleep(0.12)
    second_idle, second_kernel, second_user = FileTime(), FileTime(), FileTime()
    if not kernel.GetSystemTimes(ctypes.byref(second_idle), ctypes.byref(second_kernel), ctypes.byref(second_user)):
        return None
    idle = _filetime_value(second_idle) - _filetime_value(first_idle)
    kernel_time = _filetime_value(second_kernel) - _filetime_value(first_kernel)
    user_time = _filetime_value(second_user) - _filetime_value(first_user)
    total = kernel_time + user_time
    return round(max(0.0, min(100.0, (total - idle) * 100 / total)), 1) if total else None


def _memory_stats() -> dict[str, Any]:
    if os.name == "nt":
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_uint32),
                ("dwMemoryLoad", ctypes.c_uint32),
                ("ullTotalPhys", ctypes.c_uint64),
                ("ullAvailPhys", ctypes.c_uint64),
                ("ullTotalPageFile", ctypes.c_uint64),
                ("ullAvailPageFile", ctypes.c_uint64),
                ("ullTotalVirtual", ctypes.c_uint64),
                ("ullAvailVirtual", ctypes.c_uint64),
                ("ullAvailExtendedVirtual", ctypes.c_uint64),
            ]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {
                "used_percent": int(status.dwMemoryLoad),
                "total_gb": round(status.ullTotalPhys / (1024**3), 1),
                "available_gb": round(status.ullAvailPhys / (1024**3), 1),
            }
    return {"used_percent": None, "total_gb": None, "available_gb": None}


def _gpu_names() -> list[str]:
    if os.name != "nt":
        return []
    command = "Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name"
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _powershell_json(command: str, timeout: float = 5) -> Any:
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = result.stdout.strip()
    if not output:
        return None
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return None


def _task_process_names() -> set[str]:
    """Return processes that exist, including tray/background processes."""
    if os.name != "nt":
        return set()
    try:
        result = subprocess.run(
            ["tasklist", "/fo", "csv", "/nh"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    names: set[str] = set()
    for row in csv.reader(io.StringIO(result.stdout)):
        if row and row[0].strip():
            names.add(row[0].strip().lower())
    return names


def _windowed_process_names() -> set[str]:
    """Return only processes with a real top-level window.

    ``tasklist`` also reports tray helpers and background processes. That is
    useful for the catalog's installed hint, but it must not drive "Apps
    ativos" because a process is not the same thing as an open window.
    """
    if os.name != "nt":
        return set()
    command = r"""
$ErrorActionPreference='SilentlyContinue'
$items=@(Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle } | ForEach-Object {
  [pscustomobject]@{ process=($_.ProcessName.ToLowerInvariant() + '.exe') }
})
@($items) | ConvertTo-Json -Compress
"""
    payload = _powershell_json(command, timeout=4)
    if isinstance(payload, dict):
        payload = [payload]
    return {
        str(item.get("process", "")).strip().lower()
        for item in payload or []
        if isinstance(item, dict) and item.get("process")
    }


def _extract_executable_icons(process_names: set[str]) -> dict[str, str]:
    """Extract real executable icons in memory; never writes them to disk."""
    if os.name != "nt" or not process_names:
        return {}
    names = ",".join(f"'{name.replace(chr(39), '')}'" for name in sorted(process_names))
    command = f"""
$names=@({names})
$ErrorActionPreference='SilentlyContinue'
Add-Type -AssemblyName System.Drawing
$items=Get-CimInstance Win32_Process | Where-Object {{ $names -contains $_.Name.ToLowerInvariant() -and $_.ExecutablePath }} | ForEach-Object {{
  $data=$null
  try {{
    $icon=[System.Drawing.Icon]::ExtractAssociatedIcon($_.ExecutablePath)
    if ($icon) {{
      $bitmap=$icon.ToBitmap()
      $stream=New-Object System.IO.MemoryStream
      $bitmap.Save($stream,[System.Drawing.Imaging.ImageFormat]::Png)
      $data='data:image/png;base64,'+[Convert]::ToBase64String($stream.ToArray())
      $bitmap.Dispose(); $icon.Dispose(); $stream.Dispose()
    }}
  }} catch {{}}
  [pscustomobject]@{{ process=$_.Name.ToLowerInvariant(); icon_data_uri=$data }}
}}
@($items) | ConvertTo-Json -Compress
"""
    payload = _powershell_json(command, timeout=8)
    if isinstance(payload, dict):
        payload = [payload]
    icons: dict[str, str] = {}
    for item in payload or []:
        if isinstance(item, dict) and item.get("process") and item.get("icon_data_uri"):
            icons.setdefault(str(item["process"]).lower(), str(item["icon_data_uri"]))
    return icons


def _spotify_media_session() -> dict[str, Any]:
    """Read Spotify's Windows Media Session, including its thumbnail when exposed."""
    if os.name != "nt":
        return {}
    command = r"""
$ErrorActionPreference='Stop'
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  $asTaskMethod=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1} | Select-Object -First 1
  function Await-WinRt($operation, $resultType) {
    $task=$asTaskMethod.MakeGenericMethod($resultType).Invoke($null,@($operation))
    return $task.GetAwaiter().GetResult()
  }
  $managerType=[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
  $manager=Await-WinRt ($managerType::RequestAsync()) $managerType
  $session=@($manager.GetSessions()) | Where-Object { $_.SourceAppUserModelId -match 'spotify' } | Select-Object -First 1
  if (-not $session) { return }
  $propsType=[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties,Windows.Media.Control,ContentType=WindowsRuntime]
  $props=Await-WinRt ($session.TryGetMediaPropertiesAsync()) $propsType
  $playback=$session.GetPlaybackInfo()
  $timeline=$session.GetTimelineProperties()
  $positionMs=[int64]$timeline.Position.TotalMilliseconds
  $durationMs=[int64]($timeline.EndTime - $timeline.StartTime).TotalMilliseconds
  $cover=$null
  if ($props.Thumbnail) {
    try {
      $streamType=[Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows,ContentType=WindowsRuntime]
      $stream=Await-WinRt ($props.Thumbnail.OpenReadAsync()) $streamType
      $asStreamMethod=[System.IO.WindowsRuntimeStreamExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsStream' -and $_.GetParameters().Count -eq 1} | Select-Object -First 1
      $netStream=$asStreamMethod.Invoke($null,@($stream))
      if ($netStream.Length -gt 0 -and $netStream.Length -lt 10485760) {
        $bytes=New-Object byte[] ([int]$netStream.Length)
        $netStream.Read($bytes,0,$bytes.Length) | Out-Null
        $mime=if ($bytes.Length -gt 3 -and $bytes[0] -eq 137 -and $bytes[1] -eq 80) {'image/png'} else {'image/jpeg'}
        $cover='data:'+${mime}+';base64,'+[Convert]::ToBase64String($bytes)
        $netStream.Dispose(); $stream.Dispose()
      }
    } catch {}
  }
  [pscustomobject]@{
    available=$true; is_playing=($playback.PlaybackStatus.ToString() -eq 'Playing');
    track=$props.Title; artist=$props.Artist; album=$props.AlbumTitle; cover_data_uri=$cover;
    position_ms=$positionMs; duration_ms=$durationMs;
    source='windows-media-session'
  } | ConvertTo-Json -Compress
} catch {}
"""
    payload = _powershell_json(command, timeout=8)
    return payload if isinstance(payload, dict) else {}


def _spotify_window_title() -> str | None:
    if os.name != "nt":
        return None
    command = r"""
$p=Get-Process -Name Spotify -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1
if ($p -and $p.MainWindowTitle -and $p.MainWindowTitle -notmatch '^Spotify( Free)?$') { $p.MainWindowTitle }
"""
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    title = result.stdout.strip()
    if title.lower() in {"spotify", "spotify free", "spotify premium"}:
        return None
    return title or None


def _spotify_snapshot(running_apps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    media = _spotify_media_session()
    title = _spotify_window_title()
    running_apps = running_apps if running_apps is not None else _running_apps(include_spotify_only=True)
    spotify_running = bool(title) or any(
        item.get("process") == "spotify.exe" for item in running_apps
    )
    if not media and not spotify_running:
        return {
            "available": False,
            "is_playing": False,
            "track": None,
            "artist": None,
            "album": None,
            "cover_data_uri": None,
            "position_ms": None,
            "duration_ms": None,
            "source": "unavailable",
        }
    return {
        "available": True,
        "is_playing": bool(media.get("is_playing")) if media else False,
        "track": media.get("track") if media else title,
        "artist": media.get("artist") if media else None,
        "album": media.get("album") if media else None,
        "cover_data_uri": media.get("cover_data_uri") if media else None,
        "position_ms": media.get("position_ms"),
        "duration_ms": media.get("duration_ms"),
        "source": media.get("source", "window-title") if media else "window-title",
    }


def _running_apps(include_spotify_only: bool = False) -> list[dict[str, Any]]:
    windowed_processes = _windowed_process_names()
    process_names = {name for name in windowed_processes if name in KNOWN_APPS}
    icon_data = _extract_executable_icons(process_names)
    apps: list[dict[str, Any]] = []
    for process_name, (display_name, icon) in KNOWN_APPS.items():
        if process_name in process_names:
            apps.append(
                {
                    "name": display_name,
                    "process": process_name,
                    "icon": icon,
                    "icon_data_uri": icon_data.get(process_name),
                    "active": True,
                    "close_allowed": True,
                }
            )
    if include_spotify_only:
        return [app for app in apps if app["process"] == "spotify.exe"]
    return apps[:12]


def _app_catalog(active_apps: list[dict[str, Any]], installed_processes: set[str]) -> list[dict[str, Any]]:
    active_by_process = {str(app.get("process", "")).lower(): app for app in active_apps}
    catalog: list[dict[str, Any]] = []
    for item in APP_CATALOG:
        process = item["process"]
        active = active_by_process.get(process)
        catalog.append(
            {
                "name": item["name"],
                "process": process,
                "icon": item["icon"],
                "icon_data_uri": active.get("icon_data_uri") if active else None,
                "active": bool(active),
                # This is deliberately a hint: Windows can keep an app in a
                # background process even when it has no visible window.
                "installed_hint": process in installed_processes,
                "open_allowed": True,
                "close_allowed": bool(active),
                "minimize_allowed": bool(active),
            }
        )
    return catalog


def snapshot() -> dict[str, Any]:
    drive = config.ROOT_DIR.drive or "D:"
    usage = shutil.disk_usage(f"{drive}\\")
    gpu_names = _gpu_names()
    installed_processes = _task_process_names()
    apps = _running_apps()
    return {
        "status": "ok",
        "host": platform.node() or "Windows PC",
        "os": platform.platform(aliased=True),
        "cpu": {"used_percent": _cpu_percent(), "name": platform.processor() or "CPU"},
        "memory": _memory_stats(),
        "gpu": {"name": gpu_names[0] if gpu_names else None, "used_percent": None},
        "disk": {"drive": drive, "free_gb": round(usage.free / (1024**3), 1), "total_gb": round(usage.total / (1024**3), 1)},
        "apps": apps,
        "app_catalog": _app_catalog(apps, installed_processes),
        "spotify": _spotify_snapshot(apps),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
