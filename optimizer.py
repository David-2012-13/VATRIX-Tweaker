from __future__ import annotations

import subprocess
import sys
import base64
import ctypes
import csv
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import time
import winreg
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, List, Optional

import psutil

from temp_cleanup import format_byte_size, purge_temp_files


PROFILES = {
    "low_end": {
        "title": "Low-end PC",
        "description": "Optimizează pentru performanță maximă pe hardware vechi sau lent, fără jocuri inutile de resurse.",
        "actions": [
            {"id": "power_plan", "label": "Setează planul de alimentare pe Ultimate Performance", "handler": "set_power_plan"},
            {"id": "hibernate", "label": "Dezactivează hibernarea", "handler": "disable_hibernation"},
            {"id": "transparency", "label": "Dezactivează transparența pentru a reduce încărcarea UI", "handler": "disable_transparency"},
            {"id": "shadows", "label": "Dezactivează umbrele pentru un UI mai rapid", "handler": "disable_shadows"},
            {"id": "animations", "label": "Dezactivează animațiile și efectele vizuale", "handler": "disable_animations"},
            {"id": "background_apps", "label": "Limitează aplicațiile care rulează în fundal", "handler": "disable_background_apps"},
            {"id": "startup_delay", "label": "Elimină întârzierea aplicațiilor la pornire", "handler": "reduce_startup_delay"},
            {"id": "temp_cleanup", "label": "Curăță fișiere temporare", "handler": "clear_temp_files"},
            {"id": "restore_point", "label": "Creează un punct de restaurare a sistemului", "handler": "create_restore_point"},
            {"id": "search_indexing", "label": "Dezactivează indexarea căutării pentru a reduce încărcarea de sistem", "handler": "disable_search_indexing"},
            {"id": "sysmain", "label": "Dezactivează serviciul SysMain pentru un startup mai liber", "handler": "disable_sysmain"},
            {"id": "menu_delay", "label": "Elimină întârzierea de afișare a meniurilor", "handler": "reduce_menu_delay"},
            {"id": "visual_effects", "label": "Setează efectele vizuale Windows pentru performanță", "handler": "set_visual_effects_performance"},
            {"id": "taskbar_animations", "label": "Dezactivează animațiile barei de activități", "handler": "disable_taskbar_animations"},
            {"id": "window_animations", "label": "Dezactivează animațiile ferestrelor", "handler": "disable_window_animations"},
        ],
    },
    "gaming": {
        "title": "Gaming PC",
        "description": "Forțează performanța maximă, reduce latența și menține sistemul pregătit pentru jocuri intensive.",
        "actions": [
            {"id": "power_plan", "label": "Setează planul de alimentare pe Ultimate Performance", "handler": "set_power_plan"},
            {"id": "hibernate", "label": "Dezactivează hibernarea", "handler": "disable_hibernation"},
            {"id": "game_mode", "label": "Activează Windows Game Mode", "handler": "enable_game_mode"},
            {"id": "gamebar", "label": "Dezactivează capturarea video în fundal", "handler": "disable_gamebar"},
            {"id": "background", "label": "Închide procesele inutile din fundal", "handler": "disable_background_tasks"},
            {"id": "startup_delay", "label": "Elimină întârzierea aplicațiilor la pornire", "handler": "reduce_startup_delay"},
            {"id": "background_apps", "label": "Limitează aplicațiile care rulează în fundal", "handler": "disable_background_apps"},
            {"id": "restore_point", "label": "Creează un punct de restaurare a sistemului", "handler": "create_restore_point"},
            {"id": "search_indexing", "label": "Dezactivează indexarea căutării pentru a elibera resurse de joc", "handler": "disable_search_indexing"},
            {"id": "sysmain", "label": "Dezactivează SysMain pentru un boot mai rapid", "handler": "disable_sysmain"},
            {"id": "menu_delay", "label": "Elimină întârzierea de afișare a meniurilor", "handler": "reduce_menu_delay"},
            {"id": "visual_effects", "label": "Setează efectele vizuale Windows pentru performanță", "handler": "set_visual_effects_performance"},
            {"id": "taskbar_animations", "label": "Dezactivează animațiile barei de activități", "handler": "disable_taskbar_animations"},
            {"id": "window_animations", "label": "Dezactivează animațiile ferestrelor", "handler": "disable_window_animations"},
        ],
    },
    "office": {
        "title": "Office PC",
        "description": "Păstrează stabilitatea și viteza, fără să forțezi inutil hardware-ul de birou.",
        "actions": [
            {"id": "power_plan", "label": "Setează planul de alimentare pe Ultimate Performance", "handler": "set_power_plan"},
            {"id": "hibernate", "label": "Dezactivează hibernarea", "handler": "disable_hibernation"},
            {"id": "transparency", "label": "Activează transparența cu echilibru", "handler": "enable_transparency"},
            {"id": "updates", "label": "Verifică starea actualizărilor și a task-urilor de sistem", "handler": "check_updates"},
            {"id": "startup_delay", "label": "Elimină întârzierea aplicațiilor la pornire", "handler": "reduce_startup_delay"},
            {"id": "temp_cleanup", "label": "Curăță fișiere temporare", "handler": "clear_temp_files"},
            {"id": "restore_point", "label": "Creează un punct de restaurare a sistemului", "handler": "create_restore_point"},
            {"id": "search_indexing", "label": "Dezactivează indexarea căutării pentru o sarcină mai ușoară", "handler": "disable_search_indexing"},
            {"id": "sysmain", "label": "Dezactivează serviciul SysMain pentru stabilitate constantă", "handler": "disable_sysmain"},
            {"id": "menu_delay", "label": "Elimină întârzierea de afișare a meniurilor", "handler": "reduce_menu_delay"},
        ],
    },
    "custom": {
        "title": "Personalizat",
        "description": "Toate trucurile de performanță într-o secțiune dedicată: power plan, UI, animații, background și optimizări sistem.",
        "actions": [
            {"id": "power_plan", "label": "Setează planul de alimentare pe Ultimate Performance", "handler": "set_power_plan"},
            {"id": "hibernate", "label": "Dezactivează hibernarea", "handler": "disable_hibernation"},
            {"id": "transparency", "label": "Dezactivează transparența", "handler": "disable_transparency"},
            {"id": "shadows", "label": "Dezactivează umbrele", "handler": "disable_shadows"},
            {"id": "animations", "label": "Dezactivează animațiile", "handler": "disable_animations"},
            {"id": "temp_cleanup", "label": "Curăță fișiere temporare", "handler": "clear_temp_files"},
            {"id": "gamebar", "label": "Dezactivează Game Bar", "handler": "disable_gamebar"},
            {"id": "game_mode", "label": "Activează Windows Game Mode", "handler": "enable_game_mode"},
            {"id": "background_apps", "label": "Limitează aplicațiile care rulează în fundal", "handler": "disable_background_apps"},
            {"id": "startup_delay", "label": "Elimină întârzierea aplicațiilor la pornire", "handler": "reduce_startup_delay"},
            {"id": "background", "label": "Închide procesele inutile din fundal", "handler": "disable_background_tasks"},
            {"id": "updates", "label": "Verifică actualizările și task-urile inutile", "handler": "check_updates"},
            {"id": "restore_point", "label": "Creează un punct de restaurare a sistemului", "handler": "create_restore_point"},
            {"id": "search_indexing", "label": "Dezactivează indexarea căutării pentru un sistem mai rapid", "handler": "disable_search_indexing"},
            {"id": "sysmain", "label": "Dezactivează SysMain pentru un sistem mai răspuns", "handler": "disable_sysmain"},
            {"id": "menu_delay", "label": "Elimină întârzierea de afișare a meniurilor", "handler": "reduce_menu_delay"},
            {"id": "visual_effects", "label": "Setează efectele vizuale Windows pentru performanță", "handler": "set_visual_effects_performance"},
            {"id": "taskbar_animations", "label": "Dezactivează animațiile barei de activități", "handler": "disable_taskbar_animations"},
            {"id": "window_animations", "label": "Dezactivează animațiile ferestrelor", "handler": "disable_window_animations"},
        ],
    },
}


def _repair_mojibake(value):
    """Repair text that was accidentally decoded as Latin-1 instead of UTF-8."""
    if isinstance(value, str):
        try:
            return value.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return value
    if isinstance(value, dict):
        return {key: _repair_mojibake(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_repair_mojibake(item) for item in value]
    return value


PROFILES = _repair_mojibake(PROFILES)


def _add_profile_actions():
    """Add conservative profile-specific tweaks after the base profile data loads."""
    extra_actions = {
        "low_end": [
            {"id": "copilot_widgets_bing", "label": "Elimină Copilot, Widgets și căutarea Bing din Start/Taskbar", "handler": "disable_copilot_widgets_bing"},
            {"id": "msi_mode", "label": "MSI Mode Utility: activează întreruperile MSI pentru GPU", "handler": "enable_msi_mode"},
            {"id": "nagle", "label": "Network Gaming Mode: dezactivează Nagle și limitarea de rețea", "handler": "optimize_network_gaming_mode"},
            {"id": "spectre_meltdown", "label": "Spectre & Meltdown Mitigations: dezactivează protecțiile procesorului", "handler": "disable_spectre_meltdown"},
            {"id": "core_parking", "label": "Core Parking Disabler: păstrează toate nuclele disponibile", "handler": "disable_core_parking"},
            {"id": "widgets", "label": "Dezactivează Windows Widgets pentru a reduce încărcarea în fundal", "handler": "disable_widgets"},
            {"id": "notifications", "label": "Dezactivează notificările pentru a reduce întreruperile", "handler": "disable_notifications"},
            {"id": "web_search", "label": "Dezactivează rezultatele web din căutarea Start", "handler": "disable_web_search"},
            {"id": "remove_bloatware", "label": "Elimină aplicațiile Windows opționale (bloatware)", "handler": "remove_bloatware"},
            {"id": "remove_edge", "label": "Dezinstalează Microsoft Edge", "handler": "remove_edge"},
        ],
        "gaming": [
            {"id": "copilot_widgets_bing", "label": "Elimină Copilot, Widgets și căutarea Bing din Start/Taskbar", "handler": "disable_copilot_widgets_bing"},
            {"id": "hags", "label": "Activează programarea GPU accelerată hardware pentru jocuri", "handler": "enable_hags"},
            {"id": "msi_mode", "label": "MSI Mode Utility: activează întreruperile MSI pentru GPU", "handler": "enable_msi_mode"},
            {"id": "nagle", "label": "Network Gaming Mode: dezactivează Nagle și limitarea de rețea", "handler": "optimize_network_gaming_mode"},
            {"id": "spectre_meltdown", "label": "Spectre & Meltdown Mitigations: dezactivează protecțiile procesorului", "handler": "disable_spectre_meltdown"},
            {"id": "core_parking", "label": "Core Parking Disabler: păstrează toate nuclele disponibile", "handler": "disable_core_parking"},
            {"id": "widgets", "label": "Dezactivează Windows Widgets în timpul jocurilor", "handler": "disable_widgets"},
            {"id": "notifications", "label": "Dezactivează notificările în timpul jocurilor", "handler": "disable_notifications"},
            {"id": "remove_bloatware", "label": "Elimină aplicațiile Windows opționale (bloatware)", "handler": "remove_bloatware"},
            {"id": "remove_edge", "label": "Dezinstalează Microsoft Edge", "handler": "remove_edge"},
        ],
        "office": [
            {"id": "copilot_widgets_bing", "label": "Elimină Copilot, Widgets și căutarea Bing din Start/Taskbar", "handler": "disable_copilot_widgets_bing"},
            {"id": "widgets", "label": "Dezactivează Windows Widgets pentru un desktop mai curat", "handler": "disable_widgets"},
            {"id": "web_search", "label": "Dezactivează rezultatele web din căutarea Start", "handler": "disable_web_search"},
            {"id": "remove_bloatware", "label": "Elimină aplicațiile Windows opționale (bloatware)", "handler": "remove_bloatware"},
            {"id": "remove_edge", "label": "Dezinstalează Microsoft Edge", "handler": "remove_edge"},
        ],
        "custom": [
            {"id": "copilot_widgets_bing", "label": "Elimină Copilot, Widgets și căutarea Bing din Start/Taskbar", "handler": "disable_copilot_widgets_bing"},
            {"id": "hags", "label": "Activează programarea GPU accelerată hardware", "handler": "enable_hags"},
            {"id": "msi_mode", "label": "MSI Mode Utility: activează întreruperile MSI pentru GPU", "handler": "enable_msi_mode"},
            {"id": "nagle", "label": "Network Gaming Mode: dezactivează Nagle și limitarea de rețea", "handler": "optimize_network_gaming_mode"},
            {"id": "spectre_meltdown", "label": "Spectre & Meltdown Mitigations: dezactivează protecțiile procesorului", "handler": "disable_spectre_meltdown"},
            {"id": "core_parking", "label": "Core Parking Disabler: păstrează toate nuclee disponibile", "handler": "disable_core_parking"},
            {"id": "widgets", "label": "Dezactivează Windows Widgets", "handler": "disable_widgets"},
            {"id": "notifications", "label": "Dezactivează notificările", "handler": "disable_notifications"},
            {"id": "web_search", "label": "Dezactivează rezultatele web din căutarea Start", "handler": "disable_web_search"},
            {"id": "search_indexing_on", "label": "Activează indexarea Windows Search", "handler": "enable_search_indexing"},
            {"id": "remove_bloatware", "label": "Elimină aplicațiile Windows opționale (bloatware)", "handler": "remove_bloatware"},
            {"id": "remove_edge", "label": "Dezinstalează Microsoft Edge", "handler": "remove_edge"},
        ],
    }
    for profile_name, actions in extra_actions.items():
        PROFILES[profile_name]["actions"].extend(actions)

    system_actions = [
        {"id": "telemetry", "label": "Dezactivează telemetria Windows", "handler": "disable_telemetry"},
        {"id": "prefetch", "label": "Curăță memoria cache Prefetch", "handler": "clean_prefetch"},
    ]
    for profile in PROFILES.values():
        unique_actions = []
        seen_ids = set()
        for action in profile["actions"]:
            if action["id"] not in seen_ids:
                unique_actions.append(action)
                seen_ids.add(action["id"])
        profile["actions"] = unique_actions
        existing = seen_ids
        profile["actions"].extend(action for action in system_actions if action["id"] not in existing)

    advanced_actions = [
        {"id": "disable_vbs", "label": "Dezactivează VBS / Memory Integrity ( câștig FPS pe Win11 )", "handler": "disable_vbs"},
        {"id": "disable_dynamic_tick", "label": "Dezactivează Dynamic Tick pentru latență mai bună", "handler": "disable_dynamic_tick"},
        {"id": "win32_priority", "label": "Win32PrioritySeparation: priorită jocul din foreground", "handler": "set_win32_priority"},
        {"id": "disable_gamedvr", "label": "Dezactivează GameDVR și Fullscreen Optimizations", "handler": "disable_gamedvr"},
        {"id": "disable_memory_compression", "label": "Dezactivează compresia memoriei (16GB+)", "handler": "disable_memory_compression"},
        {"id": "dism_cleanup", "label": "Curățare componente WinSxS (DISM)", "handler": "dism_component_cleanup"},
        {"id": "clean_update_cache", "label": "Golește cache-ul Windows Update", "handler": "clean_windows_update_cache"},
        {"id": "rebuild_icon_cache", "label": "Reconstruiește cache-ul de iconițe", "handler": "rebuild_icon_cache"},
        {"id": "flush_dns", "label": "Resetează DNS / Winsock / IP", "handler": "flush_dns_reset_network"},
        {"id": "tcp_autotuning", "label": "Setează TCP autotuning la normal", "handler": "set_tcp_autotuning"},
        {"id": "disable_tips", "label": "Dezactivează tips & sugestii Windows", "handler": "disable_tips_suggestions"},
        {"id": "disable_activity_history", "label": "Dezactivează istoricul de activitate", "handler": "disable_activity_history"},
        {"id": "disable_fast_startup", "label": "Dezactivează Fast Startup (boot curat)", "handler": "disable_fast_startup"},
        {"id": "disable_cortana", "label": "Dezactivează Cortana și căutarea Bing", "handler": "disable_cortana"},
        {"id": "deeper_cleanup", "label": "Curățare avansată (Windows.old, dump-uri, log-uri CBS)", "handler": "deeper_cleanup"},
        {"id": "clear_d3dshader_cache", "label": "Șterge cache-ul shadere Direct3D", "handler": "clear_d3dshader_cache"},
        {"id": "disable_nvidia_telemetry", "label": "Dezactivează telemetria NVIDIA", "handler": "disable_nvidia_telemetry"},
        {"id": "disable_nvidia_ansel", "label": "Dezactivează NVIDIA Ansel (overlay)", "handler": "disable_nvidia_ansel"},
        {"id": "disable_nvidia_shadowplay", "label": "Dezactivează NVIDIA ShadowPlay (înregistrare instant)", "handler": "disable_nvidia_shadowplay"},
        {"id": "disable_amd_relive", "label": "Dezactivează AMD ReLive / Radeon Overlay", "handler": "disable_amd_relive"},
        {"id": "disable_amd_telemetry", "label": "Dezactivează telemetria AMD", "handler": "disable_amd_telemetry"},
        {"id": "clear_amd_shader_cache", "label": "Șterge cache-ul shadere AMD", "handler": "clear_amd_shader_cache"},
        {"id": "disable_intel_telemetry", "label": "Dezactivează telemetria Intel", "handler": "disable_intel_telemetry"},
        {"id": "clear_intel_shader_cache", "label": "Șterge cache-ul shadere Intel", "handler": "clear_intel_shader_cache"},
        {"id": "enable_ultimate_performance", "label": "Activează planul Ultimate Performance", "handler": "set_ultimate_performance"},
        {"id": "disable_power_throttling", "label": "Dezactivează Power Throttling", "handler": "disable_power_throttling"},
        {"id": "disable_fullscreen_optimizations", "label": "Dezactivează Fullscreen Optimizations", "handler": "disable_fullscreen_optimizations"},
        {"id": "clear_gpu_shader_caches", "label": "Șterge cache-urile shadere GPU (D3D + vendor)", "handler": "clear_gpu_shader_caches"},
        {"id": "enable_trim", "label": "Activează TRIM pentru SSD", "handler": "enable_trim"},
        {"id": "disable_lastaccess_timestamp", "label": "Dezactivează timestamp-ul de acces la fișiere", "handler": "disable_lastaccess_timestamp"},
        {"id": "disable_8dot3_names", "label": "Dezactivează numele de fișiere 8.3", "handler": "disable_8dot3_names"},
        {"id": "empty_recycle_bin", "label": "Golește Coșul de reciclare", "handler": "empty_recycle_bin"},
        {"id": "disable_windows_spotlight", "label": "Dezactivează Windows Spotlight", "handler": "disable_windows_spotlight"},
        {"id": "disable_search_highlights", "label": "Dezactivează evidențierea căutării Windows", "handler": "disable_search_highlights"},
        {"id": "show_file_extensions", "label": "Afișează extensiile fișierelor în Explorer", "handler": "show_file_extensions"},
        {"id": "disable_recent_items_tracking", "label": "Oprește urmărirea fișierelor recente în Start și Explorer", "handler": "disable_recent_items_tracking"},
        {"id": "clear_clipboard_history", "label": "Șterge istoricul clipboard", "handler": "clear_clipboard_history"},
        {"id": "disable_remote_assistance", "label": "Dezactivează asistența la distanță", "handler": "disable_remote_assistance"},
        {"id": "disable_smbv1", "label": "Dezactivează SMBv1", "handler": "disable_smbv1"},
        {"id": "set_dns_cloudflare", "label": "Setează DNS Cloudflare (1.1.1.1)", "handler": "set_dns_cloudflare"},
        {"id": "disable_ipv6", "label": "Dezactivează IPv6", "handler": "disable_ipv6"},
    ]
    for profile in PROFILES.values():
        existing = {action["id"] for action in profile["actions"]}
        profile["actions"].extend(
            action for action in advanced_actions if action["id"] not in existing
        )

    for action in PROFILES["office"]["actions"]:
        if action["id"] == "search_indexing":
            action.update(
                label="Păstrează indexarea Windows Search activă pentru căutări rapide",
                handler="enable_search_indexing",
            )


_add_profile_actions()

# Restore points are intentionally not part of WinTweaker's optimization flow.
# Keep this filter close to the profile source so future profile additions cannot
# silently reintroduce an automatic restore-point side effect.
for _profile in PROFILES.values():
    _profile["actions"] = [
        action for action in _profile["actions"] if action["id"] != "restore_point"
    ]


def get_available_profiles() -> dict:
    return {
        key: {
            "title": profile["title"],
            "description": profile["description"],
            "actions": profile["actions"],
        }
        for key, profile in PROFILES.items()
    }


def get_profile_names() -> List[str]:
    return list(PROFILES.keys())


def build_plan(profile_name: str) -> List[dict]:
    profile = PROFILES.get(profile_name)
    if profile is None:
        raise ValueError(f"Unknown profile: {profile_name}")
    return list(profile["actions"])


def _silent_process_kwargs() -> dict:
    """Return subprocess options that prevent console windows on Windows."""
    if not _is_windows():
        return {}
    startup_info = subprocess.STARTUPINFO()
    startup_info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup_info.wShowWindow = subprocess.SW_HIDE
    return {
        "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0),
        "startupinfo": startup_info,
    }


def _run_silent(command: List[str], *, text: bool = True) -> subprocess.CompletedProcess:
    kwargs = _silent_process_kwargs()
    if text:
        kwargs["encoding"] = "utf-8"
        kwargs["errors"] = "replace"
    return subprocess.run(
        command,
        capture_output=True,
        text=text,
        check=False,
        **kwargs,
    )


def _run_windows_command(command: List[str]) -> str:
    try:
        result = _run_silent(command)
        output = (result.stdout or "").strip()
        error = (result.stderr or "").strip()

        if result.returncode != 0:
            return error or output or "Comandă eșuată."

        return output or "Success."
    except FileNotFoundError:
        return "Comanda nu a fost găsită pe sistem."
    except Exception as exc:  # pragma: no cover - defensive branch
        return f"Eroare: {exc}"


def _is_windows() -> bool:
    return sys.platform.startswith("win")


def _set_registry_dword(key: str, name: str, value: int) -> str:
    return _set_registry_value(key, name, "REG_DWORD", str(value))


def _set_registry_value(key: str, name: str, value_type: str, value: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    return _run_windows_command([
        "reg", "add", key, "/v", name, "/t", value_type, "/d", value, "/f"
    ])


def disable_background_apps(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
        "GlobalUserDisabled",
        1,
    )
    return "Aplicațiile de fundal au fost limitate." if "success" in res.lower() else res


def reduce_startup_delay(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize",
        "StartupDelayInMSec",
        0,
    )
    return "Întârzierea la pornire a fost eliminată." if "success" in res.lower() else res


def reduce_menu_delay(profile_name: str) -> str:
    res = _set_registry_value(
        r"HKCU\Control Panel\Desktop",
        "MenuShowDelay",
        "REG_SZ",
        "0",
    )
    return "Întârzierea meniurilor a fost redusă la 0ms." if "success" in res.lower() else res


def set_visual_effects_performance(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects",
        "VisualFXSetting",
        2,
    )
    return "Efectele vizuale au fost setate pentru performanță maximă." if "success" in res.lower() else res


def disable_taskbar_animations(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
        "TaskbarAnimations",
        0,
    )
    return "Animațiile barei de activități au fost dezactivate." if "success" in res.lower() else res


def disable_window_animations(profile_name: str) -> str:
    res = _set_registry_value(
        r"HKCU\Control Panel\Desktop\WindowMetrics",
        "MinAnimate",
        "REG_SZ",
        "0",
    )
    return "Animațiile ferestrelor au fost dezactivate." if "success" in res.lower() else res


def show_file_extensions(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    result = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
        "HideFileExt",
        0,
    )
    return (
        "Extensiile fișierelor vor fi afișate în File Explorer."
        if "success" in result.lower()
        else result
    )


def disable_recent_items_tracking(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    result = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
        "Start_TrackDocs",
        0,
    )
    return (
        "Urmărirea fișierelor recente în Start și Explorer a fost dezactivată."
        if "success" in result.lower()
        else result
    )


def disable_widgets(profile_name: str) -> str:
    res1 = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
        "TaskbarDa",
        0,
    )
    res2 = _set_registry_dword(
        r"HKLM\SOFTWARE\Policies\Microsoft\Dsh",
        "AllowNewsAndInterests",
        0,
    )
    if "success" in res1.lower() or "success" in res2.lower():
        return "Windows Widgets au fost dezactivate."
    if "access is denied" in res1.lower() or "access is denied" in res2.lower():
        return "Dezactivarea Widgets necesită drepturi de administrator."
    return res1


def disable_notifications(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\PushNotifications",
        "ToastEnabled",
        0,
    )
    return "Notificările Windows au fost dezactivate." if "success" in res.lower() else res


def disable_web_search(profile_name: str) -> str:
    results = [
        _set_registry_dword(
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search",
            "BingSearchEnabled",
            0,
        ),
        _set_registry_dword(
            r"HKCU\Software\Policies\Microsoft\Windows\Explorer",
            "DisableSearchBoxSuggestions",
            1,
        ),
    ]
    return "Căutarea web din meniul Start a fost dezactivată." if any("success" in r.lower() for r in results) else "; ".join(results)


def disable_copilot_widgets_bing(profile_name: str) -> str:
    """Disable Copilot, Widgets and web/Bing search integration reversibly."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    results = [
        _set_registry_dword(
            r"HKCU\Software\Policies\Microsoft\Windows\WindowsCopilot",
            "TurnOffWindowsCopilot",
            1,
        ),
        _set_registry_dword(
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
            "ShowCopilotButton",
            0,
        ),
        _set_registry_dword(
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
            "TaskbarDa",
            0,
        ),
        _set_registry_dword(
            r"HKLM\SOFTWARE\Policies\Microsoft\Dsh",
            "AllowNewsAndInterests",
            0,
        ),
        _set_registry_dword(
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search",
            "BingSearchEnabled",
            0,
        ),
        _set_registry_dword(
            r"HKCU\Software\Policies\Microsoft\Windows\Explorer",
            "DisableSearchBoxSuggestions",
            1,
        ),
    ]
    if any("success" in result.lower() for result in results):
        return "Copilot, Widgets și căutarea Bing au fost dezactivate."
    return "; ".join(results)


def enable_search_indexing(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    cfg = _run_windows_command(["sc", "config", "WSearch", "start=", "delayed-auto"])
    start = _run_windows_command(["sc", "start", "WSearch"])
    if "success" in cfg.lower() or "1056" in start or "success" in start.lower():
        return "Serviciul Windows Search a fost activat."
    if "access is denied" in cfg.lower() or "access is denied" in start.lower():
        return "Activarea Windows Search necesită drepturi de administrator."
    return f"{cfg}; {start}"


def enable_hags(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
        "HwSchMode",
        2,
    )
    if "success" in res.lower():
        return "Programarea GPU accelerată hardware (HAGS) a fost activată."
    if "access is denied" in res.lower():
        return "Activarea HAGS necesită drepturi de administrator."
    return res


def remove_bloatware(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    script = (
        "$patterns = @('*BingNews*','*BingWeather*','*MicrosoftNews*',"
        "'*Weather*','*News*','*Windows.Client.WebExperience*','*Widgets*',"
        "'*Clipchamp*','*MicrosoftTeams*','*MicrosoftOfficeHub*',"
        "'*XboxApp*','*XboxGamingOverlay*','*Xbox.TCUI*','*XboxSpeechToTextOverlay*',"
        "'*SolitaireCollection*','*GetHelp*','*Getstarted*','*YourPhone*',"
        "'*WindowsFeedbackHub*','*ZuneMusic*','*ZuneVideo*'); "
        "$installed = @(Get-AppxPackage -AllUsers | Where-Object { "
        "$name = $_.Name; @($patterns | Where-Object { $name -like $_ }).Count -gt 0 }); "
        "$removed = 0; $installed | ForEach-Object { "
        "try { Remove-AppxPackage -Package $_.PackageFullName -AllUsers -ErrorAction Stop; $removed++ } catch { "
        "try { Remove-AppxPackage -Package $_.PackageFullName -ErrorAction Stop; $removed++ } catch {} } }; "
        "$provisioned = @(Get-AppxProvisionedPackage -Online | Where-Object { "
        "$name = $_.DisplayName; @($patterns | Where-Object { $name -like $_ }).Count -gt 0 }); "
        "$deprovisioned = 0; $provisioned | ForEach-Object { "
        "try { Remove-AppxProvisionedPackage -Online -PackageName $_.PackageName -ErrorAction Stop | Out-Null; $deprovisioned++ } catch {} }; "
        "Write-Output ('Aplicații bloatware eliminate: ' + $removed + '; pachete deprovisionate: ' + $deprovisioned)"
    )
    return _run_windows_command([
        "powershell",
        "-NoProfile",
        "-Command",
        script,
    ])


def remove_edge(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SOFTWARE\Policies\Microsoft\EdgeUpdate",
        "Uninstall{56eb18f8-b008-4cbd-b6d2-8c97fe7e9062}",
        1,
    )
    winget_result = _run_windows_command([
        "winget",
        "uninstall",
        "--id",
        "Microsoft.Edge",
        "--exact",
        "--silent",
        "--source",
        "winget",
        "--accept-source-agreements",
    ])
    return f"Dezinstalare Edge: {winget_result}"


def enable_game_mode(profile_name: str) -> str:
    key = r"HKCU\Software\Microsoft\GameBar"
    results = [
        _set_registry_dword(key, "AutoGameModeEnabled", 1),
        _set_registry_dword(key, "AllowAutoGameMode", 1),
    ]
    return "Windows Game Mode a fost activat." if any("success" in r.lower() for r in results) else "; ".join(results)


def set_power_plan(profile_name: str = "") -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    # All profiles activate Ultimate Performance
    list_out = _run_windows_command(["powercfg", "/list"])
    schemes = {}
    for line in list_out.splitlines():
        match = re.search(r"GUID:\s*([a-f0-9\-]+)\s*\((.+?)\)", line, re.I)
        if match:
            guid = match.group(1).strip()
            name = match.group(2).replace("*", "").strip().lower()
            schemes[name] = guid

    # Look for existing Ultimate Performance scheme (strictly official "Ultimate Performance")
    target_guid = schemes.get("ultimate performance")
    if not target_guid:
        for name, guid in schemes.items():
            if "ultimate performance" in name:
                target_guid = guid
                break

    # If not yet duplicated on this machine, duplicate the template
    if not target_guid:
        dup_res = _run_windows_command(["powercfg", "-duplicatescheme", "e9a42b02-d5df-448d-979d-f5dce4a4c32d"])
        match = re.search(r"GUID:\s*([a-f0-9\-]+)", dup_res, re.I)
        if match:
            target_guid = match.group(1).strip()

    if target_guid:
        act_res = _run_windows_command(["powercfg", "/setactive", target_guid])
        if "not found" not in act_res.lower() and "invalid" not in act_res.lower() and "eroare" not in act_res.lower():
            return "Planul de alimentare a fost setat pe Ultimate Performance (Performanță Maximă)."

    # Fallback to High Performance (scheme_min - NEVER scheme_max which is Power Saver!)
    for name, guid in schemes.items():
        if "high performance" in name or "performanță ridicată" in name:
            target_guid = guid
            break
    if not target_guid:
        target_guid = "scheme_min"

    _run_windows_command(["powercfg", "/setactive", target_guid])
    return "Planul de alimentare a fost setat pe High Performance (Performanță Ridicată)."


def disable_hibernation(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command(["powercfg", "/h", "off"])
    if "success" in res.lower() or not res.strip():
        return "Hibernarea a fost dezactivată (spațiu hiberfil eliberat)."
    if "administrator" in res.lower():
        return "Dezactivarea hibernării necesită drepturi de administrator."
    return res


def disable_transparency(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command([
        "reg",
        "add",
        "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",
        "/v",
        "EnableTransparency",
        "/t",
        "REG_DWORD",
        "/d",
        "0",
        "/f",
    ])
    return "Transparența a fost dezactivată." if "success" in res.lower() else res


def enable_transparency(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command([
        "reg",
        "add",
        "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",
        "/v",
        "EnableTransparency",
        "/t",
        "REG_DWORD",
        "/d",
        "1",
        "/f",
    ])
    return "Transparența a fost activată." if "success" in res.lower() else res


def clear_temp_files(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    result = purge_temp_files()
    return (
        f"Șterse {result.deleted_files} fișiere ({format_byte_size(result.deleted_bytes)}); "
        f"{result.skipped} omise deoarece erau folosite."
    )


def disable_gamebar(profile_name: str) -> str:
    results = [
        _set_registry_dword(
            r"HKCU\Software\Microsoft\GameConfigStore", "GameDVR_Enabled", 0
        ),
        _set_registry_dword(
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0
        ),
    ]
    return "Captura video în fundal (GameBar) a fost dezactivată." if any("success" in r.lower() for r in results) else "; ".join(results)


def disable_background_tasks(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMIN", "100"])
    _run_windows_command(["powercfg", "/setactive", "SCHEME_CURRENT"])
    _set_registry_dword(r"HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 1)
    return "Performanța procesorului și sarcinile de fundal au fost optimizate."


def disable_search_indexing(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    cfg = _run_windows_command(["sc", "config", "WSearch", "start=", "disabled"])
    stop = _run_windows_command(["sc", "stop", "WSearch"])
    if "success" in cfg.lower() or "1062" in stop or "success" in stop.lower():
        return "Serviciul Windows Search a fost dezactivat."
    if "access is denied" in cfg.lower() or "access is denied" in stop.lower():
        return "Dezactivarea Windows Search necesită drepturi de administrator."
    return f"{cfg}; {stop}"


def disable_sysmain(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    cfg = _run_windows_command(["sc", "config", "SysMain", "start=", "disabled"])
    stop = _run_windows_command(["sc", "stop", "SysMain"])
    if "success" in cfg.lower() or "1062" in stop or "success" in stop.lower():
        return "Serviciul SysMain a fost dezactivat."
    if "access is denied" in cfg.lower() or "access is denied" in stop.lower():
        return "Dezactivarea SysMain necesită drepturi de administrator."
    return f"{cfg}; {stop}"


def create_restore_point(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    return _run_windows_command([
        "powershell",
        "-NoProfile",
        "-Command",
        "Checkpoint-Computer -Description 'VATRIXTweaker restore point' -RestorePointType MODIFY_SETTINGS",
    ])


_DISABLED_STARTUP_KEY = r"Software\VATRIXTweaker\DisabledStartup"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _startup_token(value: str) -> str:
    return base64.urlsafe_b64encode(value.encode("utf-8")).decode("ascii").rstrip("=")


def _startup_token_value(value: str) -> str:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode((value + padding).encode("ascii")).decode("utf-8")


def format_startup_display_name(raw: str) -> str:
    low = raw.lower().strip()
    if "securityhealth" in low:
        return "Windows Security"
    if "microsoftedge" in low:
        return "Microsoft Edge"
    if "canva" in low:
        return "Canva"
    if "msteams" in low or low == "teams":
        return "Microsoft Teams"
    if "operabrowserassistant" in low or "browser assistant" in low:
        return "Opera Browser Assistant"
    if "operastable" in low or low == "opera":
        return "Opera Browser"
    if "ollama" in low:
        return "Ollama AI"
    return raw


def get_startup_entries() -> List[dict]:
    """Return all startup entries from Windows Run registry keys, Startup folders, Disabled stores and UWP apps."""
    if not _is_windows():
        return []

    entries = []
    seen = set()

    # 1. Classic Registry Run keys (HKCU, HKLM, WOW6432Node)
    reg_locs = [
        ("HKCU", winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Current user Run"),
        ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "All users Run"),
        ("HKLM-32", winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "All users (32-bit) Run"),
    ]
    for hive_name, hive, subkey, location in reg_locs:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    name, command, _ = winreg.EnumValue(key, index)
                    raw_name = name.strip()
                    if raw_name.lower() in ("wintweaker", "vatrixtweaker"):
                        continue
                    clean_name = format_startup_display_name(raw_name)

                    # Check if Task Manager StartupApproved has marked it disabled
                    is_enabled = True
                    try:
                        approved_sub = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run" if hive_name == "HKCU" else (
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run32" if hive_name == "HKLM-32" else
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
                        )
                        appr_hive = winreg.HKEY_CURRENT_USER if hive_name == "HKCU" else winreg.HKEY_LOCAL_MACHINE
                        with winreg.OpenKey(appr_hive, approved_sub) as ak:
                            val, _ = winreg.QueryValueEx(ak, raw_name)
                            if len(val) > 0 and val[0] % 2 != 0:
                                is_enabled = False
                    except OSError:
                        pass

                    seen.add(raw_name.lower())
                    seen.add(clean_name.lower())
                    entries.append({
                        "id": f"registry|{hive_name}|{raw_name}",
                        "name": clean_name,
                        "raw_name": raw_name,
                        "command": str(command),
                        "location": location,
                        "enabled": is_enabled,
                        "kind": "registry",
                        "hive": hive_name,
                    })
        except OSError:
            pass

    # 2. Disabled Startup keys in VATRIXTweaker and WinTweaker stores
    for store_path in (r"Software\VATRIXTweaker\DisabledStartup", r"Software\WinTweaker\DisabledStartup"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, store_path) as key:
                for index in range(winreg.QueryInfoKey(key)[0]):
                    token = winreg.EnumKey(key, index)
                    try:
                        with winreg.OpenKey(key, token) as entry_key:
                            values = {
                                winreg.EnumValue(entry_key, vi)[0]: winreg.EnumValue(entry_key, vi)[1]
                                for vi in range(winreg.QueryInfoKey(entry_key)[1])
                            }
                        original_id = _startup_token_value(token)
                        raw_name = values.get("RawName") or values.get("Name") or original_id
                        clean_name = format_startup_display_name(raw_name)
                        if raw_name.lower() in ("wintweaker", "vatrixtweaker") or clean_name.lower() in ("wintweaker", "vatrixtweaker"):
                            continue
                        if raw_name.lower() in seen or clean_name.lower() in seen:
                            continue
                        seen.add(raw_name.lower())
                        seen.add(clean_name.lower())
                        entries.append({
                            "id": original_id if original_id.startswith("registry|") else f"disabled|{store_path}|{token}",
                            "name": clean_name,
                            "raw_name": raw_name,
                            "command": values.get("Command", ""),
                            "location": values.get("Location", "Disabled startup"),
                            "enabled": False,
                            "kind": "disabled_store",
                            "hive": values.get("Hive", "HKCU"),
                            "token": token,
                            "store_path": store_path,
                        })
                    except (OSError, UnicodeError):
                        pass
        except OSError:
            pass

    # 3. Startup Folders
    startup_folders = [
        (Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup", "User Startup folder"),
        (Path(os.environ.get("PROGRAMDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup", "All users Startup folder"),
    ]
    for folder, location in startup_folders:
        if not folder.exists():
            continue
        for path in folder.iterdir():
            if path.is_file() and path.name.lower() != "desktop.ini":
                is_disabled = path.name.endswith(".disabled")
                base_file_name = path.name[:-9] if is_disabled else path.name
                clean_name = base_file_name.removesuffix(".lnk")
                if clean_name.lower() in seen or clean_name.lower() in ("wintweaker", "vatrixtweaker"):
                    continue
                seen.add(clean_name.lower())
                seen.add(base_file_name.lower())
                entries.append({
                    "id": f"folder|{path}",
                    "name": format_startup_display_name(clean_name),
                    "raw_name": path.name,
                    "command": str(path),
                    "location": location,
                    "enabled": not is_disabled,
                    "kind": "folder",
                    "path": str(path),
                })

    # 4. AppModel UWP Package StartupTasks (Teams, Spotify, etc.)
    try:
        base = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\SystemAppData"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                pkg = winreg.EnumKey(k, i)
                try:
                    pkg_path = f"{base}\\{pkg}"
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, pkg_path) as pk:
                        for j in range(winreg.QueryInfoKey(pk)[0]):
                            sub = winreg.EnumKey(pk, j)
                            if "startuptask" in sub.lower():
                                task_path = f"{pkg_path}\\{sub}"
                                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, task_path) as tk:
                                    state_val, _ = winreg.QueryValueEx(tk, "State")
                                    app_clean = pkg.split("_")[0]
                                    clean_name = format_startup_display_name(app_clean)
                                    if clean_name.lower() in ("wintweaker", "vatrixtweaker"):
                                        continue
                                    if clean_name.lower() in seen or sub.lower() in seen:
                                        continue
                                    seen.add(clean_name.lower())
                                    seen.add(sub.lower())
                                    entries.append({
                                        "id": f"uwp|{task_path}",
                                        "name": clean_name,
                                        "raw_name": sub,
                                        "command": f"Pachet UWP ({sub})",
                                        "location": "Aplicație Windows (UWP)",
                                        "enabled": (state_val == 2),
                                        "kind": "uwp",
                                        "task_path": task_path,
                                    })
                except OSError:
                    pass
    except OSError:
        pass

    # 5. Remaining StartupApproved items with detectable real commands
    edge_dirs = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / r"Microsoft\Edge\Application\msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / r"Microsoft\Edge\Application\msedge.exe",
    ]
    edge_exe = next((p for p in edge_dirs if p.exists()), None)
    if edge_exe and "microsoft edge" not in seen and "edge" not in seen:
        is_edge_enabled = False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run") as ak:
                for i in range(winreg.QueryInfoKey(ak)[1]):
                    n, v, _ = winreg.EnumValue(ak, i)
                    if "edge" in n.lower() and len(v) > 0 and v[0] % 2 == 0:
                        is_edge_enabled = True
        except OSError:
            pass

        seen.add("microsoft edge")
        seen.add("edge")
        entries.append({
            "id": "known|MicrosoftEdge",
            "name": "Microsoft Edge",
            "raw_name": "MicrosoftEdgeAutoLaunch",
            "command": f'"{edge_exe}" --no-startup-window --win-session-start',
            "location": "Pornire automată Edge",
            "enabled": is_edge_enabled,
            "kind": "registry",
            "hive": "HKCU",
        })

    return sorted(entries, key=lambda item: (not item["enabled"], item["name"].lower()))


def set_startup_entry_enabled(entry: dict, enabled: bool) -> str:
    """Enable or disable one startup entry in its real Windows location."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    try:
        kind = entry.get("kind")
        raw_name = entry.get("raw_name") or entry.get("name")
        hive_name = entry.get("hive") or entry.get("hive_name") or "HKCU"
        hive = winreg.HKEY_LOCAL_MACHINE if hive_name.startswith("HKLM") else winreg.HKEY_CURRENT_USER

        # 1. UWP Startup Tasks
        if kind == "uwp":
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, entry["task_path"], 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, "State", 0, winreg.REG_DWORD, 2 if enabled else 1)
            entry["enabled"] = enabled
            return "Pornirea automată UWP a fost activată." if enabled else "Pornirea automată UWP a fost dezactivată."

        # 2. Startup Folders
        if kind == "folder":
            path = Path(entry["path"])
            if enabled:
                target = path.with_name(path.name[:-9]) if path.name.endswith(".disabled") else path
                if path != target and path.exists():
                    path.rename(target)
                entry["path"] = str(target)
                entry["enabled"] = True
                try:
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder") as ak:
                        b = bytearray(b"\x02\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                        winreg.SetValueEx(ak, target.name, 0, winreg.REG_BINARY, bytes(b))
                except OSError:
                    pass
                return "Pornirea automată a fost activată."
            else:
                target = path.with_name(path.name + ".disabled") if not path.name.endswith(".disabled") else path
                if path != target and path.exists():
                    path.rename(target)
                entry["path"] = str(target)
                entry["enabled"] = False
                try:
                    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder") as ak:
                        b = bytearray(b"\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                        winreg.SetValueEx(ak, path.name, 0, winreg.REG_BINARY, bytes(b))
                except OSError:
                    pass
                return "Pornirea automată a fost dezactivată."

        # 3. Registry Run & Disabled Stores
        if kind in ("registry", "disabled_store", "known_edge") or not enabled:
            if enabled:
                cmd = entry.get("command", "")
                if not cmd:
                    for st in (r"Software\VATRIXTweaker\DisabledStartup", r"Software\WinTweaker\DisabledStartup"):
                        try:
                            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, st) as k:
                                for i in range(winreg.QueryInfoKey(k)[0]):
                                    tok = winreg.EnumKey(k, i)
                                    with winreg.OpenKey(k, tok) as sk:
                                        c_val, _ = winreg.QueryValueEx(sk, "Command")
                                        n_val, _ = winreg.QueryValueEx(sk, "Name")
                                        if raw_name.lower() in (n_val.lower(), tok.lower()):
                                            cmd = c_val
                                            break
                        except OSError:
                            pass
                if not cmd:
                    return "Eroare: comanda aplicației nu a fost găsită."

                # Write to Run key
                with winreg.CreateKey(hive, _RUN_KEY) as k:
                    winreg.SetValueEx(k, raw_name, 0, winreg.REG_SZ, cmd)

                # Delete from DisabledStartup in both VATRIXTweaker and WinTweaker
                for st in (r"Software\VATRIXTweaker\DisabledStartup", r"Software\WinTweaker\DisabledStartup"):
                    try:
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, st, 0, winreg.KEY_SET_VALUE) as sk:
                            tok = entry.get("token") or _startup_token(entry.get("id", ""))
                            winreg.DeleteKey(sk, tok)
                    except OSError:
                        pass

                # Set Task Manager StartupApproved to 0x02 (Enabled)
                try:
                    approved_sub = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
                    with winreg.CreateKey(hive, approved_sub) as ak:
                        b = bytearray(b"\x02\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                        winreg.SetValueEx(ak, raw_name, 0, winreg.REG_BINARY, bytes(b))
                except OSError:
                    pass

                entry["enabled"] = True
                entry["kind"] = "registry"
                return "Pornirea automată a fost activată."

            else:
                # Disabling: Read command if not present
                cmd = entry.get("command", "")
                if not cmd:
                    try:
                        with winreg.OpenKey(hive, _RUN_KEY) as k:
                            cmd, _ = winreg.QueryValueEx(k, raw_name)
                    except OSError:
                        pass

                # Save to DisabledStartup
                tok_id = entry.get("id") or f"registry|{hive_name}|{raw_name}"
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_DISABLED_STARTUP_KEY}\\{_startup_token(tok_id)}") as k:
                    winreg.SetValueEx(k, "Hive", 0, winreg.REG_SZ, hive_name)
                    winreg.SetValueEx(k, "Name", 0, winreg.REG_SZ, entry.get("name") or raw_name)
                    winreg.SetValueEx(k, "RawName", 0, winreg.REG_SZ, raw_name)
                    winreg.SetValueEx(k, "Command", 0, winreg.REG_SZ, cmd)
                    winreg.SetValueEx(k, "Location", 0, winreg.REG_SZ, entry.get("location") or f"{hive_name} Run")

                # Delete from Run key using exact raw_name
                try:
                    with winreg.OpenKey(hive, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                        winreg.DeleteValue(k, raw_name)
                except OSError:
                    pass

                # Set Task Manager StartupApproved to 0x03 (Disabled)
                try:
                    approved_sub = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
                    with winreg.CreateKey(hive, approved_sub) as ak:
                        b = bytearray(b"\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                        winreg.SetValueEx(ak, raw_name, 0, winreg.REG_BINARY, bytes(b))
                except OSError:
                    pass

                entry["enabled"] = False
                entry["kind"] = "disabled_store"
                return "Pornirea automată a fost dezactivată."

        # 4. Approved legacy Task Manager entries
        if kind == "approved":
            with winreg.OpenKey(hive, entry["subkey"], 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
                val, typ = winreg.QueryValueEx(k, entry["val_name"])
                b = bytearray(val) if val else bytearray(b"\x02\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                b[0] = 0x02 if enabled else 0x03
                winreg.SetValueEx(k, entry["val_name"], 0, winreg.REG_BINARY, bytes(b))
            entry["enabled"] = enabled
            return "Pornirea automată a fost activată." if enabled else "Pornirea automată a fost dezactivată."

        return "Stare neschimbată."
    except (OSError, PermissionError) as exc:
        return f"Eroare modificare startup: {exc}"


def disable_startup_entry(entry: dict) -> str:
    """Backward-compatible wrapper used by the legacy Tkinter UI."""
    return set_startup_entry_enabled(entry, False)


def extract_startup_exe_name(command: str) -> str:
    """Extract the executable image name from a startup command."""
    if not command:
        return ""
    import re
    cmd = command.strip()
    match = re.search(r'["\']?([^"\']+\.exe)["\']?', cmd, re.IGNORECASE)
    if match:
        return Path(match.group(1)).name.lower()
    parts = cmd.split()
    if parts:
        return Path(parts[0].strip('"\'')).name.lower()
    return ""


def is_startup_app_running(command: str) -> bool:
    """Return True if the startup app's process is currently running."""
    exe_name = extract_startup_exe_name(command)
    if not exe_name or not _is_windows():
        return False
    try:
        res = _run_silent(["tasklist.exe", "/FI", f"IMAGENAME eq {exe_name}", "/NH"])
        return exe_name.lower() in (res.stdout or "").lower()
    except Exception:
        return False


def launch_startup_app(command: str) -> str:
    """Launch the startup application immediately."""
    if not command or not _is_windows():
        return "Comandă indisponibilă."
    try:
        subprocess.Popen(command, shell=True, **_silent_process_kwargs())
        return "Aplicația a fost pornită."
    except Exception as exc:
        return f"Eroare pornire aplicație: {exc}"


def close_startup_app(command: str) -> str:
    """Terminate the startup application's running process."""
    exe_name = extract_startup_exe_name(command)
    if not exe_name or not _is_windows():
        return "Nume executabil indisponibil."
    try:
        res = _run_silent(["taskkill.exe", "/F", "/IM", exe_name])
        if res.returncode == 0:
            return f"Procesul {exe_name} a fost oprit."
        return f"Procesul {exe_name} nu rulează sau este deja oprit."
    except Exception as exc:
        return f"Eroare închidere proces: {exc}"


def get_installed_programs() -> List[dict]:
    """Query Windows registry for installed applications that can be uninstalled."""
    if not _is_windows():
        return []

    uninstall_keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]

    programs = []
    seen = set()

    for hive, path in uninstall_keys:
        try:
            with winreg.OpenKey(hive, path) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    subkey_name = winreg.EnumKey(k, i)
                    try:
                        with winreg.OpenKey(k, subkey_name) as sk:
                            vals = {}
                            for j in range(winreg.QueryInfoKey(sk)[1]):
                                v_name, v_val, _ = winreg.EnumValue(sk, j)
                                vals[v_name] = v_val

                            disp_name = str(vals.get("DisplayName", "")).strip()
                            uninst_cmd = str(vals.get("UninstallString", "")).strip()
                            quiet_cmd = str(vals.get("QuietUninstallString", "")).strip()
                            publisher = str(vals.get("Publisher", "")).strip()
                            version = str(vals.get("DisplayVersion", "")).strip()
                            install_loc = str(vals.get("InstallLocation", "")).strip()

                            # Filter system updates / hidden components
                            if not disp_name or not uninst_cmd or vals.get("SystemComponent") == 1:
                                continue
                            if disp_name.lower() in seen:
                                continue

                            seen.add(disp_name.lower())
                            programs.append({
                                "name": disp_name,
                                "publisher": publisher,
                                "version": version,
                                "install_loc": install_loc,
                                "uninstall_cmd": uninst_cmd,
                                "quiet_cmd": quiet_cmd or uninst_cmd,
                                "key_name": subkey_name,
                            })
                    except OSError:
                        pass
        except OSError:
            pass

    return sorted(programs, key=lambda x: x["name"].lower())


def uninstall_program(uninstall_cmd: str) -> str:
    """Launch the application's uninstaller."""
    if not uninstall_cmd or not _is_windows():
        return "Comandă de dezinstalare indisponibilă."
    try:
        expanded_cmd = os.path.expandvars(uninstall_cmd)
        subprocess.Popen(expanded_cmd, shell=True, **_silent_process_kwargs())
        return "Programul de dezinstalare a fost pornit."
    except Exception as exc:
        return f"Eroare la lansarea dezinstalării: {exc}"


def open_windows_uninstaller_panel() -> str:
    """Open Windows Programs and Features / Installed Apps settings."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    try:
        subprocess.Popen("explorer.exe ms-settings:appsfeatures", shell=True)
        return "Panoul de dezinstalare a fost deschis."
    except Exception:
        try:
            subprocess.Popen("control.exe appwiz.cpl", shell=True)
            return "Panoul Programe și Caracteristici a fost deschis."
        except Exception as exc:
            return f"Eroare deschidere panou: {exc}"


def set_autostart(enabled: bool) -> str:
    """Enable or disable WinTweaker in the current user's Run key."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    command = f'"{sys.executable}"'
    if not getattr(sys, "frozen", False):
        command += f' "{Path(__file__).resolve()}"'
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(key, "VATRIXTweaker", 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, "VATRIXTweaker")
                except FileNotFoundError:
                    pass
        return "Startup setting updated."
    except (OSError, PermissionError) as exc:
        return f"Startup setting failed: {exc}"


def get_memory_status() -> dict:
    if not _is_windows():
        return {"total": 0, "available": 0, "used": 0}
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong), ("total", ctypes.c_ulonglong), ("available", ctypes.c_ulonglong), ("total_page", ctypes.c_ulonglong), ("available_page", ctypes.c_ulonglong), ("total_virtual", ctypes.c_ulonglong), ("available_virtual", ctypes.c_ulonglong), ("available_extended", ctypes.c_ulonglong)]
    status = MemoryStatus()
    status.length = ctypes.sizeof(MemoryStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return {"total": status.total, "available": status.available, "used": status.total - status.available}


DEFAULT_GAME_PROCESSES = [
    "cs2.exe", "valorant.exe", "valorant-win64-shipping.exe",
    "fortniteclient-win64-shipping.exe", "r5apex.exe", "apex_legends.exe",
    "gta5.exe", "gta5_enhanced.exe", "rdr2.exe", "cyberpunk2077.exe",
    "witcher3.exe", "eldenring.exe", "darksoulsiii.exe", "sekiro.exe",
    "baldursgate3.exe", "bg3_dx11.exe", "bg3.exe",
    "overwatch.exe", "overwatch_2.exe", "minecraft.windows.exe",
    "javaw.exe", "league of legends.exe", "leagueclient.exe",
    "dota2.exe", "hl2.exe", "cod.exe", "cod24-cod.exe",
    "mw3.exe", "mw2.exe", "blackops6.exe", "warzone.exe",
    "pubg.exe", "tslgame.exe", "rustclient.exe", "rust.exe",
    "destiny2.exe", "starfield.exe", "forzahorizon5.exe",
    "forzahorizon4.exe", "forzamotorsport.exe", "robloxplayerbeta.exe",
    "rocketleague.exe", "deadbydaylight.exe", "dbd.exe",
    "rainbow6.exe", "rainbowsix_vulkan.exe", "rainbowsix.exe",
    "fc25.exe", "fc24.exe", "efootball.exe", "nba2k25.exe",
]


def get_running_game_processes(game_names: Iterable[str]) -> List[str]:
    wanted = {str(name).strip().lower() for name in game_names if str(name).strip()}
    if not wanted:
        return []
    running = set()
    try:
        for process in psutil.process_iter(["name"]):
            name = str(process.info.get("name") or "").strip().lower()
            if name in wanted:
                running.add(name)
    except (OSError, psutil.Error):
        pass
    return sorted(running)


def get_active_power_scheme() -> Optional[str]:
    if not _is_windows():
        return None
    result = _run_windows_command(["powercfg", "/getactivescheme"])
    match = re.search(r"([a-f0-9]{8}-[a-f0-9-]{27})", result, re.I)
    return match.group(1).lower() if match else None


_GAME_BOOST_ORIGINAL: dict = {}


def _reg_read_dword(root, path: str, name: str) -> Optional[int]:
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return int(value)
    except (FileNotFoundError, OSError, ValueError):
        return None


def _reg_write_dword(root, path: str, name: str, value: int) -> bool:
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(value))
        return True
    except OSError:
        return False


def _set_game_process_priority(game_names: Optional[Iterable[str]]) -> None:
    if not game_names or not _is_windows():
        return
    wanted = {str(name).strip().lower() for name in game_names if str(name).strip()}
    if not wanted:
        return
    high = getattr(psutil, "HIGH_PRIORITY_CLASS", None)
    if high is None:
        return
    try:
        for process in psutil.process_iter(["name"]):
            name = str(process.info.get("name") or "").strip().lower()
            if name in wanted:
                try:
                    process.nice(high)
                except (psutil.Error, OSError):
                    pass
    except (psutil.Error, OSError):
        pass


def _restore_game_boost_registry() -> None:
    original = _GAME_BOOST_ORIGINAL
    if not original:
        return
    if original.get("win32_priority") is not None:
        _reg_write_dword(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\PriorityControl",
            "Win32PrioritySeparation",
            original["win32_priority"],
        )
    if original.get("game_dvr") is not None:
        _reg_write_dword(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
            "AppCaptureEnabled",
            original["game_dvr"],
        )
    if original.get("game_mode") is not None:
        _reg_write_dword(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\GameBar",
            "AutoGameModeEnabled",
            original["game_mode"],
        )
    original.clear()


def activate_game_power_boost(game_names: Optional[Iterable[str]] = None) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    if not _GAME_BOOST_ORIGINAL:
        _GAME_BOOST_ORIGINAL["win32_priority"] = _reg_read_dword(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\PriorityControl",
            "Win32PrioritySeparation",
        )
        _GAME_BOOST_ORIGINAL["game_dvr"] = _reg_read_dword(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
            "AppCaptureEnabled",
        )
        _GAME_BOOST_ORIGINAL["game_mode"] = _reg_read_dword(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\GameBar",
            "AutoGameModeEnabled",
        )

    # Foreground priority boost + disable background capture + enable Game Mode
    _reg_write_dword(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\PriorityControl",
        "Win32PrioritySeparation",
        0x26,
    )
    _reg_write_dword(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
        "AppCaptureEnabled",
        0,
    )
    _reg_write_dword(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\GameBar",
        "AutoGameModeEnabled",
        1,
    )

    _set_game_process_priority(game_names)
    _run_windows_command(
        ["powercfg", "/setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"]
    )
    return flush_ram()


def restore_power_scheme(power_scheme: Optional[str]) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    restored = False
    if power_scheme:
        result = _run_windows_command(["powercfg", "/setactive", power_scheme])
        if "error" not in result.lower() and "invalid" not in result.lower():
            restored = True
    _restore_game_boost_registry()
    if restored:
        return "Planul de alimentare inițial a fost restaurat."
    return "Planul de alimentare inițial nu a putut fi restaurat."


def run_latency_benchmark(duration_seconds: float = 5.0) -> dict:
    """Run a local CPU/RAM/disk quick benchmark."""
    if not _is_windows():
        return {"error": "Disponibil doar pe Windows."}

    duration_seconds = max(1.0, float(duration_seconds))
    cpu_samples = []
    cpu_start = time.perf_counter()
    checksum = 0
    rounds = 0
    payload = b"VATRIXTweaker" * 8192

    while time.perf_counter() - cpu_start < duration_seconds:
        checksum = (checksum + int.from_bytes(hashlib.sha256(payload).digest()[:8], "little")) & 0xFFFFFFFF
        rounds += 1
        if rounds % 8 == 0:
            cpu_samples.append(psutil.cpu_percent(interval=0.05))

    elapsed = max(time.perf_counter() - cpu_start, 0.001)
    cpu_usage = round(sum(cpu_samples) / len(cpu_samples), 1) if cpu_samples else psutil.cpu_percent(interval=0.1)

    memory = get_memory_status()
    total = int(memory["total"])
    used = int(memory["used"])
    ram_used_percent = round((used / total * 100), 1) if total else 0.0

    temp_path = None
    read_mb_s = 0.0
    write_mb_s = 0.0
    block = os.urandom(1024 * 1024)
    try:
        fd, temp_path = tempfile.mkstemp(prefix="vatrix_benchmark_", suffix=".bin")
        os.close(fd)
        write_start = time.perf_counter()
        with open(temp_path, "wb", buffering=0) as handle:
            for _ in range(32):
                handle.write(block)
        write_elapsed = max(time.perf_counter() - write_start, 0.001)
        write_mb_s = round(32 / write_elapsed, 1)

        read_start = time.perf_counter()
        read_bytes = 0
        with open(temp_path, "rb", buffering=0) as handle:
            while True:
                data = handle.read(1024 * 1024)
                if not data:
                    break
                read_bytes += len(data)
        read_elapsed = max(time.perf_counter() - read_start, 0.001)
        read_mb_s = round((read_bytes / (1024 * 1024)) / read_elapsed, 1)
    except OSError:
        pass
    finally:
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass

    cpu_score = min(100, round((rounds / elapsed) / 200 * 100))
    average_disk_mb_s = (read_mb_s + write_mb_s) / 2
    disk_score = min(100, round(average_disk_mb_s / 1000 * 100))
    ram_score = min(100, max(0, round(100 - ram_used_percent)))
    score = min(
        100,
        max(0, round((cpu_score * 0.45) + (disk_score * 0.35) + (ram_score * 0.20))),
    )

    return {
        "score": score,
        "cpu_usage": cpu_usage,
        "cpu_rounds": rounds,
        "ram_used_percent": ram_used_percent,
        "ram_used_gb": round(used / (1024 ** 3), 1),
        "ram_total_gb": round(total / (1024 ** 3), 1),
        "disk_read_mb_s": read_mb_s,
        "disk_write_mb_s": write_mb_s,
        "elapsed_seconds": round(elapsed, 2),
        "checksum": checksum,
    }


def flush_ram() -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    before = get_memory_status()["available"]
    try:
        tasklist = _run_silent(["tasklist", "/fo", "csv", "/nh"])
        process_ids = []
        for row in csv.reader(io.StringIO(tasklist.stdout or "")):
            if len(row) >= 2 and row[1].isdigit():
                process_ids.append(int(row[1]))
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        handles = 0
        for pid in process_ids:
            handle = kernel32.OpenProcess(0x0400 | 0x0100, False, pid)
            if handle:
                if psapi.EmptyWorkingSet(handle):
                    handles += 1
                kernel32.CloseHandle(handle)
        after = get_memory_status()["available"]
        freed = max(0, after - before)
        return f"RAM optimized: {freed // (1024 * 1024)} MB released across {handles} processes."
    except (OSError, RuntimeError) as exc:
        return f"RAM optimization failed: {exc}"


def get_battery_status() -> dict:
    """Read battery status through CIM without creating a report on disk."""
    if not _is_windows():
        return {"available": False, "message": "Battery information is available only on Windows."}
    script = (
        "$out = @{available = $false}; "
        "$b = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1 "
        "Name,DeviceID,EstimatedChargeRemaining,BatteryStatus,DesignVoltage,EstimatedRunTime; "
        "if ($b) { $out.available = $true; $out.battery = $b; "
        "$s = Get-CimInstance -Namespace root\\wmi -ClassName BatteryStaticData -ErrorAction SilentlyContinue | Select-Object -First 1 DesignedCapacity; "
        "$f = Get-CimInstance -Namespace root\\wmi -ClassName BatteryFullChargedCapacity -ErrorAction SilentlyContinue | Select-Object -First 1 FullChargedCapacity; "
        "$r = Get-CimInstance -Namespace root\\wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue | Select-Object -First 1 ChargeRate,DischargeRate,Charging,Discharging,PowerOnline; "
        "if ($s) { $out.static = $s }; if ($f) { $out.full = $f }; if ($r) { $out.rate = $r } }; "
        "$out | ConvertTo-Json -Compress"
    )
    try:
        result = _run_silent(["powershell", "-NoProfile", "-Command", script])
        data = json.loads(result.stdout.strip() or '{"available":false}')
        return data
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return {"available": False, "message": str(exc)}


def get_system_specs() -> dict:
    """Collect detailed hardware and operating system information through CIM."""
    if not _is_windows():
        return {}
    script = (
        "$cpu = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Select-Object -First 1 "
        "Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed,CurrentClockSpeed; "
        "$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue | Select-Object -First 1 "
        "Caption,Version,BuildNumber,OSArchitecture,LastBootUpTime,InstallDate; "
        "$gpu = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Select-Object Name,DriverVersion,AdapterRAM,CurrentHorizontalResolution,CurrentVerticalResolution,CurrentRefreshRate); "
        "$mem = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction SilentlyContinue | Select-Object Capacity,Speed,ConfiguredClockSpeed,Manufacturer,FormFactor); "
        "$disk = @(Get-CimInstance Win32_DiskDrive -ErrorAction SilentlyContinue | Select-Object Model,Size,InterfaceType); "
        "$board = Get-CimInstance Win32_BaseBoard -ErrorAction SilentlyContinue | Select-Object -First 1 Manufacturer,Product; "
        "$bios = Get-CimInstance Win32_BIOS -ErrorAction SilentlyContinue | Select-Object -First 1 Manufacturer,SMBIOSBIOSVersion; "
        "$sys = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue | Select-Object -First 1 Manufacturer,Model,SystemFamily; "
        "$net = @(Get-CimInstance Win32_NetworkAdapter -Filter 'PhysicalAdapter=true AND NetEnabled=true' -ErrorAction SilentlyContinue | Select-Object -First 3 Name,Speed); "
        "[pscustomobject]@{cpu=$cpu;os=$os;gpu=$gpu;memory=$mem;disks=$disk;board=$board;bios=$bios;system=$sys;network=$net} | ConvertTo-Json -Depth 3 -Compress"
    )
    try:
        result = _run_silent(["powershell", "-NoProfile", "-Command", script])
        return json.loads(result.stdout.strip() or "{}")
    except (OSError, ValueError, json.JSONDecodeError):
        return {}


def get_hardware_info() -> tuple[dict, dict]:
    """Collect system specs and battery wear concurrently to minimize wait time."""
    with ThreadPoolExecutor(max_workers=2) as executor:
        specs_future = executor.submit(get_system_specs)
        battery_future = executor.submit(get_battery_status)
        return specs_future.result(), battery_future.result()


def cleanup_update_residue(preview: bool = True) -> str:
    """Preview or clean Windows update residue after explicit user confirmation."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    targets = [
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "SoftwareDistribution" / "Download",
        Path(os.environ.get("SystemDrive", "C:")) / "Windows.old",
    ]
    existing = [str(path) for path in targets if path.exists()]
    if preview:
        return "Ținte găsite: " + (", ".join(existing) if existing else "niciuna")
    cleanup = (
        "DISM.exe /Online /Cleanup-Image /StartComponentCleanup; "
        "$download = Join-Path $env:SystemRoot 'SoftwareDistribution\\Download'; "
        "if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download -Recurse -Force -ErrorAction SilentlyContinue }; "
        "$old = Join-Path $env:SystemDrive 'Windows.old'; "
        "if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction Stop }; "
        "Write-Output 'Windows update residue cleanup completed.'"
    )
    return _run_windows_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cleanup])


def run_periodic_maintenance() -> str:
    """Run conservative maintenance tasks; no registry or service changes."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    ram_result = flush_ram()
    recycle = _run_windows_command([
        "powershell", "-NoProfile", "-Command",
        "Clear-RecycleBin -Force -ErrorAction SilentlyContinue; Write-Output 'Recycle Bin cleaned.'",
    ])
    return f"{ram_result} {recycle}".strip()


def clean_browser_cache(browser: str, include_cookies: bool = False) -> str:
    """Remove only known cache folders for a selected browser."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    roaming = Path(os.environ.get("APPDATA", ""))
    locations = {
        "chrome": [local / r"Google\Chrome\User Data\Default\Cache", local / r"Google\Chrome\User Data\Default\Code Cache"],
        "edge": [local / r"Microsoft\Edge\User Data\Default\Cache", local / r"Microsoft\Edge\User Data\Default\Code Cache"],
        "firefox": [roaming / r"Mozilla\Firefox\Profiles"],
    }
    targets = locations.get(browser.lower(), [])
    if browser.lower() == "firefox":
        targets = [profile / name for profile in targets[0].glob("*") for name in ("cache2", "startupCache") if profile.is_dir()]
    removed = 0
    for target in targets:
        if not target.exists():
            continue
        try:
            if target.is_dir():
                shutil.rmtree(target, ignore_errors=True)
            else:
                target.unlink(missing_ok=True)
            removed += 1
        except OSError:
            continue
    if include_cookies:
        cookie_names = {"chrome": "Cookies", "edge": "Cookies", "firefox": "cookies.sqlite"}
        cookie_name = cookie_names.get(browser.lower())
        if cookie_name:
            roots = [local / r"Google\Chrome\User Data\Default", local / r"Microsoft\Edge\User Data\Default"] if browser.lower() != "firefox" else [roaming / r"Mozilla\Firefox\Profiles"]
            for root in roots:
                for cookie in root.rglob(cookie_name):
                    try:
                        cookie.unlink(missing_ok=True); removed += 1
                    except OSError:
                        pass
    return f"{browser}: {removed} locații curățate. Închide browserul pentru rezultate complete."


def set_windows_update_paused(paused: bool) -> str:
    """Pause or restore Windows Update service; requires administrator rights."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    if paused:
        commands = [["sc.exe", "stop", "wuauserv"], ["sc.exe", "config", "wuauserv", "start=", "disabled"]]
    else:
        commands = [["sc.exe", "config", "wuauserv", "start=", "auto"], ["sc.exe", "start", "wuauserv"]]
    results = []
    for command in commands:
        result = _run_silent(command)
        results.append((result.stdout or result.stderr).strip())
    return " ".join(item for item in results if item) or "Windows Update setting updated."


class _SERVICE_STATUS(ctypes.Structure):
    _fields_ = [
        ("dwServiceType", ctypes.c_ulong),
        ("dwCurrentState", ctypes.c_ulong),
        ("dwControlsAccepted", ctypes.c_ulong),
        ("dwWin32ExitCode", ctypes.c_ulong),
        ("dwServiceSpecificExitCode", ctypes.c_ulong),
        ("dwCheckPoint", ctypes.c_ulong),
        ("dwWaitHint", ctypes.c_ulong),
    ]


def get_service_info(service_name: str) -> dict:
    """Read detailed service parameters directly from Windows registry and in-process SCManager in <1ms."""
    if not _is_windows():
        return {
            "exists": False,
            "enabled": False,
            "running": False,
            "start_type": None,
            "start_type_text": "N/A",
            "status_text": "Disponibil doar pe Windows",
        }

    start_type = None
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"SYSTEM\\CurrentControlSet\\Services\\{service_name}") as k:
            start_type, _ = winreg.QueryValueEx(k, "Start")
    except OSError:
        pass

    if start_type is None:
        return {
            "exists": False,
            "enabled": False,
            "running": False,
            "start_type": None,
            "start_type_text": "Neinstalat",
            "status_text": "Serviciu negasit",
        }

    is_disabled = (start_type == 4)
    is_enabled = not is_disabled

    # In-process Windows SCManager query (instantaneous, 0ms)
    is_running = False
    advapi = ctypes.windll.advapi32
    advapi.OpenSCManagerW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong]
    advapi.OpenSCManagerW.restype = ctypes.c_void_p
    advapi.OpenServiceW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_ulong]
    advapi.OpenServiceW.restype = ctypes.c_void_p
    advapi.CloseServiceHandle.argtypes = [ctypes.c_void_p]
    advapi.CloseServiceHandle.restype = ctypes.c_long
    advapi.QueryServiceStatus.argtypes = [ctypes.c_void_p, ctypes.POINTER(_SERVICE_STATUS)]
    advapi.QueryServiceStatus.restype = ctypes.c_long

    sch = advapi.OpenSCManagerW(None, None, 0x0001)  # SC_MANAGER_CONNECT
    if sch:
        sh = advapi.OpenServiceW(sch, service_name, 0x0004)  # SERVICE_QUERY_STATUS
        if sh:
            st = _SERVICE_STATUS()
            if advapi.QueryServiceStatus(sh, ctypes.byref(st)):
                is_running = (st.dwCurrentState == 4)  # 4 = SERVICE_RUNNING
            advapi.CloseServiceHandle(sh)
        advapi.CloseServiceHandle(sch)

    # Special handling for Delivery Optimization (DoSvc)
    if service_name.lower() in ("dosvc", "deliveryoptimization"):
        do_policy = None
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization") as k:
                do_policy, _ = winreg.QueryValueEx(k, "DODownloadMode")
        except OSError:
            pass
        if do_policy is None:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\DeliveryOptimization") as k:
                    do_policy, _ = winreg.QueryValueEx(k, "SystemSettingsDownloadMode")
            except OSError:
                pass
        if do_policy == 0 or start_type == 4:
            is_disabled = True
            is_enabled = False

    start_type_map = {
        0: "Boot",
        1: "System",
        2: "Automat",
        3: "Manual",
        4: "Dezactivat",
    }
    st_text = start_type_map.get(start_type, str(start_type))

    if is_running:
        status_text = f"Rulează • {st_text}"
    elif is_disabled:
        status_text = "Oprit • Dezactivat"
    else:
        status_text = f"Oprit • {st_text}"

    return {
        "exists": True,
        "enabled": is_enabled,
        "running": is_running,
        "start_type": start_type,
        "start_type_text": st_text,
        "status_text": status_text,
    }


def get_windows_service_state(service_name: str) -> bool | None:
    """Return True when a service is not disabled, False when disabled."""
    info = get_service_info(service_name)
    if not info.get("exists"):
        return None
    return bool(info.get("enabled"))


def set_windows_service_state(service_name: str, enabled: bool) -> str:
    """Enable/start or stop/disable a Windows service safely without false failures."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    # Special handling for Delivery Optimization (Windows blocks 'sc.exe config DoSvc' via API)
    if service_name.lower() in ("dosvc", "deliveryoptimization"):
        if enabled:
            _set_registry_dword(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization", "DODownloadMode", 1)
            _set_registry_dword(r"HKCU\Software\Microsoft\Windows\CurrentVersion\DeliveryOptimization", "SystemSettingsDownloadMode", 1)
            _set_registry_dword(r"HKLM\SYSTEM\CurrentControlSet\Services\DoSvc", "Start", 3)
            _run_silent(["sc.exe", "start", "DoSvc"])
            _run_silent(["powershell", "-NoProfile", "-Command", "Start-Service -Name DoSvc -ErrorAction SilentlyContinue"])
            return "Serviciul Delivery Optimization a fost activat (P2P activ)."
        else:
            _run_silent(["sc.exe", "stop", "DoSvc"])
            _run_silent(["powershell", "-NoProfile", "-Command", "Stop-Service -Name DoSvc -Force -ErrorAction SilentlyContinue"])
            _run_silent(["taskkill.exe", "/F", "/FI", "SERVICES eq DoSvc"])
            _set_registry_dword(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization", "DODownloadMode", 0)
            _set_registry_dword(r"HKCU\Software\Microsoft\Windows\CurrentVersion\DeliveryOptimization", "SystemSettingsDownloadMode", 0)
            _set_registry_dword(r"HKLM\SYSTEM\CurrentControlSet\Services\DoSvc", "Start", 4)
            return "Serviciul Delivery Optimization a fost oprit si dezactivat (P2P oprit)."

    if enabled:
        config_res = _run_silent(["sc.exe", "config", service_name, "start=", "auto"])
        if config_res.returncode != 0:
            err = (config_res.stderr or config_res.stdout or "").strip()
            return f"Eroare configurare serviciu: {err}"
        start_res = _run_silent(["sc.exe", "start", service_name])
        start_out = (start_res.stdout or start_res.stderr or "").strip()
        if start_res.returncode != 0 and "1056" not in start_out:
            return f"Serviciu setat pe Automat ({start_out})"
        return f"Serviciul {service_name} a fost activat (Automat, pornit)."
    else:
        _run_silent(["sc.exe", "stop", service_name])
        config_res = _run_silent(["sc.exe", "config", service_name, "start=", "disabled"])
        if config_res.returncode != 0:
            err = (config_res.stderr or config_res.stdout or "").strip()
            return f"Eroare dezactivare serviciu: {err}"
        return f"Serviciul {service_name} a fost oprit și dezactivat."


def detect_optimization_drift(selected_ids: Iterable[str]) -> list[str]:
    """Return known optimization IDs whose observable value no longer matches."""
    if not _is_windows():
        return []
    drift: list[str] = []
    checks = {
        "telemetry": (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", 0),
        "transparency": (r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 0),
        "search_indexing": (r"HKLM\SYSTEM\CurrentControlSet\Services\WSearch", "Start", 4),
        "sysmain": (r"HKLM\SYSTEM\CurrentControlSet\Services\SysMain", "Start", 4),
    }
    for action_id in selected_ids:
        check = checks.get(action_id)
        if not check:
            continue
        key_path, name, expected = check
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE if key_path.startswith("HKLM") else winreg.HKEY_CURRENT_USER, key_path.replace("HKLM\\", "").replace("HKCU\\", "")) as key:
                value, _ = winreg.QueryValueEx(key, name)
            if int(value) != expected:
                drift.append(action_id)
        except (OSError, ValueError):
            drift.append(action_id)
    return drift


def get_optimization_state(action_id: str, handler: str | None = None) -> str:
    """Return whether a tweak is already active, can be applied, or is unknown."""
    if not _is_windows():
        return "unknown"
    if action_id == "power_plan":
        try:
            res = _run_silent(["powercfg", "/getactivescheme"])
            out = (res.stdout or "").lower()
            if "ultimate performance" in out:
                return "already_applied"
            return "can_apply"
        except Exception:
            return "can_apply"
    checks = {
        "telemetry": (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", 0),
        "transparency": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 0 if handler != "enable_transparency" else 1),
        "shadows": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "ListviewShadow", 0),
        "hibernate": (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled", 0),
        "gamebar": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0),
        "game_mode": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\GameBar", "AutoGameModeEnabled", 1),
        "nagle": (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", 0xffffffff),
        "spectre_meltdown": (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management", "FeatureSettingsOverride", 3),
        "background_apps": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 1),
        "startup_delay": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", "StartupDelayInMSec", 0),
        "search_indexing": (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\WSearch", "Start", 2 if handler == "enable_search_indexing" else 4),
        "sysmain": (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\SysMain", "Start", 4),
        "show_file_extensions": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "HideFileExt", 0),
        "disable_recent_items_tracking": (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_TrackDocs", 0),
    }
    check = checks.get(action_id)
    if check is None:
        return "unknown"
    hive, path, name, expected = check
    try:
        with winreg.OpenKey(hive, path) as key:
            value, _ = winreg.QueryValueEx(key, name)
        return "already_applied" if int(value) == expected else "can_apply"
    except (OSError, TypeError, ValueError):
        return "can_apply"


def check_updates(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    return "Verifică în Windows Update și în Task Scheduler dacă există procese de fundal inutile."


def disable_shadows(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command([
        "reg",
        "add",
        "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced",
        "/v",
        "ListviewShadow",
        "/t",
        "REG_DWORD",
        "/d",
        "0",
        "/f",
    ])
    return "Umbrele de sistem au fost dezactivate." if "success" in res.lower() else res


def disable_telemetry(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    results = [
        _set_registry_dword(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", 0),
        _set_registry_dword(r"HKCU\Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0),
    ]
    return "Telemetria Windows a fost dezactivată." if any("success" in r.lower() for r in results) else "; ".join(results)


def clean_prefetch(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    script = "Get-ChildItem -LiteralPath $env:SystemRoot\\Prefetch -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue"
    res = _run_windows_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])
    if "success" in res.lower() or not res.strip():
        return "Cache-ul Prefetch a fost curățat."
    return res


def enable_msi_mode(profile_name: str) -> str:
    """Enable MSI interrupts for PCI display adapter devices."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    script = (
        "$enum='HKLM:\\SYSTEM\\CurrentControlSet\\Enum'; "
        "$count=0; "
        "Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Class -eq 'Display' -and $_.InstanceId -like 'PCI*' } | "
        "ForEach-Object { "
        "$devicePath=Join-Path $enum $_.InstanceId; "
        "$propertiesPath=Join-Path $devicePath 'Device Parameters\\Interrupt Management\\MessageSignaledInterruptProperties'; "
        "New-Item -Path $propertiesPath -Force -ErrorAction SilentlyContinue | Out-Null; "
        "New-ItemProperty -Path $propertiesPath -Name MsiSupported -PropertyType DWord -Value 1 -Force -ErrorAction SilentlyContinue | Out-Null; "
        "$count++ "
        "}; "
        "Write-Output (\"MSI Mode enabled for $count GPU device(s).\")"
    )
    res = _run_windows_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])
    if "gpu" in res.lower() or "msi" in res.lower() or "success" in res.lower():
        return f"MSI Mode activat pentru GPU. Repornirea Windows este recomandată. ({res.strip()})"
    if not res.strip():
        return "MSI Mode a fost aplicat dispozitivului GPU. Repornirea Windows este recomandată."
    return res


def disable_spectre_meltdown(profile_name: str) -> str:
    """Disable Windows CPU speculative-execution mitigations for gaming."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    script = (
        "$p='HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management'; "
        "New-ItemProperty -Path $p -Name FeatureSettingsOverride -PropertyType DWord -Value 3 -Force | Out-Null; "
        "New-ItemProperty -Path $p -Name FeatureSettingsOverrideMask -PropertyType DWord -Value 3 -Force | Out-Null; "
        "Write-Output 'Spectre Meltdown mitigations disabled.'"
    )
    res = _run_windows_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])
    if "spectre meltdown" in res.lower() or "success" in res.lower() or not res.strip():
        return "Mitigările Spectre/Meltdown au fost dezactivate. Protecția sistemului este redusă."
    return res


def disable_core_parking(profile_name: str) -> str:
    """Keep all logical cores available by setting core parking minimum cores to 100%."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."

    processor_subgroup = "54533251-82be-4824-96c1-8b60b50d1dd1"
    core_parking_min_cores = "0cc5b647-c1df-4637-82ad-0e0e49ef7f22"

    list_out = _run_windows_command(["powercfg", "/list"])
    scheme_guids = list(dict.fromkeys(
        guid.lower()
        for guid in re.findall(r"GUID:\s*([a-f0-9-]{36})", list_out, re.I)
    ))
    if not scheme_guids:
        active = _run_silent(["powercfg", "/getactivescheme"])
        match = re.search(r"([a-f0-9-]{36})", (active.stdout or ""), re.I)
        scheme_guids = [match.group(1).lower()] if match else ["scheme_current"]

    for scheme in scheme_guids:
        _run_windows_command([
            "powercfg", "/setacvalueindex", scheme,
            processor_subgroup, core_parking_min_cores, "100",
        ])
        _run_windows_command([
            "powercfg", "/setdcvalueindex", scheme,
            processor_subgroup, core_parking_min_cores, "100",
        ])

    active_scheme = None
    for line in list_out.splitlines():
        if "*" in line:
            active_match = re.search(r"GUID:\s*([a-f0-9-]{36})", line, re.I)
            if active_match:
                active_scheme = active_match.group(1)
                break
    if active_scheme:
        _run_windows_command(["powercfg", "/setactive", active_scheme])
    else:
        _run_windows_command(["powercfg", "/setactive", "scheme_current"])
    return "Core Parking a fost dezactivat: toate nucleele sunt configurate pentru utilizare disponibilă."


def optimize_network_gaming_mode(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    script = (
        "$base='HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces'; "
        "Get-ChildItem $base -ErrorAction SilentlyContinue | ForEach-Object { "
        "New-ItemProperty -Path $_.PSPath -Name TcpAckFrequency -PropertyType DWord -Value 1 -Force | Out-Null; "
        "New-ItemProperty -Path $_.PSPath -Name TCPNoDelay -PropertyType DWord -Value 1 -Force | Out-Null }; "
        "$profile='HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile'; "
        "New-ItemProperty -Path $profile -Name NetworkThrottlingIndex -PropertyType DWord -Value 0xffffffff -Force | Out-Null; "
        "New-ItemProperty -Path $profile -Name SystemResponsiveness -PropertyType DWord -Value 0 -Force | Out-Null; "
        "Write-Output 'Network Gaming Mode enabled.'"
    )
    res = _run_windows_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])
    if "network gaming mode" in res.lower() or "success" in res.lower() or not res.strip():
        return "Network Gaming Mode activat: Nagle și limitarea rețelei au fost dezactivate."
    return res


def optimize_nagle(profile_name: str) -> str:
    """Backward-compatible handler name for saved profiles and integrations."""
    return optimize_network_gaming_mode(profile_name)


def disable_animations(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_value(r"HKCU\Control Panel\Desktop\WindowMetrics", "MinAnimate", "REG_SZ", "0")
    _set_registry_dword(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAnimations", 0)
    res = _run_windows_command([
        "reg",
        "add",
        "HKCU\\Control Panel\\Desktop",
        "/v",
        "UserPreferencesMask",
        "/t",
        "REG_BINARY",
        "/d",
        "90000000",
        "/f",
    ])
    return "Animațiile de sistem au fost dezactivate." if "success" in res.lower() else res


def _run_powershell(script: str) -> str:
    return _run_windows_command(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script]
    )


def disable_vbs(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard",
        "EnableVirtualizationBasedSecurity",
        0,
    )
    res = _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity",
        "Enabled",
        0,
    )
    if "success" in res.lower():
        return "VBS / Memory Integrity dezactivat (necesită restart)."
    return res


def disable_dynamic_tick(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command(["bcdedit", "/set", "disabledynamictick", "yes"])
    if "success" in res.lower() or not res.strip():
        return "Dynamic Tick dezactivat (necesită restart)."
    return res


def set_win32_priority(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl",
        "Win32PrioritySeparation",
        0x26,
    )
    if "success" in res.lower():
        return "Win32PrioritySeparation setat pentru prioritizarea jocurilor."
    return res


def disable_gamedvr(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(r"HKCU\System\GameConfigStore", "GameDVR", 0)
    res = _set_registry_dword(
        r"HKCU\System\GameConfigStore", "GameDVR_FSEBehaviorMode", 2
    )
    _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0
    )
    if "success" in res.lower():
        return "GameDVR și Fullscreen Optimizations dezactivate."
    return res


def disable_memory_compression(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_powershell("Get-MMAgent | Set-MMAgent -MemoryCompression $false")
    if not res.strip() or "success" in res.lower():
        return "Compresia memoriei dezactivată (necesită restart)."
    return res


def dism_component_cleanup(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command(
        ["dism", "/Online", "/Cleanup-Image", "/StartComponentCleanup"]
    )
    if "success" in res.lower() or "completed" in res.lower() or not res.strip():
        return "Curățarea componentelor WinSxS a fost pornită."
    return res


def clean_windows_update_cache(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["net", "stop", "wuauserv"])
    _run_windows_command(["net", "stop", "bits"])
    res = _run_powershell(
        "Remove-Item -Path 'C:\\Windows\\SoftwareDistribution\\Download\\*' "
        "-Recurse -Force -ErrorAction SilentlyContinue"
    )
    _run_windows_command(["net", "start", "bits"])
    _run_windows_command(["net", "start", "wuauserv"])
    if not res.strip() or "success" in res.lower():
        return "Cache-ul Windows Update a fost golit."
    return res


def rebuild_icon_cache(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["taskkill", "/f", "/im", "explorer.exe"])
    _run_powershell(
        "Remove-Item -Path \"$env:LOCALAPPDATA\\IconCache.db\" -Force -ErrorAction SilentlyContinue; "
        "Remove-Item -Path \"$env:LOCALAPPDATA\\Microsoft\\Windows\\Explorer\\iconcache*\" "
        "-Force -ErrorAction SilentlyContinue"
    )
    _run_windows_command(["start", "explorer.exe"])
    return "Cache-ul de iconițe a fost reconstruit."


def flush_dns_reset_network(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["ipconfig", "/flushdns"])
    _run_windows_command(["netsh", "winsock", "reset"])
    _run_windows_command(["netsh", "int", "ip", "reset"])
    return "DNS, Winsock și IP au fost resetate (necesită restart)."


def set_tcp_autotuning(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _run_windows_command(
        ["netsh", "int", "tcp", "set", "global", "autotuninglevel=normal"]
    )
    if "ok" in res.lower() or not res.strip():
        return "TCP autotuning setat la normal."
    return res


def disable_tips_suggestions(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    base = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
    _set_registry_dword(base, "SilentInstalledAppsEnabled", 0)
    _set_registry_dword(base, "SystemPaneSuggestionsEnabled", 0)
    _set_registry_dword(base, "SoftLandingEnabled", 0)
    res = _set_registry_dword(base, "SubscribedContent-338389Enabled", 0)
    if "success" in res.lower():
        return "Sugestiile și tips-urile Windows au fost dezactivate."
    return res


def disable_activity_history(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed", 0
    )
    _set_registry_dword(
        r"HKLM\SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities", 0
    )
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\ActivityFeed", "Enabled", 0
    )
    if "success" in res.lower():
        return "Istoricul de activitate a fost dezactivat."
    return res


def disable_fast_startup(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    res = _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power",
        "HiberbootEnabled",
        0,
    )
    if "success" in res.lower():
        return "Fast Startup dezactivat (boot curat)."
    return res


def disable_cortana(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SOFTWARE\Policies\Microsoft\Windows\Windows Search",
        "AllowCortana",
        0,
    )
    res = _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search",
        "BingSearchEnabled",
        0,
    )
    if "success" in res.lower():
        return "Cortana și căutarea Bing au fost dezactivate."
    return res


def get_disk_health() -> dict:
    """Return a detailed SMART/health snapshot for the physical disks."""
    if not _is_windows():
        return {"available": False, "message": "Disponibil doar pe Windows."}
    script = (
        "Get-PhysicalDisk | ForEach-Object { "
        "$r = $_ | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; "
        "[PSCustomObject]@{ "
        "Name=$_.FriendlyName; Health=$_.HealthStatus; DeviceId=$_.DeviceId; "
        "MediaType=('' + $_.MediaType); BusType=('' + $_.BusType); "
        "SizeGB=[math]::Round($_.Size/1GB,0); "
        "Temp=('' + $r.Temperature); TempMax=('' + $r.TemperatureMax); "
        "Wear=('' + $r.Wear); PowerOnHours=('' + $r.PowerOnHours); "
        "ReadErrors=('' + $r.ReadErrorsTotal); WriteErrors=('' + $r.WriteErrorsTotal) "
        "} } | ConvertTo-Json -Compress"
    )
    raw = _run_powershell(script)
    try:
        disk_data = json.loads(raw) if raw.strip() else []
    except (ValueError, TypeError):
        disk_data = []
    if isinstance(disk_data, dict):
        disk_data = [disk_data]
    if not isinstance(disk_data, list):
        disk_data = []

    disks = []
    for item in disk_data:
        if not isinstance(item, dict):
            continue
        wear = str(item.get("Wear") or "")
        device_id = str(item.get("DeviceId") or "")
        try:
            wear_valid = 0.0 < float(wear) < 100.0
        except (TypeError, ValueError):
            wear_valid = False
        if not wear_valid:
            wear = ""
            smart_wear = _smartctl_wear(device_id) if device_id else ""
            if smart_wear:
                wear = smart_wear
            else:
                ata_wear = _ata_smart_wear(str(item.get("Name") or ""))
                if ata_wear:
                    wear = ata_wear
        disks.append(
            {
                "name": str(item.get("Name") or "Disk"),
                "health": str(item.get("Health") or "Unknown"),
                "media": str(item.get("MediaType") or ""),
                "bus": str(item.get("BusType") or ""),
                "size": str(item.get("SizeGB") or ""),
                "temp": str(item.get("Temp") or ""),
                "temp_max": str(item.get("TempMax") or ""),
                "wear": wear,
                "hours": str(item.get("PowerOnHours") or ""),
                "read_errors": str(item.get("ReadErrors") or ""),
                "write_errors": str(item.get("WriteErrors") or ""),
            }
        )

    if not disks:
        # Older Windows systems may not expose physical disk details through Storage cmdlets.
        wmi = _run_windows_command(["wmic", "diskdrive", "get", "status"])
        for line in wmi.splitlines()[1:]:
            status = line.strip()
            if status:
                disks.append(
                    {
                        "name": "Disk",
                        "health": status,
                        "media": "",
                        "bus": "",
                        "size": "",
                        "temp": "",
                        "temp_max": "",
                        "wear": "",
                        "hours": "",
                        "read_errors": "",
                        "write_errors": "",
                    }
                )

    volumes = []
    vol_raw = _run_powershell(
        "Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | "
        "ForEach-Object { [PSCustomObject]@{ "
        "Letter=('' + $_.DeviceID); SizeGB=[math]::Round($_.Size/1GB,0); "
        "FreeGB=[math]::Round($_.FreeSpace/1GB,0) } } | ConvertTo-Json -Compress"
    )
    if vol_raw.strip():
        try:
            volume_data = json.loads(vol_raw)
        except (ValueError, TypeError):
            volume_data = []
        if isinstance(volume_data, dict):
            volume_data = [volume_data]
        if not isinstance(volume_data, list):
            volume_data = []
        for volume in volume_data:
            if not isinstance(volume, dict):
                continue
            size = volume.get("SizeGB") or 0
            free = volume.get("FreeGB") or 0
            used_pct = int(round((size - free) / size * 100)) if size else 0
            volumes.append(
                {
                    "letter": str(volume.get("Letter") or ""),
                    "size": str(size),
                    "free": str(free),
                    "used_pct": str(used_pct),
                }
            )

    result = {"available": bool(disks), "disks": disks, "volumes": volumes}
    if not disks:
        result["message"] = "Nu s-au putut citi datele SMART pentru discuri."
    return result


def _find_smartctl() -> str:
    bundled = Path(__file__).resolve().parent / "bin" / "smartctl.exe"
    if bundled.is_file():
        return str(bundled)
    found = shutil.which("smartctl")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\smartmontools\bin\smartctl.exe",
        r"C:\Program Files (x86)\smartmontools\bin\smartctl.exe",
    ):
        if os.path.isfile(candidate):
            return candidate
    return ""


def _smartctl_wear(device_id: str) -> str:
    """Best-effort wear (percentage used) via smartctl."""
    smartctl = _find_smartctl()
    if not smartctl or not device_id:
        return ""
    try:
        proc = subprocess.run(
            [smartctl, "-A", f"/dev/pd{device_id}"],
            capture_output=True,
            text=True,
            timeout=20,
            **_silent_process_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    for line in output.splitlines():
        low = line.lower()
        if "percentage used" in low:
            match = re.search(r"(\d+(?:\.\d+)?)\s*%", line)
            if match:
                value = float(match.group(1))
                if 0.0 <= value <= 100.0:
                    return str(int(round(value)))
        if "wear leveling count" in low:
            match = re.search(r"(\d+(?:\.\d+)?)\s*%", line)
            if match:
                value = float(match.group(1))
                if 0.0 <= value <= 100.0:
                    return str(int(round(100.0 - value)))
    return ""


def _ata_smart_wear(model_name: str) -> str:
    """Best-effort wear (percentage used) from ATA SMART attributes (SATA)."""
    if not _is_windows():
        return ""
    script = (
        "Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_ATAPISmartData "
        "-ErrorAction SilentlyContinue | ForEach-Object { "
        "$b = $_.VendorSpecific; "
        "$out = @(); "
        "for ($i=2; $i -lt 512; $i+=12) { "
        "$id = $b[$i]; "
        "$val = $b[$i+3]; "
        "$raw = $b[$i+7]; "
        "if ($id -eq 177 -or $id -eq 202 -or $id -eq 232) { "
        "$out += ('{0}:{1}:{2}' -f $id, $val, $raw) } }; "
        "($out -join ',') } | ConvertTo-Json -Compress"
    )
    raw = _run_powershell(script)
    if not raw.strip():
        return ""
    try:
        entries = json.loads(raw)
    except (ValueError, TypeError):
        return ""
    if isinstance(entries, str):
        entries = [entries]
    if not isinstance(entries, list):
        entries = [entries]
    for entry in entries:
        if not isinstance(entry, str):
            continue
        for chunk in entry.split(","):
            parts = chunk.split(":")
            if len(parts) != 3:
                continue
            attr_id, value, raw_low = parts
            try:
                value_i = int(value)
                raw_i = int(raw_low)
            except ValueError:
                continue
            if attr_id == "232" or attr_id == "202":
                used = raw_i & 0xFF
                if 0 <= used <= 100:
                    return str(int(round(used)))
            elif attr_id == "177":
                if 0 <= value_i <= 100:
                    return str(int(round(100 - value_i)))
    return ""


def deeper_cleanup(profile_name: str) -> str:
    """Best-effort removal of Windows.old, crash dumps and CBS logs."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    script = (
        "$targets = @('C:\\Windows.old', "
        "\"$env:LOCALAPPDATA\\CrashDumps\", 'C:\\Windows\\Logs\\CBS'); "
        "foreach ($t in $targets) { "
        "if (Test-Path $t) { Remove-Item -Path $t -Recurse -Force -ErrorAction SilentlyContinue } }; "
        "Write-Output 'Deep cleanup done.'"
    )
    res = _run_powershell(script)
    if "deep cleanup done" in res.lower() or not res.strip():
        return "Curățarea avansată a fost pornită (Windows.old, dump-uri, log-uri CBS)."
    return res


def _clear_cache_paths(paths: List[str], success_message: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    script = (
        "$targets = @(" + ", ".join(f"'{p}'" for p in paths) + "); "
        "foreach ($t in $targets) { "
        "if (Test-Path $t) { Remove-Item -Path $t -Recurse -Force -ErrorAction SilentlyContinue } }; "
        "Write-Output 'Cache cleared.'"
    )
    res = _run_powershell(script)
    if "cache cleared" in res.lower() or not res.strip():
        return success_message
    return res


def clear_d3dshader_cache(profile_name: str) -> str:
    return _clear_cache_paths(
        [r"$env:LOCALAPPDATA\D3DSCache"],
        "Cache-ul de shadere Direct3D a fost șters.",
    )


def disable_nvidia_telemetry(profile_name: str) -> str:
    set_windows_service_state("NvTelemetryContainer", False)
    return "Telemetria NVIDIA a fost dezactivată."


def disable_nvidia_ansel(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKLM\SOFTWARE\NVIDIA Corporation\Global\Ansel",
        "Enable",
        0,
    )
    return "Ansel (overlay NVIDIA) a fost dezactivat." if "success" in res.lower() else res


def disable_nvidia_shadowplay(profile_name: str) -> str:
    res = _set_registry_dword(
        r"HKCU\Software\NVIDIA Corporation\Global\ShadowPlay",
        "NVSPCAPS",
        0,
    )
    return "Înregistrarea instantanee NVIDIA (ShadowPlay) a fost dezactivată." if "success" in res.lower() else res


def disable_amd_relive(profile_name: str) -> str:
    res = _set_registry_dword(r"HKCU\Software\AMD\CN\Overlay", "Enable", 0)
    return "AMD ReLive / Radeon Overlay a fost dezactivat." if "success" in res.lower() else res


def disable_amd_telemetry(profile_name: str) -> str:
    set_windows_service_state("AMDRSSrc", False)
    return "Telemetria AMD a fost dezactivată."


def clear_amd_shader_cache(profile_name: str) -> str:
    return _clear_cache_paths(
        [r"$env:LOCALAPPDATA\AMD\D3DSCache", r"C:\ProgramData\AMD\GLCache"],
        "Cache-ul de shadere AMD a fost șters.",
    )


def disable_intel_telemetry(profile_name: str) -> str:
    set_windows_service_state("IntelTelemetryService", False)
    return "Telemetria Intel a fost dezactivată."


def clear_intel_shader_cache(profile_name: str) -> str:
    return _clear_cache_paths(
        [r"$env:LOCALAPPDATA\Intel\ShaderCache", r"C:\ProgramData\Intel\ShaderCache"],
        "Cache-ul de shadere Intel a fost șters.",
    )


def set_ultimate_performance(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(
        ["powercfg", "-duplicatescheme", "e9a42b02-d5df-448d-aa00-03f14749eb61"]
    )
    return "Planul Ultimate Performance a fost creat/activat."


def disable_power_throttling(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
        "DisablePowerThrottling",
        1,
    )
    return "Power Throttling a fost dezactivat."


def disable_fullscreen_optimizations(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(r"HKCU\System\GameConfigStore", "GameDVR_FSEBehaviorMode", 2)
    _set_registry_dword(r"HKCU\System\GameConfigStore", "GameDVR_HonorUserFSEBehaviorMode", 1)
    return "Fullscreen Optimizations a fost dezactivat."


def clear_gpu_shader_caches(profile_name: str) -> str:
    return _clear_cache_paths(
        [
            r"$env:LOCALAPPDATA\D3DSCache",
            r"$env:LOCALAPPDATA\NVIDIA\DXCache",
            r"$env:LOCALAPPDATA\AMD\DxCache",
            r"$env:LOCALAPPDATA\Intel\ShaderCache",
        ],
        "Cache-urile shadere GPU au fost șterse.",
    )


def enable_trim(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["fsutil", "behavior", "set", "DisableDeleteNotify", "0"])
    return "TRIM a fost activat pentru SSD."


def disable_lastaccess_timestamp(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["fsutil", "behavior", "set", "disablelastaccess", "1"])
    return "Timestamp-ul de acces la fișiere a fost dezactivat."


def disable_8dot3_names(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_windows_command(["fsutil", "behavior", "set", "disable8dot3", "1"])
    return "Numele de fișiere 8.3 au fost dezactivate."


def empty_recycle_bin(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_powershell("Clear-RecycleBin -Force -ErrorAction SilentlyContinue")
    return "Coșul de reciclare a fost golit."


def disable_windows_spotlight(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
    for value in (
        "SystemPaneSuggestionsEnabled",
        "SilentInstalledAppsEnabled",
        "PreInstalledAppsEnabled",
        "OemPreInstalledAppsEnabled",
    ):
        _set_registry_dword(key, value, 0)
    return "Windows Spotlight a fost dezactivat."


def disable_search_highlights(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKCU\Software\Microsoft\Windows\CurrentVersion\SearchSettings",
        "IsDynamicSearchAllowed",
        0,
    )
    return "Evidențierea căutării Windows a fost dezactivată."


def clear_clipboard_history(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_powershell(
        "Remove-Item -Path \"$env:LOCALAPPDATA\\Microsoft\\Windows\\Clipboard\\*\" "
        "-Force -ErrorAction SilentlyContinue"
    )
    return "Istoricul clipboard a fost șters."


def disable_remote_assistance(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _set_registry_dword(
        r"HKLM\SYSTEM\CurrentControlSet\Control\Remote Assistance",
        "fAllowToGetHelp",
        0,
    )
    return "Asistența la distanță a fost dezactivată."


def disable_smbv1(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_powershell(
        "Disable-WindowsOptionalFeature -Online -FeatureName smb1protocol -NoRestart "
        "-ErrorAction SilentlyContinue"
    )
    return "SMBv1 a fost dezactivat."


def set_dns_cloudflare(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_powershell(
        "Get-NetAdapter -Physical | Set-DnsClientServerAddress "
        "-ServerAddresses 1.1.1.1,1.0.0.1 -ErrorAction SilentlyContinue"
    )
    return "DNS-ul a fost setat la Cloudflare (1.1.1.1)."


def disable_ipv6(profile_name: str) -> str:
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    _run_powershell(
        "Get-NetAdapter -Physical | Disable-NetAdapterBinding -ComponentID ms_tcpip6 "
        "-ErrorAction SilentlyContinue"
    )
    return "IPv6 a fost dezactivat."


HANDLERS = {
    "set_power_plan": set_power_plan,
    "disable_hibernation": disable_hibernation,
    "disable_transparency": disable_transparency,
    "enable_transparency": enable_transparency,
    "clear_temp_files": clear_temp_files,
    "disable_gamebar": disable_gamebar,
    "disable_background_tasks": disable_background_tasks,
    "check_updates": check_updates,
    "disable_shadows": disable_shadows,
    "disable_animations": disable_animations,
    "disable_telemetry": disable_telemetry,
    "clean_prefetch": clean_prefetch,
    "disable_spectre_meltdown": disable_spectre_meltdown,
    "enable_msi_mode": enable_msi_mode,
    "disable_core_parking": disable_core_parking,
    "optimize_nagle": optimize_network_gaming_mode,
    "optimize_network_gaming_mode": optimize_network_gaming_mode,
    "disable_background_apps": disable_background_apps,
    "reduce_startup_delay": reduce_startup_delay,
    "reduce_menu_delay": reduce_menu_delay,
    "set_visual_effects_performance": set_visual_effects_performance,
    "disable_taskbar_animations": disable_taskbar_animations,
    "disable_window_animations": disable_window_animations,
    "disable_widgets": disable_widgets,
    "disable_notifications": disable_notifications,
    "disable_web_search": disable_web_search,
    "disable_copilot_widgets_bing": disable_copilot_widgets_bing,
    "enable_search_indexing": enable_search_indexing,
    "enable_hags": enable_hags,
    "remove_bloatware": remove_bloatware,
    "remove_edge": remove_edge,
    "enable_game_mode": enable_game_mode,
    "disable_search_indexing": disable_search_indexing,
    "disable_sysmain": disable_sysmain,
    "create_restore_point": create_restore_point,
    "disable_vbs": disable_vbs,
    "disable_dynamic_tick": disable_dynamic_tick,
    "set_win32_priority": set_win32_priority,
    "disable_gamedvr": disable_gamedvr,
    "disable_memory_compression": disable_memory_compression,
    "dism_component_cleanup": dism_component_cleanup,
    "clean_windows_update_cache": clean_windows_update_cache,
    "rebuild_icon_cache": rebuild_icon_cache,
    "flush_dns_reset_network": flush_dns_reset_network,
    "set_tcp_autotuning": set_tcp_autotuning,
    "disable_tips_suggestions": disable_tips_suggestions,
    "disable_activity_history": disable_activity_history,
    "disable_fast_startup": disable_fast_startup,
    "disable_cortana": disable_cortana,
    "deeper_cleanup": deeper_cleanup,
    "clear_d3dshader_cache": clear_d3dshader_cache,
    "disable_nvidia_telemetry": disable_nvidia_telemetry,
    "disable_nvidia_ansel": disable_nvidia_ansel,
    "disable_nvidia_shadowplay": disable_nvidia_shadowplay,
    "disable_amd_relive": disable_amd_relive,
    "disable_amd_telemetry": disable_amd_telemetry,
    "clear_amd_shader_cache": clear_amd_shader_cache,
    "disable_intel_telemetry": disable_intel_telemetry,
    "clear_intel_shader_cache": clear_intel_shader_cache,
    "set_ultimate_performance": set_ultimate_performance,
    "disable_power_throttling": disable_power_throttling,
    "disable_fullscreen_optimizations": disable_fullscreen_optimizations,
    "clear_gpu_shader_caches": clear_gpu_shader_caches,
    "enable_trim": enable_trim,
    "disable_lastaccess_timestamp": disable_lastaccess_timestamp,
    "disable_8dot3_names": disable_8dot3_names,
    "empty_recycle_bin": empty_recycle_bin,
    "disable_windows_spotlight": disable_windows_spotlight,
    "disable_search_highlights": disable_search_highlights,
    "show_file_extensions": show_file_extensions,
    "disable_recent_items_tracking": disable_recent_items_tracking,
    "clear_clipboard_history": clear_clipboard_history,
    "disable_remote_assistance": disable_remote_assistance,
    "disable_smbv1": disable_smbv1,
    "set_dns_cloudflare": set_dns_cloudflare,
    "disable_ipv6": disable_ipv6,
}


_BACKUP_DIR = Path(os.environ.get("PROGRAMDATA", Path.home())) / "VATRIXTweaker" / "backups"
_REVERSIBLE_REGISTRY_VALUES: dict[str, tuple[tuple[str, str, str], ...]] = {
    "telemetry": (
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry"),
        ("HKCU", r"Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod"),
    ),
    "transparency": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency"),
    ),
    "shadows": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "ListviewShadow"),
    ),
    "background_apps": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled"),
    ),
    "startup_delay": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", "StartupDelayInMSec"),
    ),
    "menu_delay": (
        ("HKCU", r"Control Panel\Desktop", "MenuShowDelay"),
    ),
    "visual_effects": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting"),
    ),
    "taskbar_animations": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAnimations"),
    ),
    "window_animations": (
        ("HKCU", r"Control Panel\Desktop\WindowMetrics", "MinAnimate"),
    ),
    "widgets": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa"),
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests"),
    ),
    "notifications": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\PushNotifications", "ToastEnabled"),
    ),
    "web_search": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled"),
        ("HKCU", r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions"),
    ),
    "copilot_widgets_bing": (
        ("HKCU", r"Software\Policies\Microsoft\Windows\WindowsCopilot", "TurnOffWindowsCopilot"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "ShowCopilotButton"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa"),
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled"),
        ("HKCU", r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions"),
    ),
    "hags": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode"),
    ),
    "game_mode": (
        ("HKCU", r"Software\Microsoft\GameBar", "AutoGameModeEnabled"),
        ("HKCU", r"Software\Microsoft\GameBar", "AllowAutoGameMode"),
    ),
    "gamebar": (
        ("HKCU", r"Software\Microsoft\GameConfigStore", "GameDVR_Enabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled"),
    ),
    "animations": (
        ("HKCU", r"Control Panel\Desktop\WindowMetrics", "MinAnimate"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAnimations"),
        ("HKCU", r"Control Panel\Desktop", "UserPreferencesMask"),
    ),
    "win32_priority": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation"),
    ),
    "disable_gamedvr": (
        ("HKCU", r"System\GameConfigStore", "GameDVR"),
        ("HKCU", r"System\GameConfigStore", "GameDVR_FSEBehaviorMode"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled"),
    ),
    "disable_vbs": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\DeviceGuard", "EnableVirtualizationBasedSecurity"),
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled"),
    ),
    "disable_power_throttling": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "DisablePowerThrottling"),
    ),
    "disable_fullscreen_optimizations": (
        ("HKCU", r"System\GameConfigStore", "GameDVR_FSEBehaviorMode"),
        ("HKCU", r"System\GameConfigStore", "GameDVR_HonorUserFSEBehaviorMode"),
    ),
    "disable_tips": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SilentInstalledAppsEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SystemPaneSuggestionsEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SoftLandingEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SubscribedContent-338389Enabled"),
    ),
    "disable_activity_history": (
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed"),
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ActivityFeed", "Enabled"),
    ),
    "disable_fast_startup": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled"),
    ),
    "disable_cortana": (
        ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\Windows Search", "AllowCortana"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled"),
    ),
    "disable_windows_spotlight": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SystemPaneSuggestionsEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SilentInstalledAppsEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "PreInstalledAppsEnabled"),
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "OemPreInstalledAppsEnabled"),
    ),
    "disable_search_highlights": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsDynamicSearchAllowed"),
    ),
    "show_file_extensions": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "HideFileExt"),
    ),
    "disable_recent_items_tracking": (
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_TrackDocs"),
    ),
    "disable_remote_assistance": (
        ("HKLM", r"SYSTEM\CurrentControlSet\Control\Remote Assistance", "fAllowToGetHelp"),
    ),
}
_BACKUP_KEYS = {
    "hkcu_desktop": r"HKCU\Control Panel\Desktop",
    "hkcu_explorer": r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
    "hkcu_gamebar": r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR",
    "hklm_telemetry": r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection",
    "hklm_network_profile": r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile",
    "hklm_tcp_interfaces": r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces",
    "hklm_cpu_mitigations": r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management",
    "hklm_power_schemes": r"HKLM\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes",
    "hklm_deviceguard": r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard",
    "hklm_prioritycontrol": r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl",
    "hkcu_gameconfigstore": r"HKCU\System\GameConfigStore",
    "hkcu_contentdelivery": r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager",
    "hklm_policies_system": r"HKLM\SOFTWARE\Policies\Microsoft\Windows\System",
    "hklm_sessionmanager_power": r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power",
    "hklm_windows_search": r"HKLM\SOFTWARE\Policies\Microsoft\Windows\Windows Search",
    "hkcu_search": r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search",
    "hkcu_activityfeed": r"HKCU\Software\Microsoft\Windows\CurrentVersion\ActivityFeed",
    "hklm_nvidia_ansel": r"HKLM\SOFTWARE\NVIDIA Corporation\Global\Ansel",
    "hkcu_nvidia_shadowplay": r"HKCU\Software\NVIDIA Corporation\Global\ShadowPlay",
    "hkcu_amd_overlay": r"HKCU\Software\AMD\CN\Overlay",
    "hklm_powerthrottling": r"HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
    "hklm_remoteassistance": r"HKLM\SYSTEM\CurrentControlSet\Control\Remote Assistance",
    "hkcu_searchsettings": r"HKCU\Software\Microsoft\Windows\CurrentVersion\SearchSettings",
    "hkcu_clipboard": r"HKCU\Software\Microsoft\Clipboard",
}


def _create_optimization_snapshot() -> None:
    if not _is_windows():
        return
    try:
        _BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        for name, key in _BACKUP_KEYS.items():
            destination = _BACKUP_DIR / f"{name}.reg"
            if not destination.exists():
                _run_silent(["reg", "export", key, str(destination), "/y"], text=False)
    except OSError:
        pass


def revert_optimizations() -> str:
    """Restore registry snapshots created before the first optimization run."""
    if not _is_windows():
        return "Funcție disponibilă doar pe Windows."
    if not _BACKUP_DIR.exists():
        return "Nu există un backup VATRIXTweaker pentru restaurare."
    restored = 0
    for backup in _BACKUP_DIR.glob("*.reg"):
        result = _run_silent(["reg", "import", str(backup)])
        if result.returncode == 0:
            restored += 1
    return f"Au fost restaurate {restored} backup-uri de registry. Unele modificări pot necesita restart."


def apply_profile(
    profile_name: str,
    selected_ids: Optional[Iterable[str]] = None,
    progress_callback: Optional[Callable[[int, int, str, str], None]] = None,
) -> List[str]:
    _create_optimization_snapshot()
    profile = PROFILES.get(profile_name)
    if profile is None:
        raise ValueError(f"Profile '{profile_name}' nu există.")

    wanted = set(selected_ids) if selected_ids is not None else {action["id"] for action in profile["actions"]}
    results: List[str] = []
    actions = [action for action in profile["actions"] if action["id"] in wanted]
    total = len(actions)

    for completed, action in enumerate(actions, start=1):

        handler = HANDLERS.get(action["handler"])
        if handler is None:
            results.append(f"{action['label']}: Handler lipsă.")
            continue

        try:
            outcome = handler(profile_name)
        except Exception as exc:  # pragma: no cover - defensive branch
            outcome = f"Eroare: {exc}"

        results.append(f"{action['label']}: {outcome}")
        if progress_callback:
            progress_callback(completed, total, action["label"], outcome)

    return results


@dataclass(frozen=True)
class OptimizationRun:
    profile: str
    action_ids: list[str]
    results: list[str]
    before: list[dict[str, Any]]
    after: list[dict[str, Any]]
    revertible_action_ids: list[str]
    non_revertible_action_ids: list[str]


@dataclass(frozen=True)
class OptimizationRestoreResult:
    restored_values: int
    unchanged_values: int
    conflict_values: int
    failed_values: int

    @property
    def complete(self) -> bool:
        return self.conflict_values == 0 and self.failed_values == 0


def _registry_spec_key(spec: tuple[str, str, str]) -> tuple[str, str, str]:
    return spec[0], spec[1].casefold(), spec[2].casefold()


def _encode_registry_data(value: Any) -> dict[str, Any]:
    if isinstance(value, bytes):
        return {"encoding": "base64", "value": base64.b64encode(value).decode("ascii")}
    if isinstance(value, (str, int)) or (
        isinstance(value, list) and all(isinstance(item, str) for item in value)
    ):
        return {"encoding": "json", "value": value}
    raise TypeError(f"Unsupported registry value type: {type(value).__name__}.")


def _decode_registry_data(payload: Any) -> Any:
    if not isinstance(payload, dict):
        raise ValueError("Registry value data is invalid.")
    encoding = payload.get("encoding")
    value = payload.get("value")
    if encoding == "base64" and isinstance(value, str):
        try:
            return base64.b64decode(value, validate=True)
        except ValueError as exc:
            raise ValueError("Registry binary data is invalid.") from exc
    if encoding == "json" and (
        isinstance(value, (str, int))
        or (isinstance(value, list) and all(isinstance(item, str) for item in value))
    ):
        return value
    raise ValueError("Registry value data is invalid.")


def _registry_root(hive: str) -> Any:
    if hive == "HKCU":
        return winreg.HKEY_CURRENT_USER
    if hive == "HKLM":
        return winreg.HKEY_LOCAL_MACHINE
    raise ValueError(f"Unsupported registry hive: {hive}.")


def _read_registry_snapshot(spec: tuple[str, str, str]) -> dict[str, Any]:
    hive, path, name = spec
    try:
        with winreg.OpenKey(
            _registry_root(hive), path, 0, winreg.KEY_QUERY_VALUE
        ) as key:
            value, value_type = winreg.QueryValueEx(key, name)
        return {
            "hive": hive,
            "path": path,
            "name": name,
            "captured": True,
            "present": True,
            "type": value_type,
            "data": _encode_registry_data(value),
        }
    except FileNotFoundError:
        return {
            "hive": hive,
            "path": path,
            "name": name,
            "captured": True,
            "present": False,
            "type": None,
            "data": None,
        }
    except (OSError, TypeError) as exc:
        return {
            "hive": hive,
            "path": path,
            "name": name,
            "captured": False,
            "error": str(exc),
        }


def _capture_registry_values(
    action_ids: Iterable[str],
) -> list[dict[str, Any]]:
    specs = {
        _registry_spec_key(spec): spec
        for action_id in action_ids
        for spec in _REVERSIBLE_REGISTRY_VALUES.get(action_id, ())
    }
    return [_read_registry_snapshot(spec) for spec in specs.values()]


def apply_profile_with_undo(
    profile_name: str,
    selected_ids: Iterable[str],
    progress_callback: Optional[Callable[[int, int, str, str], None]] = None,
) -> OptimizationRun:
    action_ids = list(dict.fromkeys(selected_ids))
    before = _capture_registry_values(action_ids)
    results = apply_profile(profile_name, action_ids, progress_callback)
    after = _capture_registry_values(action_ids)

    before_by_key = {
        _registry_spec_key((item["hive"], item["path"], item["name"])): item
        for item in before
    }
    after_by_key = {
        _registry_spec_key((item["hive"], item["path"], item["name"])): item
        for item in after
    }
    revertible_action_ids = [
        action_id
        for action_id in action_ids
        if action_id in _REVERSIBLE_REGISTRY_VALUES
        and all(
            before_by_key.get(_registry_spec_key(spec), {}).get("captured") is True
            and after_by_key.get(_registry_spec_key(spec), {}).get("captured") is True
            for spec in _REVERSIBLE_REGISTRY_VALUES[action_id]
        )
    ]
    non_revertible_action_ids = [
        action_id for action_id in action_ids
        if action_id not in revertible_action_ids
    ]
    return OptimizationRun(
        profile=profile_name,
        action_ids=action_ids,
        results=results,
        before=before,
        after=after,
        revertible_action_ids=revertible_action_ids,
        non_revertible_action_ids=non_revertible_action_ids,
    )


def restore_optimization_run(
    action_ids: Iterable[str],
    before: list[dict[str, Any]],
    after: list[dict[str, Any]],
) -> OptimizationRestoreResult:
    if not isinstance(before, list) or not isinstance(after, list):
        raise ValueError("Saved registry snapshots are invalid.")
    supported_ids = list(dict.fromkeys(action_ids))
    allowed_specs = {
        _registry_spec_key(spec): spec
        for action_id in supported_ids
        for spec in _REVERSIBLE_REGISTRY_VALUES.get(action_id, ())
    }
    if not allowed_specs:
        raise ValueError("This optimization run has no supported registry values to restore.")

    def index_snapshot(
        snapshot: list[dict[str, Any]],
    ) -> dict[tuple[str, str, str], dict[str, Any]]:
        indexed = {}
        for item in snapshot:
            if not isinstance(item, dict):
                raise ValueError("Saved registry snapshot is invalid.")
            identity = (item.get("hive"), item.get("path"), item.get("name"))
            if not all(isinstance(part, str) for part in identity):
                raise ValueError("Saved registry snapshot is invalid.")
            key = _registry_spec_key(identity)
            if key not in allowed_specs or key in indexed:
                raise ValueError("Saved registry snapshot contains an unsupported value.")
            if not isinstance(item.get("captured"), bool):
                raise ValueError("Saved registry snapshot is invalid.")
            if item["captured"]:
                if not isinstance(item.get("present"), bool):
                    raise ValueError("Saved registry snapshot is invalid.")
                if item["present"]:
                    if not isinstance(item.get("type"), int):
                        raise ValueError("Saved registry snapshot is invalid.")
                    _decode_registry_data(item.get("data"))
            indexed[key] = item
        return indexed

    before_by_key = index_snapshot(before)
    after_by_key = index_snapshot(after)
    restored = unchanged = conflicts = failures = 0

    for key, spec in allowed_specs.items():
        old = before_by_key.get(key)
        applied = after_by_key.get(key)
        if (
            old is None
            or applied is None
            or not old.get("captured")
            or not applied.get("captured")
        ):
            failures += 1
            continue
        try:
            current = _read_registry_snapshot(spec)
        except (OSError, TypeError):
            failures += 1
            continue
        if not current.get("captured"):
            failures += 1
            continue
        if current == old:
            unchanged += 1
            continue
        if current != applied:
            conflicts += 1
            continue

        hive, path, name = spec
        try:
            if old["present"]:
                value = _decode_registry_data(old["data"])
                with winreg.CreateKeyEx(
                    _registry_root(hive), path, 0, winreg.KEY_SET_VALUE
                ) as key_handle:
                    winreg.SetValueEx(key_handle, name, 0, old["type"], value)
            else:
                try:
                    with winreg.OpenKey(
                        _registry_root(hive), path, 0, winreg.KEY_SET_VALUE
                    ) as key_handle:
                        winreg.DeleteValue(key_handle, name)
                except FileNotFoundError:
                    pass
            restored += 1
        except (OSError, TypeError):
            failures += 1

    return OptimizationRestoreResult(
        restored_values=restored,
        unchanged_values=unchanged,
        conflict_values=conflicts,
        failed_values=failures,
    )
