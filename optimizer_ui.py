from __future__ import annotations

import math
import os
import platform
import sys
import time
import uuid
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from threading import Event
from typing import Any, Callable, Optional

from PySide6.QtCore import (
    QAbstractAnimation,
    QDateTime,
    QEasingCurve,
    QFileInfo,
    QObject,
    QPoint,
    QPointF,
    Property,
    QPropertyAnimation,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Slot,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QConicalGradient,
    QDesktopServices,
    QIcon,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QFileIconProvider,
    QLabel,
    QMainWindow,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QMenu,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QScrollBar,
    QSizePolicy,
    QStackedLayout,
    QStyle,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from optimizer import (
    apply_profile,
    apply_profile_with_undo,
    OptimizationRestoreResult,
    OptimizationRun,
    restore_optimization_run,
    get_system_specs,
    clean_browser_cache,
    cleanup_update_residue,
    detect_optimization_drift,
    flush_ram,
    get_battery_status,
    get_disk_health,
    get_available_profiles,
    get_memory_status,
    get_optimization_state,
    get_startup_entries,
    revert_optimizations,
    run_periodic_maintenance,
    set_autostart,
    set_startup_entry_enabled,
    set_windows_service_state,
    set_windows_update_paused,
    get_service_info,
    is_startup_app_running,
    launch_startup_app,
    close_startup_app,
    open_windows_uninstaller_panel,
    run_latency_benchmark,
    DEFAULT_GAME_PROCESSES,
    get_running_game_processes,
    get_active_power_scheme,
    activate_game_power_boost,
    restore_power_scheme,
)
from installed_apps import (
    InstalledApplication,
    get_installed_applications,
    launch_uninstaller,
)
from temp_cleanup import (
    TempCleanupResult,
    estimate_temp_cleanup,
    format_byte_size,
    purge_temp_files,
)
from system_scan import capture_system_snapshot
from hardware_monitor import (
    HardwareMonitorError,
    HardwareSensorProcess,
    HardwareSnapshot,
    SensorReading,
    TelemetryHistory,
    collect_basic_snapshot,
    find_sensor,
    resolve_sensor_helper,
)
from stutter_diagnostics import (
    StutterCapture,
    StutterDiagnostics,
    StutterSample,
    analyze_stutter_capture,
)
from optimization_history import (
    append_optimization_history,
    load_optimization_history,
    mark_optimization_history_reverted,
)
from dashboard_theme import (
    ACCENT_BLUE,
    ACCENT_BLUE_LIGHT,
    ACCENT_BLUE_HOVER,
    ACCENT_CYAN,
    ACCENT_GREEN,
    ACCENT_ORANGE,
    AnimatedToggleSwitch,
    BG_DARK,
    CARD_BG,
    DASHBOARD_QSS,
    GlassCard,
    GlowingPulseButton,
    LivePulseMonitor,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    create_nav_vector_pixmap,
    draw_nav_vector_icon,
    get_dashboard_qss,
)
from winget_catalog import (
    WINGET_CATALOG,
    WINGET_CATEGORIES,
    check_installed_packages,
    install_winget_package,
)


ROOT = Path(__file__).resolve().parent
BLUE = "#2864e8"
BLUE_HOVER = "#1e50c9"
BG = "#f4f7fb"
SURFACE = "#ffffff"
SURFACE_2 = "#f8fafc"
TEXT = "#182338"
MUTED = "#728199"
LINE = "#dbe4ee"

ACTION_LABELS_EN = {
    "power_plan": "Set power plan to Ultimate Performance",
    "hibernate": "Disable hibernation",
    "transparency": "Disable transparency",
    "shadows": "Disable shadows",
    "animations": "Disable animations and visual effects",
    "game_mode": "Enable Windows Game Mode",
    "gamebar": "Disable background video capture",
    "background": "Close unnecessary background processes",
    "background_apps": "Limit apps running in the background",
    "startup_delay": "Remove application startup delay",
    "temp_cleanup": "Clean temporary files",
    "restore_point": "Create a system restore point",
    "search_indexing": "Disable search indexing",
    "search_indexing_on": "Enable Windows Search indexing",
    "sysmain": "Disable SysMain for a faster boot",
    "menu_delay": "Remove menu display delay",
    "visual_effects": "Set Windows visual effects for performance",
    "taskbar_animations": "Disable taskbar animations",
    "window_animations": "Disable window animations",
    "updates": "Check updates and system tasks",
    "widgets": "Disable Windows Widgets",
    "notifications": "Disable notifications",
    "web_search": "Disable web results in Start search",
    "copilot_widgets_bing": "Remove Copilot, Widgets and Bing Search",
    "remove_bloatware": "Remove optional Windows apps (bloatware)",
    "remove_edge": "Uninstall Microsoft Edge",
    "hags": "Enable hardware-accelerated GPU scheduling",
    "msi_mode": "Enable MSI Mode for GPU interrupts",
    "telemetry": "Disable Windows telemetry",
    "prefetch": "Clean the Prefetch cache",
    "nagle": "Network Gaming Mode: disable Nagle and network throttling",
    "spectre_meltdown": "Spectre & Meltdown Mitigations: disable CPU protections",
    "core_parking": "Core Parking: keep all processor cores available",
    "deeper_cleanup": "Advanced cleanup (Windows.old, dumps, CBS logs)",
    "clear_d3dshader_cache": "Clear Direct3D shader cache",
    "disable_nvidia_telemetry": "Disable NVIDIA telemetry",
    "disable_nvidia_ansel": "Disable NVIDIA Ansel overlay",
    "disable_nvidia_shadowplay": "Disable NVIDIA ShadowPlay instant replay",
    "disable_amd_relive": "Disable AMD ReLive / Radeon Overlay",
    "disable_amd_telemetry": "Disable AMD telemetry",
    "clear_amd_shader_cache": "Clear AMD shader cache",
    "disable_intel_telemetry": "Disable Intel telemetry",
    "clear_intel_shader_cache": "Clear Intel shader cache",
    "enable_ultimate_performance": "Enable Ultimate Performance plan",
    "disable_power_throttling": "Disable Power Throttling",
    "disable_fullscreen_optimizations": "Disable Fullscreen Optimizations",
    "clear_gpu_shader_caches": "Clear GPU shader caches (D3D + vendor)",
    "enable_trim": "Enable TRIM for SSD",
    "disable_lastaccess_timestamp": "Disable last-access file timestamp",
    "disable_8dot3_names": "Disable 8.3 file names",
    "empty_recycle_bin": "Empty Recycle Bin",
    "disable_windows_spotlight": "Disable Windows Spotlight",
    "disable_search_highlights": "Disable Windows search highlights",
    "show_file_extensions": "Show file extensions in File Explorer",
    "disable_recent_items_tracking": "Stop tracking recent files in Start and Explorer",
    "clear_clipboard_history": "Clear clipboard history",
    "disable_remote_assistance": "Disable Remote Assistance",
    "disable_smbv1": "Disable SMBv1",
    "set_dns_cloudflare": "Set DNS to Cloudflare (1.1.1.1)",
    "disable_ipv6": "Disable IPv6",
}

ACTION_IMPACT = {
    "power_plan": "high",
    "hibernate": "minor",
    "transparency": "minor",
    "shadows": "minor",
    "animations": "medium",
    "background_apps": "medium",
    "startup_delay": "medium",
    "temp_cleanup": "minor",
    "search_indexing": "medium",
    "search_indexing_on": "minor",
    "sysmain": "medium",
    "menu_delay": "minor",
    "visual_effects": "medium",
    "taskbar_animations": "minor",
    "window_animations": "minor",
    "game_mode": "medium",
    "gamebar": "minor",
    "background": "medium",
    "updates": "minor",
    "copilot_widgets_bing": "minor",
    "msi_mode": "medium",
    "nagle": "medium",
    "spectre_meltdown": "high",
    "core_parking": "high",
    "widgets": "minor",
    "notifications": "minor",
    "web_search": "minor",
    "remove_bloatware": "medium",
    "remove_edge": "medium",
    "hags": "medium",
    "telemetry": "minor",
    "prefetch": "minor",
    "deeper_cleanup": "medium",
    "clear_d3dshader_cache": "minor",
    "disable_nvidia_telemetry": "minor",
    "disable_nvidia_ansel": "minor",
    "disable_nvidia_shadowplay": "minor",
    "disable_amd_relive": "minor",
    "disable_amd_telemetry": "minor",
    "clear_amd_shader_cache": "minor",
    "disable_intel_telemetry": "minor",
    "clear_intel_shader_cache": "minor",
    "disable_vbs": "high",
    "disable_dynamic_tick": "medium",
    "win32_priority": "medium",
    "disable_gamedvr": "minor",
    "disable_memory_compression": "medium",
    "dism_cleanup": "minor",
    "clean_update_cache": "minor",
    "rebuild_icon_cache": "minor",
    "flush_dns": "minor",
    "tcp_autotuning": "medium",
    "disable_tips": "minor",
    "disable_activity_history": "minor",
    "disable_fast_startup": "medium",
    "disable_cortana": "minor",
    "enable_ultimate_performance": "high",
    "disable_power_throttling": "medium",
    "disable_fullscreen_optimizations": "minor",
    "clear_gpu_shader_caches": "minor",
    "enable_trim": "minor",
    "disable_lastaccess_timestamp": "minor",
    "disable_8dot3_names": "minor",
    "empty_recycle_bin": "minor",
    "disable_windows_spotlight": "minor",
    "disable_search_highlights": "minor",
    "show_file_extensions": "minor",
    "disable_recent_items_tracking": "minor",
    "clear_clipboard_history": "minor",
    "disable_remote_assistance": "medium",
    "disable_smbv1": "medium",
    "set_dns_cloudflare": "medium",
    "disable_ipv6": "medium",
}

IMPACT_LABELS = {
    "minor": ("Impact minor", "Minor impact"),
    "medium": ("Impact mediu", "Medium impact"),
    "high": ("Impact ridicat", "High impact"),
}

IMPACT_SHORT = {
    "minor": ("Minor", "Minor"),
    "medium": ("Mediu", "Medium"),
    "high": ("Ridicat", "High"),
}

IMPACT_COLORS = {
    "minor": "#2fbf71",
    "medium": "#d99a00",
    "high": "#e5484d",
}

CATEGORY_LABELS = {
    "cpu": ("Procesor", "Processor"),
    "gpu": ("Placă video", "Graphics"),
    "memory": ("Memorie", "Memory"),
    "windows": ("Windows", "Windows"),
    "internet": ("Internet & Rețea", "Internet & Network"),
    "storage": ("Stocare & Curățare", "Storage & Cleanup"),
    "gaming": ("Gaming", "Gaming"),
    "security": ("Securitate", "Security"),
    "peripherals": ("Periferice", "Peripherals"),
    "general": ("General", "General"),
}

CATEGORY_ORDER = [
    "cpu",
    "gpu",
    "memory",
    "windows",
    "internet",
    "storage",
    "gaming",
    "security",
    "peripherals",
    "general",
]

ACTION_CATEGORIES = {
    "power_plan": "cpu",
    "hibernate": "cpu",
    "core_parking": "cpu",
    "win32_priority": "cpu",
    "disable_dynamic_tick": "cpu",
    "hags": "gpu",
    "clear_d3dshader_cache": "gpu",
    "disable_nvidia_telemetry": "gpu",
    "disable_nvidia_ansel": "gpu",
    "disable_nvidia_shadowplay": "gpu",
    "disable_amd_relive": "gpu",
    "disable_amd_telemetry": "gpu",
    "clear_amd_shader_cache": "gpu",
    "disable_intel_telemetry": "gpu",
    "clear_intel_shader_cache": "gpu",
    "sysmain": "memory",
    "background_apps": "memory",
    "disable_memory_compression": "memory",
    "transparency": "windows",
    "shadows": "windows",
    "animations": "windows",
    "startup_delay": "windows",
    "menu_delay": "windows",
    "visual_effects": "windows",
    "taskbar_animations": "windows",
    "window_animations": "windows",
    "copilot_widgets_bing": "windows",
    "widgets": "windows",
    "notifications": "windows",
    "remove_bloatware": "windows",
    "remove_edge": "windows",
    "disable_tips": "windows",
    "disable_activity_history": "windows",
    "disable_fast_startup": "windows",
    "disable_cortana": "windows",
    "search_indexing": "windows",
    "search_indexing_on": "windows",
    "updates": "windows",
    "nagle": "internet",
    "flush_dns": "internet",
    "tcp_autotuning": "internet",
    "web_search": "internet",
    "temp_cleanup": "storage",
    "prefetch": "storage",
    "dism_cleanup": "storage",
    "clean_update_cache": "storage",
    "rebuild_icon_cache": "storage",
    "deeper_cleanup": "storage",
    "game_mode": "gaming",
    "gamebar": "gaming",
    "background": "gaming",
    "disable_gamedvr": "gaming",
    "spectre_meltdown": "security",
    "disable_vbs": "security",
    "telemetry": "security",
    "msi_mode": "peripherals",
    "enable_ultimate_performance": "cpu",
    "disable_power_throttling": "cpu",
    "disable_fullscreen_optimizations": "gpu",
    "clear_gpu_shader_caches": "gpu",
    "enable_trim": "storage",
    "disable_lastaccess_timestamp": "storage",
    "disable_8dot3_names": "storage",
    "empty_recycle_bin": "storage",
    "disable_windows_spotlight": "windows",
    "disable_search_highlights": "windows",
    "show_file_extensions": "windows",
    "disable_recent_items_tracking": "windows",
    "clear_clipboard_history": "windows",
    "disable_remote_assistance": "security",
    "disable_smbv1": "security",
    "set_dns_cloudflare": "internet",
    "disable_ipv6": "internet",
}

SERVICES_CATALOG = [
    (
        "Telemetry & Diagnostic",
        "DiagTrack",
        "◈",
        "Colectează și transmite date de telemetrie și diagnostic către Microsoft.",
        "Collects and sends Windows telemetry and diagnostic data to Microsoft.",
    ),
    (
        "SysMain / Superfetch",
        "SysMain",
        "⚡",
        "Gestionează preîncărcarea aplicațiilor în RAM; dezactivarea eliberează disc și memorie.",
        "Preloads apps into RAM; disabling frees memory and disk usage.",
    ),
    (
        "Windows Search Indexer",
        "WSearch",
        "⌕",
        "Controlează indexarea de fișiere în fundal pentru căutări rapide.",
        "Controls background file indexing for instant search.",
    ),
    (
        "Print Spooler",
        "Spooler",
        "▣",
        "Necesar pentru imprimante fizice sau imprimare în fișiere PDF.",
        "Required for physical printers or PDF printing.",
    ),
    (
        "Delivery Optimization",
        "DoSvc",
        "▷",
        "Partajează descărcările de actualizări Windows P2P cu alte calculatoare.",
        "Shares P2P Windows update downloads with other computers.",
    ),
    (
        "Bluetooth Support",
        "bthserv",
        "✦",
        "Necesar pentru descoperirea și conectarea dispozitivelor Bluetooth.",
        "Required for Bluetooth devices discovery and connection.",
    ),
    (
        "Remote Registry",
        "RemoteRegistry",
        "⛊",
        "Permite modificarea regitrilor de la distanță (recomandat Oprit).",
        "Allows remote registry modification (recommended Disabled).",
    ),
    (
        "Windows Error Reporting",
        "WerSvc",
        "◉",
        "Colectează și trimite rapoarte de erori și blocări către Microsoft.",
        "Collects and sends crash and error reports to Microsoft.",
    ),
    (
        "Downloaded Maps Manager",
        "MapsBroker",
        "⎗",
        "Gestionează hărțile descărcate în fundal pentru utilizare offline.",
        "Manages downloaded offline maps in the background.",
    ),
]


class QSwitch(QWidget):
    toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._checked = False
        self._offset = 0.0
        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(46, 24)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        checked = bool(checked)
        if checked == self._checked:
            return
        self._checked = checked
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()
        self.update()
        self.toggled.emit(checked)

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float) -> None:
        self._offset = value
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        track_h = 20.0
        track = QRectF(0, (h - track_h) / 2, w, track_h)
        t = max(0.0, min(1.0, self._offset))
        off = QColor("#c7cfda")
        on = QColor("#2fbf71")
        blended = QColor(
            int(off.red() * (1 - t) + on.red() * t),
            int(off.green() * (1 - t) + on.green() * t),
            int(off.blue() * (1 - t) + on.blue() * t),
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(blended))
        p.drawRoundedRect(track, track_h / 2, track_h / 2)
        d = 16.0
        kx = track.left() + 2 + (track.width() - d - 4) * t
        ky = track.top() + (track.height() - d) / 2
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QRectF(kx, ky, d, d))
        p.end()


class OptimizerWorker(QObject):
    progress = Signal(int, int, str, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, profile: str, selected: list[str]) -> None:
        super().__init__()
        self.profile = profile
        self.selected = selected

    def run(self) -> None:
        try:
            run = apply_profile_with_undo(
                self.profile, self.selected, self.progress.emit
            )
            try:
                self.finished.emit(run)
            except RuntimeError:
                pass
        except Exception as exc:  # pragma: no cover - defensive UI boundary
            try:
                self.failed.emit(str(exc))
            except RuntimeError:
                pass


class MaintenanceWorker(QObject):
    finished = Signal(str)
    failed = Signal(str)

    def run(self) -> None:
        try:
            res = run_periodic_maintenance()
            try:
                self.finished.emit(res)
            except RuntimeError:
                pass
        except Exception as exc:  # pragma: no cover - defensive worker boundary
            try:
                self.failed.emit(str(exc))
            except RuntimeError:
                pass


class BackgroundTaskWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, task: Callable[[], object]) -> None:
        super().__init__()
        self.task = task

    def run(self) -> None:
        try:
            res = self.task()
            try:
                self.finished.emit(res)
            except RuntimeError:
                pass
        except Exception as exc:  # pragma: no cover - defensive worker boundary
            try:
                self.failed.emit(str(exc))
            except RuntimeError:
                pass


class HardwareMonitorWorker(QThread):
    sample_ready = Signal(object)
    status_changed = Signal(str)
    failed = Signal(str)

    def __init__(self, resource_root: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._resource_root = resource_root
        self._stop_event = Event()
        self._sensor_process: HardwareSensorProcess | None = None

    def stop_monitoring(self) -> None:
        self._stop_event.set()
        if self._sensor_process is not None:
            self._sensor_process.stop()

    def run(self) -> None:
        try:
            import psutil
        except ImportError as exc:
            self.failed.emit(f"psutil is unavailable: {exc}")
            return

        sensor_helper = resolve_sensor_helper(self._resource_root)
        if sensor_helper is None:
            self.status_changed.emit(
                "fallback: LibreHardwareMonitor helper is missing; using Windows metrics."
            )
        else:
            try:
                self._sensor_process = HardwareSensorProcess(sensor_helper)
                self._sensor_process.start()
                self.status_changed.emit("connected")
            except HardwareMonitorError as exc:
                self._sensor_process = None
                self.status_changed.emit(f"fallback: {exc}")

        previous_io = None
        previous_time = None
        try:
            while not self._stop_event.is_set():
                snapshot, previous_io, previous_time = collect_basic_snapshot(
                    previous_io=previous_io,
                    previous_time=previous_time,
                    psutil_module=psutil,
                )
                sensors: tuple[SensorReading, ...] = ()
                if self._sensor_process is not None:
                    try:
                        sensors = self._sensor_process.read_sample()
                    except HardwareMonitorError as exc:
                        self._sensor_process.stop()
                        self._sensor_process = None
                        self.status_changed.emit(f"fallback: {exc}")
                self.sample_ready.emit(replace(snapshot, sensors=sensors))
                if self._sensor_process is None:
                    self._stop_event.wait(2.0)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.failed.emit(f"Hardware telemetry failed: {exc}")
        finally:
            if self._sensor_process is not None:
                self._sensor_process.stop()
                self._sensor_process = None


class StutterDiagnosticsWorker(QThread):
    sample_ready = Signal(object)
    capture_ready = Signal(object)
    capture_progress = Signal(int, int)
    failed = Signal(str)

    def __init__(
        self, recorder: StutterDiagnostics, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._recorder = recorder
        self._stop_event = Event()

    def stop_monitoring(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            while not self._stop_event.is_set():
                started = time.monotonic()
                sample = self._recorder.sample()
                capture = self._recorder.record(sample)
                self.sample_ready.emit(sample)
                progress = self._recorder.capture_progress
                if progress is not None:
                    self.capture_progress.emit(*progress)
                if capture is not None:
                    self.capture_ready.emit(capture)
                self._stop_event.wait(max(0.0, 1.0 - (time.monotonic() - started)))
        except Exception as exc:
            if not self._stop_event.is_set():
                self.failed.emit(f"Stutter diagnostics failed: {exc}")


class TelemetryChart(QWidget):
    def __init__(
        self,
        line_color: str,
        maximum: float | None = 100.0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._line_color = QColor(line_color)
        self._maximum = maximum
        self._history = TelemetryHistory(90)
        self.setMinimumHeight(54)
        self.setMaximumHeight(72)

    def add_sample(self, value: float | None) -> None:
        self._history.append(value)
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        plot = QRectF(self.rect()).adjusted(2, 4, -2, -4)
        if plot.width() <= 0 or plot.height() <= 0:
            return

        grid_color = self.palette().color(self.foregroundRole())
        grid_color.setAlpha(36)
        painter.setPen(QPen(grid_color, 1))
        for row in (0.25, 0.5, 0.75):
            y = plot.top() + plot.height() * row
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        values = self._history.values()
        if not values:
            return
        maximum = self._maximum
        if maximum is None:
            valid = [value for value in values if value is not None]
            maximum = max(valid, default=1.0) * 1.15
        maximum = max(maximum, 1.0)

        pen = QPen(self._line_color, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        path = QPainterPath()
        has_point = False
        for index, value in enumerate(values):
            if value is None:
                has_point = False
                continue
            x = (
                plot.left()
                if len(values) == 1
                else plot.left() + plot.width() * index / (len(values) - 1)
            )
            fraction = max(0.0, min(1.0, value / maximum))
            y = plot.bottom() - plot.height() * fraction
            if has_point:
                path.lineTo(x, y)
            else:
                path.moveTo(x, y)
            has_point = True
        painter.drawPath(path)


class HardwareMetricCard(QFrame):
    def __init__(
        self,
        title: str,
        line_color: str,
        maximum: float | None = 100.0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent, objectName="glassCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumHeight(176)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        self.title_label = QLabel(title, objectName="cardTitle")
        self.value_label = QLabel("—", objectName="cardBigStat")
        self.detail_label = QLabel("Se așteaptă date...", objectName="muted")
        self.detail_label.setWordWrap(True)
        self.chart = TelemetryChart(line_color, maximum)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)
        layout.addWidget(self.chart, 1)

    def update_metric(
        self,
        value_text: str,
        detail_text: str,
        chart_value: float | None,
    ) -> None:
        self.value_label.setText(value_text)
        self.detail_label.setText(detail_text)
        self.chart.add_sample(chart_value)


class BackgroundTaskDispatcher(QObject):
    def __init__(
        self,
        on_finished: Callable[[object], None],
        on_failed: Callable[[str], None],
        parent: QObject,
    ) -> None:
        super().__init__(parent)
        self._on_finished = on_finished
        self._on_failed = on_failed

    @Slot(object)
    def deliver_finished(self, result: object) -> None:
        self._on_finished(result)

    @Slot(str)
    def deliver_failed(self, error: str) -> None:
        self._on_failed(error)


class WingetWorker(QObject):
    progress = Signal(str, str)
    finished = Signal(str, bool, str)
    batch_finished = Signal(int, int)

    def __init__(self, packages: list[dict]) -> None:
        super().__init__()
        self.packages = packages

    def run(self) -> None:
        installed = 0
        total = len(self.packages)
        for pkg in self.packages:
            pkg_id = pkg["id"]
            pkg_name = pkg["name"]
            pkg_source = pkg.get("source")
            try:
                self.progress.emit(pkg_id, f"Se pregătește {pkg_name}...")
                success, msg = install_winget_package(
                    pkg_id,
                    lambda line, p=pkg_id: self.progress.emit(p, line),
                    source=pkg_source,
                )
                if success:
                    installed += 1
                self.finished.emit(pkg_id, success, msg)
            except Exception as exc:
                self.finished.emit(pkg_id, False, str(exc))

        self.batch_finished.emit(installed, total)


class ThemeTransitionOverlay(QWidget):
    """Covers the window with a snapshot of the old theme and fades out quickly."""

    def __init__(self, parent: QWidget, old_pixmap: QPixmap, duration: int = 110) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.pixmap = old_pixmap
        self.setGeometry(parent.rect())
        self.show()
        self.raise_()

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)

        self._anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._anim.setDuration(duration)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(self.deleteLater)
        self._anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)


class SmoothScrollArea(QScrollArea):
    """Animate mouse-wheel and touchpad scrolling without losing wheel input."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_anim = QPropertyAnimation(self.verticalScrollBar(), b"value", self)
        self._scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def wheelEvent(self, event: Any) -> None:
        if _animate_wheel_scroll(self._scroll_anim, self.verticalScrollBar(), event):
            event.accept()
            return
        super().wheelEvent(event)


class SmoothListWidget(QListWidget):
    """QListWidget with the same animated wheel and touchpad scrolling."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scroll_anim = QPropertyAnimation(self.verticalScrollBar(), b"value", self)
        self._scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def wheelEvent(self, event: Any) -> None:
        if _animate_wheel_scroll(self._scroll_anim, self.verticalScrollBar(), event):
            event.accept()
            return
        super().wheelEvent(event)


def _animate_wheel_scroll(
    animation: QPropertyAnimation, scrollbar: QScrollBar, event: Any
) -> bool:
    pixel_delta = event.pixelDelta().y()
    if pixel_delta:
        delta = pixel_delta * 0.65
        duration = 140
    else:
        angle_delta = event.angleDelta().y()
        if not angle_delta:
            return False
        delta = angle_delta * 0.65
        duration = 260

    current_value = scrollbar.value()
    animation_running = animation.state() == QAbstractAnimation.State.Running
    pending_target = animation.endValue()
    base_value = (
        int(pending_target)
        if animation_running
        else current_value
    )
    target = max(
        scrollbar.minimum(),
        min(scrollbar.maximum(), round(base_value - delta)),
    )
    animation.stop()
    animation.setDuration(duration)
    animation.setStartValue(current_value)
    animation.setEndValue(target)
    animation.start()
    return True


class AnimatedPageHost(QFrame):
    """Hosts pages in a stack so exactly one page is visible at a time."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.stack = QStackedLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.stack.setStackingMode(QStackedLayout.StackingMode.StackOne)
        self.current: QWidget | None = None
        self._transition_animation = QPropertyAnimation(self, b"pos", self)
        self._transition_animation.setDuration(180)
        self._transition_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._transition_animation.finished.connect(self._finish_page_transition)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def show_page(
        self, page: QWidget, animate: bool = True, direction: int = 1
    ) -> None:
        previous = self.current
        self._transition_animation.stop()

        if self.stack.indexOf(page) == -1:
            self.stack.addWidget(page)

        for i in range(self.stack.count()):
            w = self.stack.widget(i)
            if w is not page:
                w.hide()

        self.stack.setCurrentWidget(page)
        self.current = page
        page.setGeometry(self.rect())
        page.show()
        page.raise_()

        if animate and previous is not None and previous is not page and self.width() > 0:
            offset = max(16, min(26, self.width() // 45))
            start = QPoint(offset if direction >= 0 else -offset, 0)
            page.move(start)
            self._transition_animation.setTargetObject(page)
            self._transition_animation.setStartValue(start)
            self._transition_animation.setEndValue(QPoint(0, 0))
            self._transition_animation.start()
        else:
            page.move(0, 0)

    def _finish_page_transition(self) -> None:
        if self.current is not None:
            self.current.move(0, 0)

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if self.current is not None:
            self._transition_animation.stop()
            self.current.setGeometry(self.rect())


def _animate_profile_cards(
    cards: list[QWidget],
) -> list[tuple[QPropertyAnimation, QWidget]]:
    animations: list[tuple[QPropertyAnimation, QWidget]] = []
    for card in cards:
        effect = QGraphicsOpacityEffect(card)
        effect.setOpacity(0.45)
        card.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", card)
        animation.setDuration(150)
        animation.setStartValue(0.45)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(
            lambda target=card, opacity_effect=effect: QTimer.singleShot(
                0,
                lambda: _clear_profile_card_effect(target, opacity_effect),
            )
        )
        animations.append((animation, card))
        animation.start()
    return animations


def _clear_profile_card_effect(card: QWidget, effect: QGraphicsOpacityEffect) -> None:
    try:
        if card.graphicsEffect() is effect:
            card.setGraphicsEffect(None)
    except RuntimeError:
        pass


def _stop_profile_card_animations(
    animations: list[tuple[QPropertyAnimation, QWidget]],
) -> None:
    for animation, card in animations:
        animation.stop()
        if card.graphicsEffect() is animation.targetObject():
            card.setGraphicsEffect(None)
    animations.clear()


class IntroLogoWidget(QWidget):
    """
    High-end animated cyber emblem for the startup intro screen:
    - Orbiting particle rings with glowing heads
    - Sweeping conical radar aura
    - Breathing core glow
    - Smooth 40 FPS antialiased vector rendering
    """
    def __init__(self, is_dark: bool = True, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.is_dark = is_dark
        self.setMinimumSize(360, 360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._angle1 = 0.0
        self._angle2 = 180.0
        self._pulse_phase = 0.0
        self._intro_scale = 0.55
        self._intro_rotation = 0.0

        self.update_pixmap()

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def get_intro_scale(self) -> float:
        return self._intro_scale

    def set_intro_scale(self, value: float) -> None:
        self._intro_scale = max(0.0, float(value))
        self.update()

    introScale = Property(float, get_intro_scale, set_intro_scale)

    def get_intro_rotation(self) -> float:
        return self._intro_rotation

    def set_intro_rotation(self, value: float) -> None:
        self._intro_rotation = float(value)
        self.update()

    introRotation = Property(float, get_intro_rotation, set_intro_rotation)

    def update_pixmap(self) -> None:
        name = "VT-logo.png"
        self.pixmap = QPixmap(str(ROOT / name))

    def set_dark_mode(self, is_dark: bool) -> None:
        self.is_dark = is_dark
        self.update_pixmap()
        self.update()

    def _on_tick(self) -> None:
        self._angle1 = (self._angle1 + 3.0) % 360.0
        self._angle2 = (self._angle2 - 2.0) % 360.0
        self._pulse_phase = (self._pulse_phase + 0.06) % (2 * math.pi)
        self.update()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pulse = (math.sin(self._pulse_phase) + 1.0) / 2.0  # 0.0 to 1.0
        painter.translate(cx, cy)
        painter.scale(self._intro_scale, self._intro_scale)
        painter.rotate(self._intro_rotation)
        painter.translate(-cx, -cy)

        if self.is_dark:
            # 1. Ambient breathing backdrop glow
            glow_r = 100.0 + 18.0 * pulse
            glow = QRadialGradient(QPointF(cx, cy), glow_r)
            glow_alpha = int(25 + 30 * pulse)
            glow.setColorAt(0.0, QColor(56, 189, 248, glow_alpha))
            glow.setColorAt(0.5, QColor(30, 41, 59, int(glow_alpha * 0.4)))
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(glow))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

            # 2. Sweeping radar beam / conical sweep
            radar = QConicalGradient(QPointF(cx, cy), -self._angle1)
            radar.setColorAt(0.0, QColor(56, 189, 248, int(45 + 35 * pulse)))
            radar.setColorAt(0.25, QColor(56, 189, 248, 0))
            radar.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setBrush(QBrush(radar))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), 95, 95)

            # 3. Outer orbiting cyber ring 1 (clockwise)
            r1 = 105.0
            arc_pen = QPen(QColor(56, 189, 248, 140), 1.8)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(cx - r1, cy - r1, r1 * 2, r1 * 2), int(self._angle1 * 16), int(130 * 16))

            # Orbiting bright particle dot on Ring 1
            rad1 = math.radians(self._angle1 + 130)
            px1 = cx + r1 * math.cos(rad1)
            py1 = cy - r1 * math.sin(rad1)
            dot1_grad = QRadialGradient(QPointF(px1, py1), 7)
            dot1_grad.setColorAt(0.0, QColor(255, 255, 255, 255))
            dot1_grad.setColorAt(0.5, QColor(56, 189, 248, 180))
            dot1_grad.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setBrush(QBrush(dot1_grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(px1, py1), 6, 6)

            # 4. Inner counter-rotating cyber ring 2 (counter-clockwise)
            r2 = 88.0
            r2_pen = QPen(QColor(148, 163, 184, 110), 1.4)
            r2_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(r2_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(cx - r2, cy - r2, r2 * 2, r2 * 2), int(self._angle2 * 16), int(90 * 16))

            # Orbiting dot on Ring 2
            rad2 = math.radians(self._angle2 + 90)
            px2 = cx + r2 * math.cos(rad2)
            py2 = cy - r2 * math.sin(rad2)
            painter.setBrush(QBrush(QColor(255, 255, 255, 220)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(px2, py2), 2.5, 2.5)

        else:
            # LIGHT MODE: Clean modern pure black cyber orbit rings
            glow_r = 100.0 + 15.0 * pulse
            glow = QRadialGradient(QPointF(cx, cy), glow_r)
            glow.setColorAt(0.0, QColor(0, 0, 0, 20))
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(glow))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

            r1 = 105.0
            arc_pen = QPen(QColor(0, 0, 0, 220), 2.0)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(cx - r1, cy - r1, r1 * 2, r1 * 2), int(self._angle1 * 16), int(130 * 16))

            rad1 = math.radians(self._angle1 + 130)
            px1 = cx + r1 * math.cos(rad1)
            py1 = cy - r1 * math.sin(rad1)
            painter.setBrush(QBrush(QColor(0, 0, 0, 255)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(px1, py1), 4, 4)

            r2 = 88.0
            r2_pen = QPen(QColor(0, 0, 0, 160), 1.5)
            r2_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(r2_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(cx - r2, cy - r2, r2 * 2, r2 * 2), int(self._angle2 * 16), int(90 * 16))

            rad2 = math.radians(self._angle2 + 90)
            px2 = cx + r2 * math.cos(rad2)
            py2 = cy - r2 * math.sin(rad2)
            painter.setBrush(QBrush(QColor(0, 0, 0, 220)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(px2, py2), 2.5, 2.5)

        # Draw center Logo
        logo_size = 130.0
        target = QRectF(cx - logo_size / 2.0, cy - logo_size / 2.0, logo_size, logo_size)
        if not self.pixmap.isNull():
            painter.drawPixmap(target.toRect(), self.pixmap)


class TitleBarButton(QPushButton):
    """
    Modern glassmorphic capsule title bar button (Minimize, Maximize/Restore, Close).
    Renders an elegant rounded capsule container with precision vector icons.
    """
    def __init__(self, btn_type: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.btn_type = btn_type  # "min", "max", "close"
        self.setFixedSize(32, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._hovered = False
        self._pressed = False
        self._is_maximized = False

    def set_maximized(self, state: bool) -> None:
        if self._is_maximized != state:
            self._is_maximized = state
            self.update()

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        win = self.window()
        is_dark = getattr(win, "dark_mode", True) if win else True

        w = float(self.width())
        h = float(self.height())
        cx = w / 2.0
        cy = h / 2.0
        rect = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        radius = 6.5

        # 1. Capsule container background & border
        if self.btn_type == "close":
            if self._pressed:
                painter.setBrush(QBrush(QColor("#be123c")))
                painter.setPen(QPen(QColor(255, 255, 255, 80), 1.0))
                icon_col = QColor("#ffffff")
            elif self._hovered:
                painter.setBrush(QBrush(QColor("#e11d48")))
                painter.setPen(QPen(QColor(255, 255, 255, 90), 1.0))
                icon_col = QColor("#ffffff")
            else:
                bg = QColor(255, 255, 255, 14) if is_dark else QColor(0, 0, 0, 16)
                border = QColor(255, 255, 255, 26) if is_dark else QColor(0, 0, 0, 28)
                painter.setBrush(QBrush(bg))
                painter.setPen(QPen(border, 1.0))
                icon_col = QColor("#cbd5e1") if is_dark else QColor("#334155")
        else:
            if self._pressed:
                bg = QColor(255, 255, 255, 30) if is_dark else QColor(0, 0, 0, 32)
                border = QColor(255, 255, 255, 60) if is_dark else QColor(0, 0, 0, 50)
                painter.setBrush(QBrush(bg))
                painter.setPen(QPen(border, 1.0))
                icon_col = QColor("#ffffff") if is_dark else QColor("#0f172a")
            elif self._hovered:
                bg = QColor(255, 255, 255, 22) if is_dark else QColor(0, 0, 0, 24)
                border = QColor(255, 255, 255, 50) if is_dark else QColor(0, 0, 0, 40)
                painter.setBrush(QBrush(bg))
                painter.setPen(QPen(border, 1.0))
                icon_col = QColor("#ffffff") if is_dark else QColor("#0f172a")
            else:
                bg = QColor(255, 255, 255, 14) if is_dark else QColor(0, 0, 0, 16)
                border = QColor(255, 255, 255, 26) if is_dark else QColor(0, 0, 0, 28)
                painter.setBrush(QBrush(bg))
                painter.setPen(QPen(border, 1.0))
                icon_col = QColor("#cbd5e1") if is_dark else QColor("#334155")

        painter.drawRoundedRect(rect, radius, radius)

        # 2. Precision vector glyphs inside the capsule
        if self.btn_type == "min":
            # Solid rounded pill bar (10px wide, 2.0px stroke)
            pen = QPen(icon_col, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(QPointF(cx - 5.0, cy), QPointF(cx + 5.0, cy))

        elif self.btn_type == "max":
            pen = QPen(icon_col, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            if self._is_maximized:
                # Restore: two overlapping window frames
                painter.drawRoundedRect(QRectF(cx - 2.5, cy - 5.2, 7.5, 7.5), 1.5, 1.5)
                # Front frame with fill mask
                mask_bg = (
                    QColor("#e11d48") if (self._hovered and self.btn_type == "close")
                    else (QColor(255, 255, 255, 22) if self._hovered and is_dark
                          else (QColor(0, 0, 0, 24) if self._hovered and not is_dark
                                else (QColor(255, 255, 255, 14) if is_dark else QColor(0, 0, 0, 16))))
                )
                painter.fillRect(QRectF(cx - 5.0, cy - 2.5, 7.5, 7.5), mask_bg)
                painter.drawRoundedRect(QRectF(cx - 5.0, cy - 2.5, 7.5, 7.5), 1.5, 1.5)
            else:
                # Maximize: single rounded window frame (10x10)
                painter.drawRoundedRect(QRectF(cx - 5.0, cy - 5.0, 10.0, 10.0), 2.0, 2.0)

        elif self.btn_type == "close":
            # Bold rounded cross (8.4 x 8.4 px, stroke 1.9px)
            pen = QPen(icon_col, 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            d = 4.2
            painter.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
            painter.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))


class CustomTitleBar(QWidget):
    """Integrated frameless title bar matching the VATRIXTweaker dark theme."""

    def __init__(self, parent: QMainWindow) -> None:
        super().__init__(parent)
        self.win = parent
        self.setFixedHeight(36)
        self.setObjectName("customTitleBar")
        self.update_theme(getattr(self.win, "dark_mode", True))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 0, 0)
        layout.setSpacing(8)

        # Brand icon
        self.logo_lbl = QLabel()
        self.logo_lbl.setFixedSize(18, 18)
        logo_name = "VT-logo.png"
        pix = QPixmap(str(ROOT / logo_name))
        if not pix.isNull():
            self.logo_lbl.setPixmap(pix.scaled(18, 18, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(self.logo_lbl, alignment=Qt.AlignmentFlag.AlignVCenter)

        # Brand title
        self.title_lbl = QLabel("VATRIXTweaker", objectName="customTitleText")
        layout.addWidget(self.title_lbl, alignment=Qt.AlignmentFlag.AlignVCenter)

        layout.addStretch()

        # Window control buttons group (modern floating glass capsules)
        ctrl_box = QHBoxLayout()
        ctrl_box.setContentsMargins(0, 0, 12, 0)
        ctrl_box.setSpacing(6)

        self.btn_min = TitleBarButton("min", self)
        self.btn_min.setToolTip(self.win.tr("Minimizare", "Minimize"))
        self.btn_min.clicked.connect(self.win.minimize_animated)
        ctrl_box.addWidget(self.btn_min, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.btn_max = TitleBarButton("max", self)
        self.btn_max.setToolTip(self.win.tr("Maximizare / Restaurare", "Maximize / Restore"))
        self.btn_max.clicked.connect(self.toggle_max)
        ctrl_box.addWidget(self.btn_max, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.btn_close = TitleBarButton("close", self)
        self.btn_close.setToolTip(self.win.tr("Închide", "Close"))
        self.btn_close.clicked.connect(self.win.close_animated)
        ctrl_box.addWidget(self.btn_close, alignment=Qt.AlignmentFlag.AlignVCenter)

        layout.addLayout(ctrl_box)

    def update_theme(self, is_dark: bool) -> None:
        bg = "#0d0f12" if is_dark else "#cbcfd6"
        border_col = "rgba(255, 255, 255, 0.05)" if is_dark else "rgba(0, 0, 0, 0.10)"
        text_col = "#e2e8f0" if is_dark else "#0f172a"
        self.setStyleSheet(f"""
            QWidget#customTitleBar {{
                background: {bg};
                border-bottom: 1px solid {border_col};
            }}
            QLabel#customTitleText {{
                color: {text_col};
                font-size: 9.5pt;
                font-weight: 600;
                letter-spacing: 0.5px;
                background: transparent;
                border: none;
            }}
        """)
        if hasattr(self, "logo_lbl"):
            logo_name = "VT-logo.png"
            pix = QPixmap(str(ROOT / logo_name))
            if not pix.isNull():
                self.logo_lbl.setPixmap(pix.scaled(18, 18, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if hasattr(self, "btn_min"):
            self.btn_min.update()
        if hasattr(self, "btn_max"):
            self.btn_max.update()
        if hasattr(self, "btn_close"):
            self.btn_close.update()

    def toggle_max(self) -> None:
        self.win.toggle_window_maximized()

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: Any) -> None:
        if event.buttons() == Qt.MouseButton.LeftButton and hasattr(self, "_drag_pos"):
            if self.win.isMaximized():
                self.win.showNormal()
                self.btn_max.set_maximized(False)
            self.win.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.win._snap_to_top_if_needed(event.globalPosition().toPoint())
            if hasattr(self, "_drag_pos"):
                del self._drag_pos
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_max()
            event.accept()


class SidebarNavButton(QPushButton):
    """
    Sleek modern sidebar button that paints sharp antialiased vector icons
    for Home, Optimization, Apps, and Services, dynamically adapting to
    idle, hover, and active states in both Dark and Light themes.
    """
    def __init__(self, page_id: str, tooltip: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebarNavBtn")
        self.page_id = page_id
        self.setFixedSize(60, 52)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover_progress = 0.0
        self._selection_progress = 0.0
        self._hover_animation = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_animation.setDuration(160)
        self._hover_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._selection_animation = QPropertyAnimation(self, b"selectionProgress", self)
        self._selection_animation.setDuration(210)
        self._selection_animation.setEasingCurve(QEasingCurve.Type.OutBack)

    def get_hover_progress(self) -> float:
        return self._hover_progress

    def set_hover_progress(self, value: float) -> None:
        self._hover_progress = max(0.0, min(1.0, float(value)))
        self.update()

    hoverProgress = Property(float, get_hover_progress, set_hover_progress)

    def get_selection_progress(self) -> float:
        return self._selection_progress

    def set_selection_progress(self, value: float) -> None:
        self._selection_progress = max(0.0, min(1.0, float(value)))
        self.update()

    selectionProgress = Property(float, get_selection_progress, set_selection_progress)

    def set_selected_state(self, selected: bool, animate: bool = True) -> None:
        self.setProperty("selected", selected)
        self.setProperty("active", selected)
        self._selection_animation.stop()
        if not animate:
            self.set_selection_progress(float(selected))
            return
        self._selection_animation.setStartValue(self._selection_progress)
        self._selection_animation.setEndValue(float(selected))
        self._selection_animation.start()

    def enterEvent(self, event: Any) -> None:
        self._hover_animation.stop()
        self._hover_animation.setStartValue(self._hover_progress)
        self._hover_animation.setEndValue(1.0)
        self._hover_animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hover_animation.stop()
        self._hover_animation.setStartValue(self._hover_progress)
        self._hover_animation.setEndValue(0.0)
        self._hover_animation.start()
        super().leaveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        active_progress = self._selection_progress
        hover_progress = self._hover_progress
        win = self.window()
        is_dark = getattr(win, "dark_mode", True) if win else True

        rect = QRectF(self.rect()).adjusted(3, 3, -3, -3)

        if active_progress > 0.001:
            grad = QLinearGradient(0, 0, self.width(), self.height())
            if is_dark:
                start_color = QColor("#1d5e91")
                end_color = QColor("#123657")
                pen_color = QColor(88, 190, 255, int(110 * active_progress))
            else:
                start_color = QColor("#cbd2dc")
                end_color = QColor("#e2e8f0")
                pen_color = QColor(100, 116, 139, int(100 * active_progress))
            start_color.setAlpha(int(255 * active_progress))
            end_color.setAlpha(int(255 * active_progress))
            grad.setColorAt(0, start_color)
            grad.setColorAt(1, end_color)
            painter.setPen(QPen(pen_color, 1))
            painter.setBrush(QBrush(grad))
            painter.drawRoundedRect(rect, 13, 13)
        elif hover_progress > 0.001:
            border_alpha = int((100 if is_dark else 120) * hover_progress)
            hover_alpha = int((18 if is_dark else 15) * hover_progress)
            border_color = QColor(83, 177, 255, border_alpha) if is_dark else QColor(37, 99, 235, border_alpha)
            painter.setPen(QPen(border_color, 1))
            hover_bg = QColor(55, 145, 220, hover_alpha) if is_dark else QColor(37, 99, 235, int(24 * hover_progress))
            painter.setBrush(QBrush(hover_bg))
            painter.drawRoundedRect(rect, 13, 13)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(Qt.BrushStyle.NoBrush)

        icon_size = 28.0 * (1.0 + 0.12 * active_progress + 0.035 * hover_progress)
        ix = (self.width() - icon_size) / 2.0
        iy = (self.height() - icon_size) / 2.0
        idle_color = QColor("#94a3b8" if is_dark else "#475569")
        selected_color = QColor("#ffffff" if is_dark else "#0f172a")
        color = QColor(
            round(idle_color.red() + (selected_color.red() - idle_color.red()) * max(active_progress, hover_progress)),
            round(idle_color.green() + (selected_color.green() - idle_color.green()) * max(active_progress, hover_progress)),
            round(idle_color.blue() + (selected_color.blue() - idle_color.blue()) * max(active_progress, hover_progress)),
        )
        draw_nav_vector_icon(painter, self.page_id, ix, iy, icon_size, color.name())


class StartupDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.main_window = parent
        self.setWindowTitle("Startup Programs — VATRIXTweaker")
        self.setWindowIcon(QIcon(str(ROOT / "VATRIXTweaker.ico")))
        self.resize(760, 540)
        self.setMinimumSize(640, 420)
        self.setStyleSheet(parent.styleSheet())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(14)

        # Header bar
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        header_text = QVBoxLayout()
        header_text.setSpacing(2)
        title = QLabel(self._t("Programe Startup", "Startup Programs"), objectName="pageHeaderTitle")
        subtitle = QLabel(
            self._t("Aplicațiile și serviciile care pornesc automat odată cu Windows.", "Applications and services that launch automatically with Windows."),
            objectName="pageHeaderSubtitle"
        )
        subtitle.setWordWrap(True)
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        header_row.addLayout(header_text, 1)

        self.count_badge = QLabel(objectName="actionPillBtn")
        header_row.addWidget(self.count_badge, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header_row)

        # Scroll Area for entries
        self.scroll = SmoothScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.content_widget = QWidget()
        self.listing = QVBoxLayout(self.content_widget)
        self.listing.setContentsMargins(2, 2, 8, 2)
        self.listing.setSpacing(8)

        self.scroll.setWidget(self.content_widget)
        layout.addWidget(self.scroll, 1)

        # Bottom Bar: Status Label on left, Close button on right
        bottom_bar = QHBoxLayout()
        bottom_bar.setContentsMargins(2, 4, 2, 0)
        bottom_bar.setSpacing(10)

        self.status_label = QLabel(objectName="cardStatusTag")
        bottom_bar.addWidget(self.status_label, 1)

        refresh_btn = QPushButton("⟲ " + self._t("Reîmprospătează", "Refresh"), objectName="softCardBtn")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.populate_entries)
        bottom_bar.addWidget(refresh_btn)

        close_btn = QPushButton(self._t("Închide", "Close"), objectName="actionPillBtn")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        bottom_bar.addWidget(close_btn)

        layout.addLayout(bottom_bar)

        self.populate_entries()

    def _t(self, ro: str, en: str) -> str:
        lang = getattr(self.main_window, "lang", "RO")
        return en if lang == "EN" else ro

    def populate_entries(self) -> None:
        # Clear existing
        while self.listing.count():
            item = self.listing.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        entries = get_startup_entries()
        total = len(entries)
        enabled_count = sum(1 for e in entries if e.get("enabled"))
        self.count_badge.setText(
            self._t(f"{enabled_count} active / {total} total", f"{enabled_count} active / {total} total")
        )

        is_dark = getattr(self.main_window, "dark_mode", True)
        badge_bg = "rgba(59, 130, 246, 0.12)" if is_dark else "rgba(37, 99, 235, 0.08)"
        badge_color = "#00d2ff" if is_dark else "#1685e8"
        badge_border = "rgba(59, 130, 246, 0.25)" if is_dark else "rgba(37, 99, 235, 0.20)"

        if not entries:
            empty_frame = QFrame(objectName="taskItemRow")
            empty_layout = QVBoxLayout(empty_frame)
            empty_layout.setContentsMargins(24, 28, 24, 28)
            empty_layout.setSpacing(8)
            empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            e_icon = QLabel("✓")
            e_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            e_icon.setStyleSheet(f"font-size: 26pt; color: #10b981; font-weight: bold;")
            empty_layout.addWidget(e_icon)

            e_title = QLabel(self._t("Nicio aplicație la pornire", "No startup programs"), objectName="taskTitle")
            e_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(e_title)

            e_desc = QLabel(
                self._t("Sistemul tău este complet curat! Nicio aplicație nu încetinește secvența de pornire Windows.", "Your system is clean! No applications slow down Windows startup."),
                objectName="taskDesc"
            )
            e_desc.setWordWrap(True)
            e_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(e_desc)

            self.listing.addWidget(empty_frame)
            self.listing.addStretch()
            return

        for entry in entries:
            row = QFrame(objectName="taskItemRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(14, 10, 14, 10)
            row_layout.setSpacing(12)

            # Left app badge icon
            badge = QLabel("▷")
            badge.setStyleSheet(f"font-size: 11pt; color: {badge_color}; background: {badge_bg}; border-radius: 8px; padding: 4px 8px; border: 1px solid {badge_border}; font-weight: bold;")
            row_layout.addWidget(badge)

            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            name_lbl = QLabel(entry["name"], objectName="taskTitle")
            desc_lbl = QLabel(f"{entry['location']} • {entry['command']}", objectName="taskDesc")
            desc_lbl.setWordWrap(True)
            text_col.addWidget(name_lbl)
            text_col.addWidget(desc_lbl)
            row_layout.addLayout(text_col, 1)

            # Animated toggle switch
            switch = AnimatedToggleSwitch(row, checked=bool(entry["enabled"]))
            switch.toggled.connect(lambda checked, item=entry, control=switch: self.on_startup_toggled(checked, item, control))
            row_layout.addWidget(switch, alignment=Qt.AlignmentFlag.AlignVCenter)

            self.listing.addWidget(row)

        self.listing.addStretch()

    def on_startup_toggled(self, checked: bool, entry: dict, control: AnimatedToggleSwitch) -> None:
        previous = bool(entry.get("enabled"))
        result = set_startup_entry_enabled(entry, checked)
        failed = "eroare" in result.lower() or "failed" in result.lower() or "eșuat" in result.lower()
        if failed:
            control.blockSignals(True)
            control.setChecked(previous)
            control.blockSignals(False)
            self.status_label.setStyleSheet("color: #ef4444; font-weight: 600;")
        else:
            entry["enabled"] = checked
            self.status_label.setStyleSheet("color: #10b981; font-weight: 600;")
            # Live update badge counter
            entries = get_startup_entries()
            total = len(entries)
            en = sum(1 for e in entries if e.get("enabled"))
            self.count_badge.setText(self._t(f"{en} active / {total} total", f"{en} active / {total} total"))
            # Update main window Home card if available
            if hasattr(self.main_window, "startup_card") and self.main_window.startup_card:
                self.main_window.startup_card.update_data(
                    big_stat=f"{en} / {total}",
                    stat_sub=self._t("Aplicații active la pornire", "Active autorun apps"),
                )

        self.status_label.setText(result)


class SearchDialog(QDialog):
    """Global Ctrl+K search across every tweak in every profile."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.win = parent
        self.setWindowTitle("Căutare")
        self.setModal(True)
        self.resize(560, 420)
        self.setStyleSheet(parent.styleSheet())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText(
            self.win.tr("Caută un tweak... (Ctrl+K)", "Search a tweak... (Ctrl+K)")
        )
        self.edit.setStyleSheet("font-size: 12pt; padding: 8px 10px;")
        layout.addWidget(self.edit)

        self.results = QListWidget(self)
        self.results.setStyleSheet("font-size: 10pt;")
        layout.addWidget(self.results, 1)

        self._index = self._build_index()
        self.edit.textChanged.connect(self._filter)
        self.results.itemActivated.connect(self._activate)
        self.results.itemClicked.connect(self._activate)
        self.edit.returnPressed.connect(self._activate_current)
        self._populate(self._index)

    def _build_index(self) -> list[tuple[str, str, str, str]]:
        index = []
        for profile_name, data in self.win.profile_data.items():
            seen = set()
            for action in data.get("actions", []):
                aid = action.get("id")
                if not aid or aid in seen:
                    continue
                seen.add(aid)
                label = action.get("label", aid)
                if self.win.lang == "EN":
                    label = ACTION_LABELS_EN.get(aid, label)
                index.append((profile_name, data.get("title", profile_name), aid, label))
        return index

    def _populate(self, items: list[tuple[str, str, str, str]]) -> None:
        self.results.clear()
        for _profile_name, profile_title, _aid, label in items:
            self.results.addItem(QListWidgetItem(f"{label}  —  {profile_title}"))

    def _filtered(self) -> list[tuple[str, str, str, str]]:
        q = self.edit.text().strip().lower()
        if not q:
            return self._index
        return [
            it for it in self._index if q in it[3].lower() or q in it[1].lower()
        ]

    def _filter(self, _text: str) -> None:
        self._populate(self._filtered())

    def _activate_current(self) -> None:
        if self.results.count() > 0:
            self._activate(self.results.item(0))

    def _activate(self, item: QListWidgetItem) -> None:
        row = self.results.row(item)
        filtered = self._filtered()
        if 0 <= row < len(filtered):
            profile_name, _title, aid, _label = filtered[row]
            self.accept()
            self.win.navigate_to_tweak(profile_name, aid)


class VATRIXTweaker(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("VATRIXTweaker")
        self.setWindowIcon(QIcon(str(ROOT / "VATRIXTweaker.ico")))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Window
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self.settings = QSettings("VATRIXTweaker", "VATRIXTweaker")
        self.profile_data = get_available_profiles()
        saved_profile = str(self.settings.value("profile", "custom"))
        self.profile = saved_profile if saved_profile in self.profile_data else "custom"
        self.lang = str(self.settings.value("language", "RO"))
        if self.lang not in {"RO", "EN"}:
            self.lang = "RO"
        self.dark_mode = bool(self.settings.value("dark_mode", True, type=bool))
        self.current_page = "Home"
        self._search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self._search_shortcut.activated.connect(self.open_global_search)
        self.running = False
        self._maintenance_running = False
        self._background_task_running = False
        self._window_opacity_animation: QPropertyAnimation | None = None
        self._window_state_transition = False
        self._window_was_minimized = False
        self._native_titlebar_drag = False
        self._closing_after_animation = False
        self._profile_transition_animations: list[
            tuple[QPropertyAnimation, QWidget]
        ] = []
        self._drift_flash_card: QFrame | None = None
        self._drift_flash_timer = QTimer(self)
        self._drift_flash_timer.setSingleShot(True)
        self._drift_flash_timer.setInterval(12000)
        self._drift_flash_timer.timeout.connect(self._hide_drift_flash_card)
        self._latency_before = None
        self._latency_after = None
        self._booster_enabled = False
        self._booster_active_games = set()
        self._booster_original_power_scheme = None
        self._booster_last_processes = set()
        self._pending_update_state: bool | None = None
        self._pending_service: tuple[QCheckBox, bool] | None = None
        self._home_specs_cache: tuple[dict, dict] | None = None
        self._home_detailed_cache: tuple[dict, dict] | None = None
        self._home_page_generation = 0
        self._home_specs_pending = False
        self._home_battery_pending = False
        self._home_battery_refresh_timer = QTimer(self)
        self._home_battery_refresh_timer.setInterval(10_000)
        self._home_battery_refresh_timer.timeout.connect(self._refresh_home_battery_status)
        self._stylesheet_cache: str | None = None
        self._apps_refresh_running = False
        self.background_mode = bool(self.settings.value("background_mode", False, type=bool))
        self.tray_available = False
        self._loading_settings = True
        self.worker_thread: QThread | None = None
        self.worker: OptimizerWorker | None = None
        self.action_checks: dict[str, QCheckBox] = {}
        self.action_handlers: dict[str, str] = {}
        self.validation_states: dict[str, str] = {}
        self._optimization_validation_generation = 0
        self._optimization_validation_running = False
        self._optimization_validation_timer = QTimer(self)
        self._optimization_validation_timer.setSingleShot(True)
        self._optimization_validation_timer.setInterval(140)
        self._optimization_validation_timer.timeout.connect(
            self._run_scheduled_optimization_validation
        )
        self.optimization_notification: QFrame | None = None
        self.optimization_notification_title: QLabel | None = None
        self.optimization_notification_detail: QLabel | None = None
        self.optimization_notification_progress: QProgressBar | None = None
        self.optimization_notification_button: QPushButton | None = None
        self.nav_buttons: dict[str, QPushButton] = {}
        self.nav_data = {
            "Home": ("Home", "Acasă", "Home"),
            "Hardware": ("Hardware", "Monitor hardware", "Hardware monitor"),
            "Diagnostics": ("Diagnostics", "Diagnosticare", "Diagnostics"),
            "Optimization": ("Optimization", "Optimizare", "Optimization"),
            "Winget": ("Winget", "WinGet", "WinGet"),
            "Startup": ("Startup", "Startup", "Startup"),
            "Apps": ("Apps", "Utilitare", "Tools"),
            "Services": ("Services", "Servicii", "Services"),
        }
        self._hardware_monitor_worker: HardwareMonitorWorker | None = None
        self._hardware_metric_cards: dict[str, HardwareMetricCard] = {}
        self._hardware_sensor_items: dict[str, QListWidgetItem] = {}
        self.hardware_monitor_status: QLabel | None = None
        self.hardware_sensor_list: QListWidget | None = None
        self._stutter_recorder: StutterDiagnostics | None = None
        self._stutter_worker: StutterDiagnosticsWorker | None = None
        self._diagnostic_charts: dict[str, TelemetryChart] = {}
        self._diagnostic_values: dict[str, QLabel] = {}
        self._diagnostic_details: dict[str, QLabel] = {}
        self.diagnostic_monitor_status: QLabel | None = None
        self.diagnostic_buffer_status: QLabel | None = None
        self.diagnostic_buffer_progress: QProgressBar | None = None
        self.diagnostic_capture_button: QPushButton | None = None
        self.diagnostic_capture_progress: QProgressBar | None = None
        self.diagnostic_analysis_badge: QLabel | None = None
        self.diagnostic_analysis: QLabel | None = None
        self.diagnostic_empty_state: QWidget | None = None
        self.diagnostic_timeline: QListWidget | None = None
        self.winget_installing_ids: set[str] = set()
        self.winget_installed_ids: set[str] = set()
        self.winget_selected_ids: set[str] = set()
        self.winget_active_filter: str = "all"
        self.winget_search_query: str = ""
        self._winget_worker_thread: Optional[QThread] = None
        self._winget_worker: Optional[WingetWorker] = None
        self._active_winget_workers: list[tuple[QThread, WingetWorker]] = []
        self._winget_installed_checked: bool = False
        self._page_cache: dict[str, QWidget] = {}
        self.service_status_labels: dict[str, QLabel] = {}
        self.service_switches: dict[str, AnimatedToggleSwitch] = {}
        self.services_summary_badge: Optional[QLabel] = None
        self.wu_status_lbl: Optional[QLabel] = None
        self.wu_switch: Optional[AnimatedToggleSwitch] = None
        self.installed_programs_list: list[dict] = []
        self.installed_apps_widget: Optional[QListWidget] = None
        self.installed_apps_search: Optional[QLineEdit] = None
        self.installed_apps_count_lbl: Optional[QLabel] = None
        self._installed_app_icon_provider = QFileIconProvider()
        self._installed_app_icon_cache: dict[str, QIcon] = {}
        self._installed_app_icon_queue: list[tuple[QListWidgetItem, str]] = []
        self._installed_app_icon_generation = 0
        self.uninstall_btn: Optional[QPushButton] = None
        self.scan_running = False
        self._junk_size_bytes = 0
        self._junk_file_count = 0
        self._junk_estimate_running = False
        self._junk_estimate_generation = 0
        self._junk_cleanup_running = False
        self.setStyleSheet(self.stylesheet())
        self.show_welcome()
        self._allow_close = False
        self.setup_tray()
        self.setup_maintenance()
        self.setup_auto_game_booster()
        self.setup_monitoring()
        self.setup_live_updates()
        # Permanently eliminate running on Windows startup
        try:
            set_autostart(False)
            self.settings.setValue("autostart", False)
        except Exception:
            pass
        # Load battery health independently so slow hardware queries cannot delay it.
        self._home_detailed_cache = (
            {},
            {
                "available": False,
                "message": self.tr("Se colectează informațiile despre baterie...", "Collecting battery information..."),
            },
        )
        self._home_specs_pending = True
        self._home_battery_pending = True
        self.run_background_task(
            get_system_specs,
            self._home_specs_loaded,
            silent=True,
        )
        self.run_background_task(
            get_battery_status,
            self._home_battery_loaded,
            silent=True,
        )
        # Preload installed winget packages in background via dedicated thread
        self.start_winget_installed_check()

    def _preload_pages(self) -> None:
        """Prebuild pages in background after startup so every section switch is 0ms instant."""
        for p in ("Optimization", "Winget", "Startup", "Apps", "Services"):
            if p not in self._page_cache:
                try:
                    builders = {
                        "Optimization": self.page_optimization,
                        "Winget": self.page_winget,
                        "Startup": self.page_startup,
                        "Apps": self.page_apps,
                        "Services": self.page_services,
                    }
                    self._building_page = True
                    target = builders[p]()
                    self._building_page = False
                    self._page_cache[p] = target
                    target.hide()
                except Exception:
                    pass

    def stylesheet(self) -> str:
        return get_dashboard_qss(self.dark_mode)

    def build_ui(self) -> None:
        central = QWidget(objectName="centralRoot")
        central_vbox = QVBoxLayout(central)
        central_vbox.setContentsMargins(0, 0, 0, 0)
        central_vbox.setSpacing(0)

        # Integrated custom title bar at the very top
        self.custom_title_bar = CustomTitleBar(self)
        central_vbox.addWidget(self.custom_title_bar)

        dashboard_body = QWidget()
        root = QHBoxLayout(dashboard_body)
        root.setContentsMargins(14, 10, 14, 14)
        root.setSpacing(14)

        # Narrow CleanMyMac-style sidebar (icon-driven, rounded glass frame)
        self.sidebar = QFrame(objectName="cleanSidebar")
        self.sidebar.setFixedWidth(86)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(8, 16, 8, 16)
        sidebar_layout.setSpacing(12)

        # App Logo Icon in sidebar - larger and crisp (VATRIXTweaker VT monogram)
        logo = QLabel()
        logo.setFixedSize(56, 56)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sidebar_logo = logo
        self.update_sidebar_logo()
        sidebar_layout.addWidget(logo, alignment=Qt.AlignmentFlag.AlignCenter)

        sidebar_layout.addSpacing(18)

        # Sidebar navigation buttons (large, clear, precision vector icons with rich tooltips)
        for page, (_icon, ro, en) in self.nav_data.items():
            button = SidebarNavButton(page, f"{self.tr(ro, en)} ({page})", self)
            button.setProperty("page", page)
            button.clicked.connect(lambda _checked=False, name=page: self.show_page(name))
            self.nav_buttons[page] = button
            sidebar_layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)

        sidebar_layout.addStretch()

        # Bottom sidebar controls: Language button
        sidebar_ctrl_layout = QVBoxLayout()
        sidebar_ctrl_layout.setSpacing(6)
        sidebar_ctrl_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lang_btn = QPushButton(self.lang, objectName="headerBtn")
        lang_btn.setFixedSize(50, 32)
        lang_btn.setToolTip(self.tr("Comută limba (RO / EN)", "Toggle language (RO / EN)"))
        lang_btn.clicked.connect(self.toggle_language)
        self.lang_sidebar_btn = lang_btn
        sidebar_ctrl_layout.addWidget(lang_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        sidebar_layout.addLayout(sidebar_ctrl_layout)

        root.addWidget(self.sidebar)

        # Main content area
        content = QVBoxLayout()
        content.setSpacing(10)
        content.setContentsMargins(6, 4, 6, 4)

        # Top header bar
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(6, 2, 6, 2)
        top_layout.setSpacing(10)

        self.breadcrumb = QLabel("Acasă", objectName="pageHeaderTitle")
        self.breadcrumb.setMinimumWidth(220)
        self._breadcrumb_opacity = QGraphicsOpacityEffect(self.breadcrumb)
        self.breadcrumb.setGraphicsEffect(self._breadcrumb_opacity)
        self._breadcrumb_animation = QPropertyAnimation(
            self._breadcrumb_opacity, b"opacity", self
        )
        self._breadcrumb_animation.setDuration(140)
        self._breadcrumb_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        top_layout.addWidget(self.breadcrumb)

        top_layout.addStretch()

        self.optimization_notification_button = QPushButton(
            "🔔 " + self.tr("Notificări", "Notifications"),
            objectName="headerBtn",
        )
        self.optimization_notification_button.setCheckable(True)
        self.optimization_notification_button.setToolTip(
            self.tr(
                "Apasă pentru a vedea progresul și rezultatul aplicării tweak-urilor.",
                "Click to view tweak application progress and results.",
            )
        )
        self.optimization_notification_button.toggled.connect(
            self._set_optimization_notification_visible
        )
        top_layout.addWidget(self.optimization_notification_button)

        notification_divider = QFrame(objectName="headerDivider")
        notification_divider.setFixedSize(1, 24)
        top_layout.addWidget(notification_divider)

        quick_actions_layout = QHBoxLayout()
        quick_actions_layout.setContentsMargins(0, 0, 0, 0)
        quick_actions_layout.setSpacing(6)

        # Quick action: Flush RAM button in header
        quick_ram_btn = QPushButton("⚡ " + self.tr("Curăță RAM", "Flush RAM"), objectName="headerBtn")
        quick_ram_btn.clicked.connect(self.clean_ram)
        quick_actions_layout.addWidget(quick_ram_btn)

        # Quick action: System Restore button
        restore_btn = QPushButton("◈ " + self.tr("Restore Point", "Restore Point"), objectName="headerBtn")
        restore_btn.clicked.connect(self.create_quick_restore_point)
        quick_actions_layout.addWidget(restore_btn)
        top_layout.addLayout(quick_actions_layout)

        tools_divider = QFrame(objectName="headerDivider")
        tools_divider.setFixedSize(1, 24)
        top_layout.addWidget(tools_divider)

        self.theme_header_btn = QPushButton(self._theme_button_text(), objectName="headerBtn")
        self.theme_header_btn.setToolTip(
            self.tr("Comută între tema luminoasă și cea întunecată.", "Toggle between light and dark themes.")
        )
        self.theme_header_btn.clicked.connect(self.toggle_theme)
        top_layout.addWidget(self.theme_header_btn)

        self.apply_button = QPushButton(self.tr("Aplică optimizările", "Apply optimizations"), objectName="actionPillBtn")
        self.apply_button.clicked.connect(self.run_selected)
        self.apply_button.setVisible(False)
        top_layout.addWidget(self.apply_button)

        self.drift_label = QPushButton(objectName="cardStatusTagWarning")
        self.drift_label.setToolTip(
            self.tr(
                "Apasă pentru a vedea din nou setările modificate și opțiunea de restaurare.",
                "Click to review changed settings and restore them.",
            )
        )
        self.drift_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.drift_label.clicked.connect(self._reopen_drift_flash_card)
        self.drift_label.setVisible(False)
        top_layout.addWidget(self.drift_label)

        content.addLayout(top_layout)

        # Page host with lightweight directional slide transitions
        self.page_host = AnimatedPageHost()
        content.addWidget(self.page_host, 1)
        root.addLayout(content, 1)

        central_vbox.addWidget(dashboard_body, 1)
        self.setCentralWidget(central)
        self._build_optimization_notification(self)

    def _build_optimization_notification(self, parent: QWidget) -> None:
        notification = QFrame(parent, objectName="operationToast")
        notification.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        notification.setFixedWidth(380)
        notification_layout = QVBoxLayout(notification)
        notification_layout.setContentsMargins(16, 14, 16, 14)
        notification_layout.setSpacing(9)

        self.optimization_notification_title = QLabel(
            objectName="notificationTitle"
        )
        notification_layout.addWidget(self.optimization_notification_title)
        self.optimization_notification_detail = QLabel(
            objectName="notificationDetail"
        )
        self.optimization_notification_title.setText(
            self.tr("Nicio notificare", "No notifications")
        )
        self.optimization_notification_detail.setText(
            self.tr(
                "Progresul și rezultatele aplicărilor vor apărea aici.",
                "Application progress and results will appear here.",
            )
        )
        self.optimization_notification_detail.setWordWrap(True)
        notification_layout.addWidget(self.optimization_notification_detail)
        self.optimization_notification_progress = QProgressBar(
            objectName="modernProgressBar"
        )
        self.optimization_notification_progress.setRange(0, 100)
        self.optimization_notification_progress.setTextVisible(False)
        self.optimization_notification_progress.setFixedHeight(8)
        self.optimization_notification_progress.hide()
        notification_layout.addWidget(self.optimization_notification_progress)

        self.optimization_notification = notification
        notification.hide()

    def _position_optimization_notification(self) -> None:
        notification = self.optimization_notification
        if notification is None:
            return
        notification.adjustSize()
        notification.move(
            max(12, self.width() - notification.width() - 18),
            88,
        )

    def _set_optimization_notification_visible(self, visible: bool) -> None:
        notification = self.optimization_notification
        if notification is None:
            return
        if visible:
            self._position_optimization_notification()
            notification.show()
            notification.raise_()
        else:
            notification.hide()

    def _update_optimization_notification(
        self,
        title: str,
        detail: str,
        progress: int | None = None,
        total: int | None = None,
        *,
        state: str = "progress",
    ) -> None:
        notification = self.optimization_notification
        if (
            notification is None
            or self.optimization_notification_title is None
            or self.optimization_notification_detail is None
            or self.optimization_notification_progress is None
        ):
            return

        self.optimization_notification_title.setText(title)
        self.optimization_notification_detail.setText(detail)
        notification.setProperty("state", state)
        notification.style().unpolish(notification)
        notification.style().polish(notification)
        if progress is None or total is None or total <= 0:
            self.optimization_notification_progress.hide()
        else:
            self.optimization_notification_progress.setValue(
                max(0, min(100, round(progress * 100 / total)))
            )
            self.optimization_notification_progress.show()

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if (
            self.optimization_notification is not None
            and not self.optimization_notification.isHidden()
        ):
            self._position_optimization_notification()

    def show_welcome(self) -> None:
        """Show only the animated logo before the dashboard appears."""
        self._stop_intro_timers()
        self._stop_intro_animations()
        bg_css = (
            "background-color: #0a0a0a;"
            if self.dark_mode
            else "background-color: #eef2f8;"
        )

        central = QWidget()
        central.setStyleSheet(bg_css)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.intro_logo = IntroLogoWidget(is_dark=self.dark_mode, parent=central)
        outer.addWidget(self.intro_logo)

        self.setCentralWidget(central)

        self._intro_animations = []
        self._intro_logo_opacity = QGraphicsOpacityEffect(self.intro_logo)
        self._intro_logo_opacity.setOpacity(1.0)
        self.intro_logo.setGraphicsEffect(self._intro_logo_opacity)

        self._intro_start_timer = QTimer(self)
        self._intro_start_timer.setSingleShot(True)
        self._intro_start_timer.timeout.connect(self._start_intro_sequence)
        self._intro_start_timer.start(0)

    def _start_intro_sequence(self) -> None:
        if not self.isVisible():
            self._intro_start_timer.start(50)
            return

        self._intro_start_timer.stop()
        self._intro_start_timer.deleteLater()
        self._intro_start_timer = None

        self.intro_logo.set_intro_rotation(-300.0)
        spin = QPropertyAnimation(self.intro_logo, b"introRotation", self)
        spin.setDuration(600)
        spin.setStartValue(-300.0)
        spin.setEndValue(0.0)
        spin.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._intro_animations.append(spin)
        spin.start()

        logo_animation = QPropertyAnimation(self.intro_logo, b"introScale", self)
        logo_animation.setDuration(600)
        logo_animation.setStartValue(0.75)
        logo_animation.setEndValue(1.15)
        logo_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._intro_animations.append(logo_animation)
        logo_animation.start()

        logo_fade = QPropertyAnimation(self._intro_logo_opacity, b"opacity", self)
        logo_fade.setDuration(600)
        logo_fade.setStartValue(1.0)
        logo_fade.setEndValue(0.0)
        logo_fade.setEasingCurve(QEasingCurve.Type.InCubic)
        self._intro_animations.append(logo_fade)
        logo_fade.start()

        self._intro_advance_timer = QTimer(self)
        self._intro_advance_timer.setSingleShot(True)
        self._intro_advance_timer.timeout.connect(self._finish_intro)
        self._intro_advance_timer.start(630)

    def _finish_intro(self) -> None:
        self._stop_intro_timers()
        self._stop_intro_animations()
        self.show_app()

    def _stop_intro_timers(self) -> None:
        for timer_name in ("_intro_start_timer", "_intro_advance_timer"):
            timer = getattr(self, timer_name, None)
            if timer is not None:
                timer.stop()
                timer.deleteLater()
                setattr(self, timer_name, None)

    def _stop_intro_animations(self) -> None:
        for animation in getattr(self, "_intro_animations", []):
            animation.stop()
            animation.deleteLater()
        self._intro_animations = []

    def show_app(self) -> None:
        self._stop_intro_timers()
        self._stop_intro_animations()
        self._stylesheet_cache = self.stylesheet()
        self.setStyleSheet(self._stylesheet_cache)
        QApplication.instance().setStyleSheet(self._stylesheet_cache + self._polish_qss())
        old_central = self.centralWidget()
        if old_central is not None:
            old_central.hide()
            try:
                from shiboken6 import delete as shiboken_delete
                shiboken_delete(old_central)
            except Exception:
                old_central.deleteLater()
        self.build_ui()
        self.show_page("Home", animate=False)
        self._animate_window_opacity(0.0, 1.0, 210)

    def tr(self, ro: str, en: str) -> str:
        return en if self.lang == "EN" else ro

    def style_primary(self, button: QPushButton, radius: int = 10, font_size: str = "9.5pt") -> None:
        if self.dark_mode:
            background = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #15324e, stop:1 #0d2137)"
            hover_background = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1d4f78, stop:1 #15385b)"
            pressed_background = "#0b1b2c"
            foreground = "#ffffff"
            border = "rgba(76,168,255,0.24)"
            hover_border = "rgba(125,211,252,0.48)"
        else:
            background = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #cbd2dc, stop:1 #e2e8f0)"
            hover_background = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #b8c2d0, stop:1 #d1d5db)"
            pressed_background = "#aeb8c5"
            foreground = "#1e293b"
            border = "#94a3b8"
            hover_border = "#64748b"
        button.setStyleSheet(
            f"QPushButton {{ background: {background}; "
            f"color: {foreground}; border: 1px solid {border}; border-radius: {radius}px; "
            f"font-size: {font_size}; font-weight: 700; padding: 8px 14px; text-align: center; }} "
            f"QPushButton:hover {{ background: {hover_background}; border-color: {hover_border}; }} "
            f"QPushButton:pressed {{ background: {pressed_background}; }}"
        )

    def set_language(self, language: str) -> None:
        self.lang = language
        self.settings.setValue("language", self.lang)
        self.show_welcome()

    def choose_welcome_profile(self, profile: str) -> None:
        self.profile = profile
        self.settings.setValue("profile", self.profile)
        if hasattr(self, "welcome_profile_buttons"):
            for key, btn in self.welcome_profile_buttons.items():
                self.style_welcome_profile(btn, active=(key == profile))

    def save_preferences(self) -> None:
        """Persist the current profile and selected optimization actions."""
        self.settings.setValue("profile", self.profile)
        selected = [name for name, check in self.action_checks.items() if check.isChecked()]
        self.settings.setValue(f"selected/{self.profile}", ",".join(selected))

    def nav_icon(self, page: str) -> QIcon:
        if page == "Settings":
            settings_icon = QIcon.fromTheme("preferences-system")
            if not settings_icon.isNull():
                return settings_icon
        icons = {
            "Home": QStyle.StandardPixmap.SP_DirHomeIcon,
            "Optimization": QStyle.StandardPixmap.SP_MediaPlay,
            "Apps": QStyle.StandardPixmap.SP_ComputerIcon,
            "Services": QStyle.StandardPixmap.SP_BrowserReload,
            "Settings": QStyle.StandardPixmap.SP_FileDialogDetailedView,
        }
        return QApplication.style().standardIcon(icons[page])

    def style_welcome_pill(self, button: QPushButton, selected: bool) -> None:
        if selected:
            bg = (
                "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2b87db, stop:1 #1b63a8)"
                if self.dark_mode
                else "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #cbd2dc, stop:1 #e2e8f0)"
            )
            fg = "#ffffff" if self.dark_mode else "#1e293b"
            border = "rgba(125,211,252,0.48)" if self.dark_mode else "#94a3b8"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; "
                "border-radius: 12px; padding: 5px 12px; font-weight: 700; font-size: 8.5pt; }"
            )
        else:
            bg = "rgba(255, 255, 255, 0.06)" if self.dark_mode else "#cbd2dc"
            fg = "#e2e8f0" if self.dark_mode else "#0f172a"
            border = "rgba(255, 255, 255, 0.10)" if self.dark_mode else "#94a3b8"
            hover_bg = "rgba(255, 255, 255, 0.12)" if self.dark_mode else "#b8c2d0"
            hover_fg = "#ffffff" if self.dark_mode else "#0f172a"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; border-radius: 12px; padding: 5px 12px; font-weight: 600; font-size: 8.5pt; }} "
                f"QPushButton:hover {{ background: {hover_bg}; color: {hover_fg}; }}"
            )

    def style_welcome_profile(self, button: QPushButton, active: bool = False) -> None:
        if active:
            bg = (
                "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2b87db, stop:1 #1b63a8)"
                if self.dark_mode
                else "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #cbd2dc, stop:1 #e2e8f0)"
            )
            fg = "#ffffff" if self.dark_mode else "#1e293b"
            border = "rgba(125,211,252,0.48)" if self.dark_mode else "#94a3b8"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; "
                "border-radius: 10px; padding: 10px 14px; "
                "font-size: 8.5pt; font-weight: 800; }"
            )
        else:
            bg = "rgba(255, 255, 255, 0.05)" if self.dark_mode else "#cbd2dc"
            fg = "#e2e8f0" if self.dark_mode else "#0f172a"
            border = "rgba(255, 255, 255, 0.08)" if self.dark_mode else "#94a3b8"
            hover_bg = "rgba(255, 255, 255, 0.10)" if self.dark_mode else "#b8c2d0"
            hover_fg = "#ffffff" if self.dark_mode else "#0f172a"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; border-radius: 10px; padding: 10px 14px; "
                "font-size: 8.5pt; font-weight: 700; } "
                f"QPushButton:hover {{ background: {hover_bg}; border-color: #94a3b8; color: {hover_fg}; }}"
            )

    def _theme_button_text(self) -> str:
        if self.dark_mode:
            return self.tr("🌙 Întunecată", "🌙 Dark")
        return self.tr("☀️ Luminoasă", "☀️ Light")

    def toggle_theme(self) -> None:
        self.stop_hardware_monitor()
        try:
            old_pixmap = self.grab()
            overlay = ThemeTransitionOverlay(self, old_pixmap, duration=110)
        except Exception:
            overlay = None

        self.dark_mode = not self.dark_mode
        self.settings.setValue("dark_mode", self.dark_mode)
        self._stylesheet_cache = self.stylesheet()
        self.setStyleSheet(self._stylesheet_cache)
        QApplication.instance().setStyleSheet(self._stylesheet_cache + self._polish_qss())

        theme_text = self._theme_button_text()
        if hasattr(self, "theme_header_btn") and self.theme_header_btn:
            try:
                self.theme_header_btn.setText(theme_text)
            except RuntimeError:
                pass
        if hasattr(self, "theme_sidebar_btn") and self.theme_sidebar_btn:
            try:
                self.theme_sidebar_btn.setText("🌙" if self.dark_mode else "☀️")
            except RuntimeError:
                pass
        if hasattr(self, "theme_welcome_btn") and self.theme_welcome_btn:
            try:
                self.theme_welcome_btn.setText(theme_text)
                self.style_welcome_pill(self.theme_welcome_btn, selected=False)
            except RuntimeError:
                pass

        if hasattr(self, "custom_title_bar") and self.custom_title_bar:
            try:
                self.custom_title_bar.update_theme(self.dark_mode)
            except Exception:
                pass

        if hasattr(self, "page_host") and self.page_host:
            for p in self._page_cache.values():
                try:
                    p.deleteLater()
                except Exception:
                    pass
            self._page_cache.clear()
            self.page_host.current = None
            for button in self.nav_buttons.values():
                button.update()
            self.update_sidebar_logo()
            self.show_page(self.current_page, animate=False)
        else:
            self.show_welcome()

        if overlay is not None:
            overlay.raise_()

    def update_sidebar_logo(self) -> None:
        if hasattr(self, "sidebar_logo") and self.sidebar_logo:
            logo_name = "VT-logo.png"
            pixmap = QPixmap(str(ROOT / logo_name))
            if not pixmap.isNull():
                self.sidebar_logo.setPixmap(pixmap.scaled(56, 56, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def update_welcome_logo(self) -> None:
        if hasattr(self, "welcome_logo") and self.welcome_logo:
            logo_name = "VT-logo.png"
            pixmap = QPixmap(str(ROOT / logo_name))
            if not pixmap.isNull():
                self.welcome_logo.setPixmap(pixmap.scaled(124, 124, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def toggle_language(self) -> None:
        self.stop_hardware_monitor()
        self.lang = "EN" if self.lang == "RO" else "RO"
        self.settings.setValue("language", self.lang)
        if hasattr(self, "lang_sidebar_btn"):
            self.lang_sidebar_btn.setText(self.lang)
        for page, button in self.nav_buttons.items():
            _icon, ro, en = self.nav_data[page]
            button.setToolTip(f"{self.tr(ro, en)} ({page})")
            button.update()
        if hasattr(self, "apply_button"):
            self.apply_button.setText(self.tr("Aplică optimizările", "Apply optimizations"))
        if self.optimization_notification_button is not None:
            self.optimization_notification_button.setText(
                "🔔 " + self.tr("Notificări", "Notifications")
            )
        if hasattr(self, "page_host") and self.page_host:
            for p in self._page_cache.values():
                try:
                    p.deleteLater()
                except Exception:
                    pass
            self._page_cache.clear()
            self.page_host.current = None
        self.show_page(self.current_page, animate=False)

    def create_quick_restore_point(self) -> None:
        from optimizer import create_restore_point
        self.statusBar().showMessage(
            self.tr("Se creează punctul de restaurare...", "Creating restore point..."),
            5000,
        )
        self.run_background_task(
            lambda: create_restore_point(self.profile),
            lambda res: self.statusBar().showMessage(
                self.tr("Punct de restaurare: ", "Restore point: ") + str(res),
                8000,
            ),
        )

    def setup_auto_game_booster(self) -> None:
        self._booster_game_processes = list(DEFAULT_GAME_PROCESSES)

        self._booster_enabled = False
        self._booster_active_games = set()
        self._booster_original_power_scheme = None
        self._booster_operation_running = False

        self.booster_watch_timer = QTimer(self)
        self.booster_watch_timer.setInterval(3000)
        self.booster_watch_timer.timeout.connect(self.check_auto_game_booster)

        if self._booster_enabled and self.background_mode:
            self.booster_watch_timer.start()
        self._update_booster_card()

    def toggle_auto_game_booster(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if not enabled:
            self._booster_enabled = False
            self.settings.setValue("booster/enabled", False)
            self.settings.sync()
            self.booster_watch_timer.stop()
            if self._booster_original_power_scheme:
                restore_power_scheme(self._booster_original_power_scheme)
                self._booster_original_power_scheme = None
            self._booster_active_games.clear()
            self.toggle_background_mode(False)
            self.statusBar().showMessage(
                self.tr("Auto-Game Booster a fost oprit.", "Auto-Game Booster stopped."),
                5000,
            )
            self._update_booster_card()
            return

        if not self.background_mode:
            self.toggle_background_mode(True)
        if not self.background_mode:
            self.booster_switch.blockSignals(True)
            self.booster_switch.setChecked(False)
            self.booster_switch.blockSignals(False)
            return

        self._booster_enabled = True
        self.settings.setValue("booster/enabled", True)
        self.settings.sync()
        self.booster_watch_timer.start()
        self.statusBar().showMessage(
            self.tr("Auto-Game Booster detectează automat jocurile în tray.", "Auto-Game Booster automatically detects games in the tray."),
            5000,
        )
        self._update_booster_card()

    def check_auto_game_booster(self) -> None:
        if not self._booster_enabled or not self.background_mode:
            return
        if self._booster_operation_running:
            return

        running = set(get_running_game_processes(self._booster_game_processes))
        new_games = running - self._booster_active_games
        stopped_games = self._booster_active_games - running

        if new_games:
            self._booster_operation_running = True
            if self._booster_original_power_scheme is None:
                self._booster_original_power_scheme = get_active_power_scheme()

            def boosted():
                result = activate_game_power_boost()
                return result

            def on_boosted(result):
                self._booster_operation_running = False
                self._booster_active_games.update(new_games)
                game_names = ", ".join(sorted(self._booster_active_games))
                self._update_booster_card(game_names)
                if hasattr(self, "tray_icon") and self.tray_icon.isVisible():
                    self.tray_icon.showMessage(
                        "VATRIXTweaker — Auto-Game Booster",
                        self.tr(f"{game_names} detectat. High Performance + RAM flush.", f"{game_names} detected. High Performance + RAM flush."),
                        QSystemTrayIcon.MessageIcon.Information,
                        4000,
                    )

            self.run_background_task(boosted, on_boosted, silent=True)
            return

        if stopped_games and not running:
            self._booster_operation_running = True

            def restored():
                if self._booster_original_power_scheme:
                    return restore_power_scheme(self._booster_original_power_scheme)
                return ""

            def on_restored(result):
                self._booster_operation_running = False
                self._booster_active_games.clear()
                self._booster_original_power_scheme = None
                self._update_booster_card()
                if hasattr(self, "tray_icon") and self.tray_icon.isVisible():
                    self.tray_icon.showMessage(
                        "VATRIXTweaker — Auto-Game Booster",
                        self.tr("Jocul s-a închis. Planul inițial a fost restaurat.", "Game closed. Original power plan restored."),
                        QSystemTrayIcon.MessageIcon.Information,
                        4000,
                    )

            self.run_background_task(restored, on_restored, silent=True)

    def _update_booster_card(self, active_games: str = "") -> None:
        if not hasattr(self, "booster_status_label"):
            return
        if active_games:
            self.booster_status_label.setText(
                self.tr(f"●  JOC ACTIV  ·  {active_games}", f"●  GAME ACTIVE  ·  {active_games}")
            )
        elif self._booster_enabled and self.background_mode:
            self.booster_status_label.setText(
                self.tr("●  Monitorizare activă în tray", "●  Monitoring active in tray")
            )
        else:
            self.booster_status_label.setText(
                self.tr("○  Oprit · Activează pentru detectare", "○  Off · Enable to detect games")
            )

    def toggle_background_mode(self, enabled: bool) -> None:
        self.background_mode = bool(enabled)
        self.settings.setValue("background_mode", self.background_mode)
        self.settings.sync()
        if hasattr(self, "background_switch") and self.background_switch.isChecked() != self.background_mode:
            self.background_switch.blockSignals(True)
            self.background_switch.setChecked(self.background_mode)
            self.background_switch.blockSignals(False)
        if enabled and not self.tray_available:
            self.settings.setValue("background_mode", False)
            self.settings.sync()
            self.background_mode = False
            self.statusBar().showMessage(
                self.tr(
                    "Zona de notificări nu este disponibilă. Rularea în fundal nu poate fi activată.",
                    "The system tray is unavailable. Background mode cannot be enabled.",
                ),
                6000,
            )
            if hasattr(self, "background_switch"):
                self.background_switch.blockSignals(True)
                self.background_switch.setChecked(False)
                self.background_switch.blockSignals(False)
            return
        if not enabled and getattr(self, "_booster_enabled", False):
            self._booster_enabled = False
            self.settings.setValue("booster/enabled", False)
            self.settings.sync()
            if hasattr(self, "booster_switch"):
                self.booster_switch.blockSignals(True)
                self.booster_switch.setChecked(False)
                self.booster_switch.blockSignals(False)
            if hasattr(self, "booster_watch_timer"):
                self.booster_watch_timer.stop()
            if getattr(self, "_booster_original_power_scheme", None):
                restore_power_scheme(self._booster_original_power_scheme)
                self._booster_original_power_scheme = None
            self._booster_active_games.clear()
            self._update_booster_card()
        elif enabled and getattr(self, "_booster_enabled", False) and hasattr(self, "booster_watch_timer"):
            self.booster_watch_timer.start()
            if hasattr(self, "booster_switch"):
                self.booster_switch.blockSignals(True)
                self.booster_switch.setChecked(True)
                self.booster_switch.blockSignals(False)
        if self.tray_available and hasattr(self, "tray_icon"):
            if self.background_mode:
                self.tray_icon.show()
            else:
                self.tray_icon.hide()
        self.statusBar().showMessage(
            self.tr(
                "Rularea în fundal este activată." if enabled else "Rularea în fundal este dezactivată.",
                "Background mode enabled." if enabled else "Background mode disabled.",
            ),
            4000,
        )

    def show_page(self, page: str, animate: bool = True) -> None:
        previous_page = self.current_page
        self.current_page = page
        for name, button in self.nav_buttons.items():
            is_active = (name == page)
            button.set_selected_state(is_active, animate=animate)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()
        titles = {name: self.tr(ro, en) for name, (_icon, ro, en) in self.nav_data.items()}
        if page == "Home":
            self.breadcrumb.setText(self._greeting_text())
            greeting_color = "#ffffff" if self.dark_mode else "#000000"
            self.breadcrumb.setStyleSheet(
                f"font-size: 22pt; font-weight: 700; color: {greeting_color};"
            )
        else:
            self.breadcrumb.setText(titles.get(page, page))
            self.breadcrumb.setStyleSheet("")
        self.breadcrumb.updateGeometry()
        if animate and page != previous_page:
            self._breadcrumb_animation.stop()
            self._breadcrumb_opacity.setOpacity(0.35)
            self._breadcrumb_animation.setStartValue(0.35)
            self._breadcrumb_animation.setEndValue(1.0)
            self._breadcrumb_animation.start()

        target_page = self._page_cache.get(page)
        if target_page is None:
            builders = {
                "Home": self.page_home,
                "Hardware": self.page_hardware,
                "Diagnostics": self.page_diagnostics,
                "Optimization": self.page_optimization,
                "Winget": self.page_winget,
                "Startup": self.page_startup,
                "Apps": self.page_apps,
                "Services": self.page_services,
            }
            self._building_page = True
            target_page = builders[page]()
            self._building_page = False
            self._page_cache[page] = target_page

        if page == "Startup" and hasattr(self, "_refresh_startup_entries"):
            self._refresh_startup_entries()
        if page == "Services" and hasattr(self, "refresh_services_page"):
            self.refresh_services_page()

        page_order = list(self.nav_data)
        previous_index = page_order.index(previous_page) if previous_page in self.nav_data else 0
        target_index = page_order.index(page) if page in self.nav_data else previous_index
        direction = 1 if target_index >= previous_index else -1
        self.page_host.show_page(
            target_page,
            animate=animate and page != previous_page,
            direction=direction,
        )
        temp_load_timer = getattr(self, "_temp_load_timer", None)
        if temp_load_timer is not None:
            if page == "Home":
                temp_load_timer.start()
            else:
                temp_load_timer.stop()
        if page == "Hardware":
            self.start_hardware_monitor()
        else:
            self.stop_hardware_monitor()
        if page == "Diagnostics":
            self.start_stutter_diagnostics()

    def _default_account_name(self) -> str:
        try:
            import getpass

            return getpass.getuser() or os.environ.get("USERNAME") or "PC"
        except Exception:
            return os.environ.get("USERNAME") or "PC"

    def _greeting_text(self) -> str:
        hour = QDateTime.currentDateTime().time().hour()
        if hour < 10:
            ro, en = "Bună dimineața", "Good morning"
        elif hour < 17:
            ro, en = "Bună ziua", "Good afternoon"
        else:
            ro, en = "Bună seara", "Good evening"
        name = getattr(self, "user_name", "") or self._default_account_name()
        return self.tr(f"{ro}, {name}", f"{en}, {name}")

    def open_global_search(self) -> None:
        SearchDialog(self).exec()

    def navigate_to_tweak(self, profile_name: str, action_id: str) -> None:
        if profile_name not in self.profile_data:
            return
        self.show_page("Optimization")
        self.select_profile(profile_name)
        row = getattr(self, "_action_rows", {}).get(action_id)
        if row is None:
            return

        def reveal() -> None:
            area = getattr(self, "action_area", None)
            if area is not None:
                area.ensureWidgetVisible(row, 0, 120)
            row.setStyleSheet(
                row.styleSheet() + "QWidget#actionRow { border: 2px solid #1d9e94; }"
            )

        QTimer.singleShot(60, reveal)

    def card(self) -> QFrame:
        frame = QFrame(objectName="glassCard")
        frame.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        return frame

    def _polish_qss(self) -> str:
        hover_border = (
            "rgba(37, 99, 235, 0.55)"
            if not self.dark_mode
            else "rgba(96, 165, 250, 0.55)"
        )
        return (
            "QFrame#glassCard { border: 2px solid rgba(148,163,184,0.32); }"
            "QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }"
            "QScrollBar::handle:vertical { background: rgba(148,163,184,0.35);"
            " border-radius: 5px; min-height: 30px; }"
            "QScrollBar::handle:vertical:hover { background: rgba(148,163,184,0.6); }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }"
            "QScrollBar::handle:horizontal { background: rgba(148,163,184,0.35);"
            " border-radius: 5px; min-width: 30px; }"
            "QScrollBar::handle:horizontal:hover { background: rgba(148,163,184,0.6); }"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
            f"QFrame#glassCard:hover {{ border: 1px solid {hover_border}; }}"
            "QWidget#actionRow:hover { border: 1px solid rgba(37,99,235,0.45); }"
        )

    def page_shell(self, title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 0, 4, 8)
        layout.setSpacing(8)
        description = QLabel(subtitle, objectName="pageHeaderSubtitle")
        description.setWordWrap(True)
        layout.addWidget(description)
        return page, layout

    def page_hardware(self) -> QWidget:
        page, layout = self.page_shell(
            self.tr("Monitor hardware", "Hardware monitor"),
            self.tr(
                "Urmărește în timp real procesorul, placa video, memoria și stocarea.",
                "Track your processor, graphics card, memory, and storage in real time.",
            ),
        )

        toolbar = QHBoxLayout()
        self.hardware_monitor_status = QLabel(
            self.tr("● Monitor oprit", "● Monitor stopped"),
            objectName="cardStatusTag",
        )
        toolbar.addWidget(self.hardware_monitor_status, 1)
        refresh_button = QPushButton(
            self.tr("⟳ Repornește monitorizarea", "⟳ Restart monitoring"),
            objectName="headerBtn",
        )
        refresh_button.clicked.connect(self.refresh_hardware_monitor)
        toolbar.addWidget(refresh_button)
        layout.addLayout(toolbar)

        self.hardware_monitor_message = QLabel(
            self.tr(
                "Datele sunt citite local. Disponibilitatea temperaturilor și a "
                "ventilatoarelor depinde de senzori și de placa de bază.",
                "Data is read locally. Temperature and fan readings depend on available hardware sensors.",
            ),
            objectName="muted",
        )
        self.hardware_monitor_message.setWordWrap(True)
        layout.addWidget(self.hardware_monitor_message)

        cards_grid = QGridLayout()
        cards_grid.setContentsMargins(0, 0, 0, 0)
        cards_grid.setSpacing(10)
        cards = {
            "cpu": HardwareMetricCard(
                self.tr("PROCESOR", "PROCESSOR"),
                "#22c55e",
            ),
            "gpu": HardwareMetricCard(
                self.tr("PLACĂ VIDEO", "GRAPHICS"),
                "#f97316",
            ),
            "memory": HardwareMetricCard(
                self.tr("MEMORIE RAM", "SYSTEM MEMORY"),
                "#eab308",
            ),
            "storage": HardwareMetricCard(
                self.tr("STOCARE", "STORAGE"),
                "#a78bfa",
                maximum=None,
            ),
        }
        self._hardware_metric_cards = cards
        cards_grid.addWidget(cards["cpu"], 0, 0)
        cards_grid.addWidget(cards["gpu"], 0, 1)
        cards_grid.addWidget(cards["memory"], 1, 0)
        cards_grid.addWidget(cards["storage"], 1, 1)
        layout.addLayout(cards_grid)

        sensor_heading = QLabel(
            self.tr("SENZORI DETECTAȚI", "DETECTED SENSORS"),
            objectName="cardTitle",
        )
        layout.addWidget(sensor_heading)
        self.hardware_sensor_list = QListWidget()
        self.hardware_sensor_list.setMinimumHeight(110)
        self._hardware_sensor_items = {}
        layout.addWidget(self.hardware_sensor_list, 1)
        return page

    def page_diagnostics(self) -> QWidget:
        page, layout = self.page_shell(
            self.tr("Stutter Detective", "Stutter Detective"),
            self.tr(
                "Păstrează în memorie activitatea recentă a procesorului, memoriei, "
                "discului și proceselor, pentru a căuta indicii după o sacadare.",
                "Keeps recent CPU, memory, disk, and process activity in memory to "
                "look for clues after a stutter.",
            ),
        )

        capture_card = QFrame(objectName="heroCard")
        capture_layout = QVBoxLayout(capture_card)
        capture_layout.setContentsMargins(16, 13, 16, 13)
        capture_layout.setSpacing(9)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(10)
        self.diagnostic_monitor_status = QLabel(
            self.tr("● Se pregătește monitorizarea...", "● Preparing monitor..."),
            objectName="cardStatusTag",
        )
        toolbar.addWidget(self.diagnostic_monitor_status)
        toolbar.addStretch(1)
        self.diagnostic_buffer_status = QLabel(
            self.tr("Buffer local  0 / 60 s", "Local buffer  0 / 60 s"),
            objectName="cardBigStatSub",
        )
        self.diagnostic_capture_button = QPushButton(
            "◉  " + self.tr("Prinde lagul", "Capture stutter"),
            objectName="actionPillBtn",
        )
        self.diagnostic_capture_button.setEnabled(False)
        self.diagnostic_capture_button.clicked.connect(
            self.capture_diagnostic_window
        )
        toolbar.addWidget(self.diagnostic_capture_button)
        capture_layout.addLayout(toolbar)

        buffer_row = QHBoxLayout()
        buffer_row.setContentsMargins(0, 0, 0, 0)
        buffer_row.setSpacing(10)
        self.diagnostic_buffer_progress = QProgressBar(
            objectName="modernProgressBar"
        )
        self.diagnostic_buffer_progress.setRange(0, 60)
        self.diagnostic_buffer_progress.setValue(0)
        self.diagnostic_buffer_progress.setTextVisible(False)
        self.diagnostic_buffer_progress.setFixedHeight(8)
        buffer_row.addWidget(self.diagnostic_buffer_progress, 1)
        buffer_row.addWidget(self.diagnostic_buffer_status)
        capture_layout.addLayout(buffer_row)

        self.diagnostic_capture_progress = QProgressBar()
        self.diagnostic_capture_progress.setRange(0, 10)
        self.diagnostic_capture_progress.setValue(0)
        self.diagnostic_capture_progress.setTextVisible(True)
        self.diagnostic_capture_progress.setObjectName("modernProgressBar")
        self.diagnostic_capture_progress.setFormat(
            self.tr("Capturare: %p%", "Capturing: %p%")
        )
        self.diagnostic_capture_progress.setVisible(False)
        capture_layout.addWidget(self.diagnostic_capture_progress)

        explanation = QLabel(
            self.tr(
                "Date locale, păstrate temporar în memorie. Valorile sunt indicii, "
                "nu o dovadă a cauzei sacadării.",
                "Local data, temporarily kept in memory. Readings are clues, "
                "not proof of the stutter cause.",
            ),
            objectName="cardBigStatSub",
        )
        explanation.setWordWrap(True)
        capture_layout.addWidget(explanation)
        layout.addWidget(capture_card)

        charts_layout = QGridLayout()
        charts_layout.setContentsMargins(0, 0, 0, 0)
        charts_layout.setSpacing(10)
        self._diagnostic_charts = {}
        self._diagnostic_values = {}
        self._diagnostic_details = {}
        metric_specs = (
            (
                "cpu",
                self.tr("PROCESOR", "PROCESSOR"),
                self.tr("Încărcare totală și nucleu maxim", "Total and busiest-core load"),
                "#22c55e",
                100.0,
            ),
            (
                "memory",
                self.tr("MEMORIE", "MEMORY"),
                self.tr("Memorie RAM utilizată", "RAM in use"),
                "#eab308",
                100.0,
            ),
            (
                "disk",
                self.tr("DISC I/O", "DISK I/O"),
                self.tr("Citire și scriere pe secundă", "Read and write per second"),
                "#a78bfa",
                None,
            ),
        )
        for column, (key, title, detail, color, maximum) in enumerate(metric_specs):
            card = QFrame(objectName="glassCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 11, 14, 10)
            card_layout.setSpacing(2)
            heading = QLabel(title, objectName="cardCategory")
            value = QLabel("—", objectName="cardBigStat")
            subheading = QLabel(detail, objectName="cardBigStatSub")
            chart = TelemetryChart(color, maximum=maximum)
            chart.setMinimumHeight(54)
            chart.setMaximumHeight(66)
            card_layout.addWidget(heading)
            card_layout.addWidget(value)
            card_layout.addWidget(subheading)
            card_layout.addWidget(chart)
            charts_layout.addWidget(card, 0, column)
            self._diagnostic_charts[key] = chart
            self._diagnostic_values[key] = value
            self._diagnostic_details[key] = subheading
        layout.addLayout(charts_layout)

        analysis_card = QFrame(objectName="glassCard")
        analysis_layout = QVBoxLayout(analysis_card)
        analysis_layout.setContentsMargins(16, 12, 16, 12)
        analysis_layout.setSpacing(6)
        analysis_header = QHBoxLayout()
        analysis_header.setContentsMargins(0, 0, 0, 0)
        analysis_heading = QLabel(
            self.tr("REZULTATUL ANALIZEI", "ANALYSIS RESULT"),
            objectName="cardCategory",
        )
        analysis_header.addWidget(analysis_heading)
        self.diagnostic_analysis_badge = QLabel(
            self.tr("ÎN AȘTEPTARE", "WAITING"),
            objectName="cardStatusTagWarning",
        )
        analysis_header.addStretch(1)
        analysis_header.addWidget(self.diagnostic_analysis_badge)
        analysis_layout.addLayout(analysis_header)
        self.diagnostic_analysis = QLabel(
            self.tr(
                "Nu există încă o captură. După o sacadare, apasă „Prinde lagul”.",
                "No capture yet. After a stutter, press “Capture stutter”.",
            ),
            objectName="cardBigStatSub",
        )
        self.diagnostic_analysis.setWordWrap(True)
        self.diagnostic_analysis_scroll = SmoothScrollArea()
        self.diagnostic_analysis_scroll.setWidgetResizable(True)
        self.diagnostic_analysis_scroll.setMinimumHeight(96)
        self.diagnostic_analysis_scroll.setMaximumHeight(190)
        self.diagnostic_analysis_scroll.setWidget(self.diagnostic_analysis)
        analysis_layout.addWidget(self.diagnostic_analysis_scroll)
        layout.addWidget(analysis_card)

        timeline_card = QFrame(objectName="glassCard")
        timeline_layout = QVBoxLayout(timeline_card)
        timeline_layout.setContentsMargins(16, 12, 16, 12)
        timeline_layout.setSpacing(7)
        timeline_heading = QLabel(
            self.tr("CRONOLOGIA CAPTURII", "CAPTURE TIMELINE"),
            objectName="cardCategory",
        )
        timeline_layout.addWidget(timeline_heading)
        self.diagnostic_empty_state = QWidget()
        empty_layout = QVBoxLayout(self.diagnostic_empty_state)
        empty_layout.setContentsMargins(0, 5, 0, 5)
        empty_layout.setSpacing(3)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon = QLabel("◷", objectName="cardBigStat")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setStyleSheet("color: rgba(148, 163, 184, 0.75);")
        empty_title = QLabel(
            self.tr("Capturile tale vor apărea aici", "Your captures will appear here"),
            objectName="cardTitle",
        )
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_hint = QLabel(
            self.tr(
                "Apasă «Prinde lagul» după ce observi o sacadare.",
                "Press “Capture stutter” after noticing a stutter.",
            ),
            objectName="muted",
        )
        empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_hint)
        timeline_layout.addWidget(self.diagnostic_empty_state, 1)
        self.diagnostic_timeline = QListWidget()
        self.diagnostic_timeline.setMaximumHeight(150)
        self.diagnostic_timeline.hide()
        timeline_layout.addWidget(self.diagnostic_timeline, 1)
        layout.addWidget(timeline_card, 1)
        return page

    def start_stutter_diagnostics(self) -> None:
        worker = self._stutter_worker
        if worker is not None and worker.isRunning():
            self._update_diagnostic_buffer_status()
            return

        recorder = self._stutter_recorder
        if recorder is None:
            recorder = StutterDiagnostics()
            self._stutter_recorder = recorder
        worker = StutterDiagnosticsWorker(recorder, self)
        worker.sample_ready.connect(self.update_stutter_sample)
        worker.capture_ready.connect(self.show_stutter_capture)
        worker.capture_progress.connect(self.update_stutter_capture_progress)
        worker.failed.connect(self.stutter_diagnostics_failed)
        worker.finished.connect(
            lambda current=worker: self._stutter_diagnostics_finished(current)
        )
        worker.finished.connect(worker.deleteLater)
        self._stutter_worker = worker
        if self.diagnostic_monitor_status is not None:
            self.diagnostic_monitor_status.setText(
                self.tr("● Monitorizare activă în fundal", "● Background monitor active")
            )
        worker.start()

    def stop_stutter_diagnostics(self) -> None:
        worker = self._stutter_worker
        if worker is None:
            return
        worker.stop_monitoring()
        if worker.isRunning():
            worker.wait(3000)
        if self._stutter_worker is worker and not worker.isRunning():
            self._stutter_worker = None

    def _stutter_diagnostics_finished(
        self, worker: StutterDiagnosticsWorker
    ) -> None:
        if self._stutter_worker is worker:
            self._stutter_worker = None

    def _update_diagnostic_buffer_status(self) -> None:
        recorder = self._stutter_recorder
        if recorder is None:
            return
        if self.diagnostic_buffer_status is not None:
            self.diagnostic_buffer_status.setText(
                self.tr(
                    f"Buffer local  {recorder.sample_count} / 60 s",
                    f"Local buffer  {recorder.sample_count} / 60 s",
                )
            )
        if self.diagnostic_buffer_progress is not None:
            self.diagnostic_buffer_progress.setValue(recorder.sample_count)
        progress = recorder.capture_progress
        if self.diagnostic_capture_button is not None:
            self.diagnostic_capture_button.setEnabled(
                recorder.sample_count >= 2 and progress is None
            )

    @Slot(object)
    def update_stutter_sample(self, value: object) -> None:
        if not isinstance(value, StutterSample):
            return
        self._update_diagnostic_buffer_status()
        disk_rate = (
            (value.disk_read_bytes_per_second or 0.0)
            + (value.disk_write_bytes_per_second or 0.0)
        )
        if "cpu" in self._diagnostic_charts:
            self._diagnostic_charts["cpu"].add_sample(value.cpu_percent)
            self._diagnostic_charts["memory"].add_sample(value.memory_percent)
            self._diagnostic_charts["disk"].add_sample(
                disk_rate / (1024 * 1024)
                if value.disk_read_bytes_per_second is not None
                or value.disk_write_bytes_per_second is not None
                else None
            )
            self._diagnostic_values["cpu"].setText(
                f"{value.cpu_percent:.0f}%"
            )
            self._diagnostic_details["cpu"].setText(
                self.tr(
                    f"Nucleu maxim {value.max_core_percent:.0f}%",
                    f"Busiest core {value.max_core_percent:.0f}%",
                )
            )
            self._diagnostic_values["memory"].setText(
                f"{value.memory_percent:.0f}%"
            )
            self._diagnostic_values["disk"].setText(
                f"{disk_rate / (1024 * 1024):.1f} MB/s"
                if value.disk_read_bytes_per_second is not None
                or value.disk_write_bytes_per_second is not None
                else "—"
            )

    def capture_diagnostic_window(self) -> None:
        recorder = self._stutter_recorder
        if recorder is None or recorder.sample_count < 2:
            self.statusBar().showMessage(
                self.tr(
                    "Așteaptă câteva secunde până se formează bufferul de diagnosticare.",
                    "Wait a few seconds for the diagnostic buffer to fill.",
                ),
                5000,
            )
            return
        if not recorder.request_capture(post_samples=10):
            return
        if self.diagnostic_capture_button is not None:
            self.diagnostic_capture_button.setEnabled(False)
        if self.diagnostic_capture_progress is not None:
            self.diagnostic_capture_progress.setValue(0)
            self.diagnostic_capture_progress.setVisible(True)
        if self.diagnostic_analysis_badge is not None:
            self.diagnostic_analysis_badge.setText(
                self.tr("CAPTURARE", "CAPTURING")
            )
        if self.diagnostic_analysis is not None:
            self.diagnostic_analysis.setText(
                self.tr(
                    "Captură pornită: se păstrează istoricul recent și se mai colectează 10 secunde...",
                    "Capture started: preserving recent history and collecting 10 more seconds...",
                )
            )
        self._update_diagnostic_buffer_status()

    @Slot(int, int)
    def update_stutter_capture_progress(self, completed: int, total: int) -> None:
        if self.diagnostic_capture_progress is None:
            return
        self.diagnostic_capture_progress.setMaximum(total)
        self.diagnostic_capture_progress.setValue(completed)
        self.diagnostic_capture_progress.setVisible(True)
        self._update_diagnostic_buffer_status()

    @Slot(object)
    def show_stutter_capture(self, value: object) -> None:
        if not isinstance(value, StutterCapture):
            return
        report = analyze_stutter_capture(value)
        findings = []
        for finding in report.findings:
            if finding.category == "cpu":
                process_note = (
                    self.tr(
                        f" Programul cu cea mai mare utilizare CPU în acel moment: {finding.process_name}. Asta este o asociere, nu dovada că programul a cauzat sacadarea.",
                        f" Program with the highest CPU use at that moment: {finding.process_name}. This is a correlation, not proof it caused the stutter.",
                    )
                    if finding.process_name
                    else self.tr(
                        " Nu s-a evidențiat un program anume ca sursă a încărcării.",
                        " No specific program stood out as the source of the load.",
                    )
                )
                findings.append(
                    self.tr(
                        f"PROCESORUL A FOST FOARTE SOLICITAT\nUtilizarea totală a ajuns la {report.cpu_peak_percent:.0f}%, iar cel mai ocupat nucleu la {report.max_core_peak_percent:.0f}%. Când procesorul nu ține pasul cu jocul, pot apărea scăderi de FPS sau pauze scurte.{process_note}\nCe poți încerca: închide aplicațiile inutile din fundal și redu temporar setările jocului care solicită procesorul, apoi capturează din nou.",
                        f"THE PROCESSOR WAS UNDER HEAVY LOAD\nTotal CPU use reached {report.cpu_peak_percent:.0f}%, and the busiest core reached {report.max_core_peak_percent:.0f}%. If the processor cannot keep up with the game, FPS drops or brief pauses can occur.{process_note}\nTry this: close unnecessary background apps and temporarily lower CPU-heavy game settings, then capture again.",
                    )
                )
            elif finding.category == "memory":
                process_note = (
                    self.tr(
                        f" Programul care folosea cea mai multă memorie: {finding.process_name}. Este o asociere, nu dovada că el a provocat sacadarea.",
                        f" Program using the most memory: {finding.process_name}. This is a correlation, not proof it caused the stutter.",
                    )
                    if finding.process_name
                    else ""
                )
                findings.append(
                    self.tr(
                        f"MEMORIA RAM A FOST APROAPE PLINĂ\nEra utilizată în proporție de {report.memory_peak_percent:.0f}%. Când rămâne puțină memorie liberă, Windows poate muta date pe disc și jocul se poate opri pentru scurt timp.{process_note}\nCe poți încerca: închide programele pe care nu le folosești și verifică dacă problema se repetă.",
                        f"RAM WAS NEARLY FULL\n{report.memory_peak_percent:.0f}% was in use. When little memory is free, Windows may move data to disk and the game can pause briefly.{process_note}\nTry this: close apps you are not using and check whether the stutter repeats.",
                    )
                )
            elif finding.category == "disk":
                disk_peak = report.disk_peak_bytes_per_second / (1024 * 1024)
                process_note = (
                    self.tr(
                        f" Programul cu cea mai mare activitate pe disc atunci: {finding.process_name}. Este o asociere, nu dovada că el a provocat sacadarea.",
                        f" Program with the most disk activity at that moment: {finding.process_name}. This is a correlation, not proof it caused the stutter.",
                    )
                    if finding.process_name
                    else ""
                )
                findings.append(
                    self.tr(
                        f"DISCUL A LUCRAT INTENS\nS-au citit sau scris până la {disk_peak:.0f} MB de date pe secundă.{process_note} Asta poate coincide cu încărcarea resurselor jocului, dar viteza mare singură nu dovedește că discul a blocat jocul.\nCe poți încerca: oprește temporar descărcările și copiile de fișiere în timpul jocului și verifică dacă sacadarea dispare.",
                        f"THE DRIVE WAS BUSY\nUp to {disk_peak:.0f} MB of data per second was being read or written.{process_note} This can coincide with game asset loading, but high throughput alone does not prove the drive stalled the game.\nTry this: pause downloads and file copies while gaming, then check whether the stutter goes away.",
                    )
                )
        if not findings:
            findings.append(
                self.tr(
                    "NU AM GĂSIT UN VINOVAT CLAR\nÎn timpul capturii, procesorul, memoria RAM și activitatea discului nu au trecut pragurile de alertă. Sacadarea poate ține de placa video, driver, temperatură, rețea sau joc; este posibil și ca vârful să fi fost prea scurt pentru a fi prins.\nCe poți încerca: capturează din nou imediat după următoarea sacadare. Acest monitor nu măsoară direct FPS-ul, timpul fiecărui cadru, placa video sau temperatura.",
                    "NO CLEAR CAUSE FOUND\nDuring this capture, CPU, RAM, and disk activity did not cross the alert thresholds. The stutter may be related to the GPU, a driver, temperature, network, or the game; the spike may also have been too brief to catch.\nTry this: capture again immediately after the next stutter. This monitor does not directly measure FPS, frame time, GPU, or temperature.",
                )
            )

        suspect_lines = []
        for process in report.suspects:
            io_rate = (process.read_bytes_per_second or 0.0) + (
                process.write_bytes_per_second or 0.0
            )
            suspect_lines.append(
                self.tr(
                    f"{process.name} (PID {process.pid}) • CPU {process.cpu_percent:.1f}% • RAM {process.memory_bytes / (1024 * 1024):.0f} MB • I/O {io_rate / (1024 * 1024):.1f} MB/s",
                    f"{process.name} (PID {process.pid}) • CPU {process.cpu_percent:.1f}% • RAM {process.memory_bytes / (1024 * 1024):.0f} MB • I/O {io_rate / (1024 * 1024):.1f} MB/s",
                )
            )
        summary = self.tr(
            "Pe înțelesul tuturor — indicii observate:\n\n",
            "In plain language — clues observed:\n\n",
        ) + "\n\n".join(findings)
        summary += self.tr(
            "\n\nNotă: valorile sunt vârfurile din toată perioada capturată (istoricul recent și cele 10 secunde de după apăsare), nu neapărat din secunda exactă a sacadării. Corelația nu dovedește cauza.",
            "\n\nNote: these are peaks across the whole capture (recent history plus 10 seconds after pressing capture), not necessarily the exact second of the stutter. Correlation does not prove cause.",
        )
        if suspect_lines:
            summary += (
                "\n\n"
                + self.tr(
                    "Alte programe active (nu înseamnă automat că ele au cauzat problema):",
                    "Other active programs (this does not automatically mean they caused the issue):",
                )
                + "\n"
            )
            summary += "\n".join(suspect_lines)
        if self.diagnostic_analysis is not None:
            self.diagnostic_analysis.setText(summary)
        if self.diagnostic_analysis_badge is not None:
            if report.findings:
                self.diagnostic_analysis_badge.setObjectName("cardStatusTag")
                self.diagnostic_analysis_badge.setText(
                    self.tr("POSIBILE INDICII", "POSSIBLE CLUES")
                )
            else:
                self.diagnostic_analysis_badge.setObjectName(
                    "cardStatusTagWarning"
                )
                self.diagnostic_analysis_badge.setText(
                    self.tr("FĂRĂ VÂRF CLAR", "NO CLEAR SPIKE")
                )
            self.diagnostic_analysis_badge.style().unpolish(
                self.diagnostic_analysis_badge
            )
            self.diagnostic_analysis_badge.style().polish(
                self.diagnostic_analysis_badge
            )

        if self.diagnostic_timeline is not None:
            self.diagnostic_timeline.clear()
            for sample in value.samples:
                sample_disk = (
                    (sample.disk_read_bytes_per_second or 0.0)
                    + (sample.disk_write_bytes_per_second or 0.0)
                ) / (1024 * 1024)
                timestamp = sample.timestamp.astimezone().strftime("%H:%M:%S")
                self.diagnostic_timeline.addItem(
                    self.tr(
                        f"{timestamp} • CPU {sample.cpu_percent:.0f}% (nucleu {sample.max_core_percent:.0f}%) • RAM {sample.memory_percent:.0f}% • disc {sample_disk:.1f} MB/s",
                        f"{timestamp} • CPU {sample.cpu_percent:.0f}% (core {sample.max_core_percent:.0f}%) • memory {sample.memory_percent:.0f}% • disk {sample_disk:.1f} MB/s",
                    )
                )
            self.diagnostic_timeline.show()
        if self.diagnostic_empty_state is not None:
            self.diagnostic_empty_state.hide()
        if self.diagnostic_capture_progress is not None:
            self.diagnostic_capture_progress.setVisible(False)
        if self.diagnostic_capture_button is not None:
            self.diagnostic_capture_button.setEnabled(True)
        self.statusBar().showMessage(
            self.tr(
                f"Captura analizată: {len(value.samples)} mostre. Indiciile nu reprezintă un diagnostic cert.",
                f"Capture analyzed: {len(value.samples)} samples. Findings are not a definitive diagnosis.",
            ),
            10000,
        )

    def stutter_diagnostics_failed(self, error: str) -> None:
        if self.diagnostic_monitor_status is not None:
            self.diagnostic_monitor_status.setText(
                self.tr(
                    f"● Monitor oprit: {error}",
                    f"● Monitor stopped: {error}",
                )
            )
        if self.diagnostic_capture_progress is not None:
            self.diagnostic_capture_progress.setVisible(False)
        if self.diagnostic_capture_button is not None:
            self.diagnostic_capture_button.setEnabled(False)

    def start_hardware_monitor(self) -> None:
        worker = self._hardware_monitor_worker
        if worker is not None and worker.isRunning():
            return

        if self.hardware_monitor_status is not None:
            self.hardware_monitor_status.setText(
                self.tr("● Se conectează la senzori...", "● Connecting to sensors...")
            )
        worker = HardwareMonitorWorker(ROOT, self)
        worker.sample_ready.connect(self.update_hardware_monitor)
        worker.status_changed.connect(self._hardware_monitor_status_changed)
        worker.failed.connect(self._hardware_monitor_failed)
        worker.finished.connect(
            lambda current=worker: self._hardware_monitor_finished(current)
        )
        worker.finished.connect(worker.deleteLater)
        self._hardware_monitor_worker = worker
        worker.start()

    def stop_hardware_monitor(self) -> None:
        worker = self._hardware_monitor_worker
        if worker is None:
            return
        worker.stop_monitoring()
        if worker.isRunning():
            worker.wait(3000)
        if self._hardware_monitor_worker is worker and not worker.isRunning():
            self._hardware_monitor_worker = None

    def refresh_hardware_monitor(self) -> None:
        self.stop_hardware_monitor()
        self.start_hardware_monitor()

    def _hardware_monitor_finished(self, worker: HardwareMonitorWorker) -> None:
        if self._hardware_monitor_worker is worker:
            self._hardware_monitor_worker = None

    def _hardware_monitor_status_changed(self, status: str) -> None:
        if self.hardware_monitor_status is None:
            return
        if status == "connected":
            self.hardware_monitor_status.setText(
                self.tr("● Senzori LHM conectați", "● LHM sensors connected")
            )
            self.hardware_monitor_message.setText(
                self.tr(
                    "Monitorizare locală activă. Valorile sunt doar citite; unele "
                    "componente pot să nu expună toți senzorii.",
                    "Local monitoring is active. Values are read-only; some "
                    "components may not expose every sensor.",
                )
            )
            return

        message = status.partition(": ")[2] or status
        self.hardware_monitor_status.setText(
            self.tr(
                "● Monitorizare de bază • senzori limitați",
                "● Basic monitoring • limited sensors",
            )
        )
        self.hardware_monitor_message.setText(
            self.tr(
                f"LibreHardwareMonitor nu este disponibil: {message}. CPU, RAM și "
                "activitatea discului continuă să fie măsurate.",
                f"LibreHardwareMonitor is unavailable: {message}. CPU, RAM, and "
                "disk activity are still measured.",
            )
        )

    def _hardware_monitor_failed(self, error: str) -> None:
        if self.hardware_monitor_status is not None:
            self.hardware_monitor_status.setText(
                self.tr("● Eroare de monitorizare", "● Monitoring error")
            )
        if hasattr(self, "hardware_monitor_message"):
            self.hardware_monitor_message.setText(error)

    def update_hardware_monitor(self, value: object) -> None:
        if self.current_page != "Hardware" or not isinstance(value, HardwareSnapshot):
            return
        cards = self._hardware_metric_cards
        if not cards:
            return

        sensors = value.sensors
        cpu_temp = find_sensor(
            sensors, "Cpu", "Temperature", ("package", "tctl", "die", "core")
        )
        cpu_clock = find_sensor(
            sensors, "Cpu", "Clock", ("core #0", "core", "average")
        )
        gpu_load = find_sensor(sensors, "Gpu", "Load", ("core", "gpu"))
        gpu_temp = find_sensor(
            sensors, "Gpu", "Temperature", ("core", "hot spot", "edge")
        )
        gpu_clock = find_sensor(sensors, "Gpu", "Clock", ("core", "gpu"))
        gpu_memory = find_sensor(
            sensors, "Gpu", "Data", ("memory used", "memory")
        )
        ram_temp = find_sensor(sensors, "Memory", "Temperature")
        storage_temp = find_sensor(sensors, "Storage", "Temperature")

        cpu_details = [
            self.tr(
                f"{len(value.per_core_percent)} fire logice",
                f"{len(value.per_core_percent)} logical threads",
            )
        ]
        if cpu_clock is not None:
            cpu_details.append(f"{cpu_clock.value:.0f} MHz")
        elif value.cpu_frequency_mhz is not None:
            cpu_details.append(f"{value.cpu_frequency_mhz:.0f} MHz")
        if cpu_temp is not None:
            cpu_details.append(f"{cpu_temp.value:.0f} °C")
        cpu_fans = [
            sensor for sensor in sensors if sensor.sensor_type.casefold() == "fan"
        ]
        if cpu_fans:
            cpu_details.append(
                self.tr(
                    f"{cpu_fans[0].value:.0f} RPM • {cpu_fans[0].name}",
                    f"{cpu_fans[0].value:.0f} RPM • {cpu_fans[0].name}",
                )
            )
        cards["cpu"].update_metric(
            f"{value.cpu_percent:.0f}%",
            " • ".join(cpu_details),
            value.cpu_percent,
        )

        gpu_present = any(
            sensor.device_type.casefold().startswith("gpu") for sensor in sensors
        )
        gpu_details = []
        if gpu_temp is not None:
            gpu_details.append(f"{gpu_temp.value:.0f} °C")
        if gpu_clock is not None:
            gpu_details.append(f"{gpu_clock.value:.0f} MHz")
        if gpu_memory is not None:
            gpu_details.append(
                self.tr(
                    f"memorie video {self._format_sensor_value(gpu_memory)}",
                    f"video memory {self._format_sensor_value(gpu_memory)}",
                )
            )
        if not gpu_present:
            gpu_value_text = self.tr("Indisponibil", "Unavailable")
            gpu_details.append(
                self.tr(
                    "Nu a fost detectat un senzor GPU compatibil.",
                    "No compatible GPU sensor was detected.",
                )
            )
        elif gpu_load is not None:
            gpu_value_text = f"{gpu_load.value:.0f}%"
        else:
            gpu_value_text = self.tr("Fără date", "No reading")
            gpu_details.append(
                self.tr(
                    "Placa video nu expune utilizarea GPU.",
                    "The graphics card does not expose GPU utilization.",
                )
            )
        cards["gpu"].update_metric(
            gpu_value_text,
            " • ".join(gpu_details) or self.tr("Senzor GPU detectat", "GPU sensor detected"),
            gpu_load.value if gpu_load is not None else None,
        )

        memory_used = value.memory_total_bytes - value.memory_available_bytes
        memory_details = self.tr(
            f"{self._format_bytes(memory_used)} folosiți din "
            f"{self._format_bytes(value.memory_total_bytes)} • "
            f"{self._format_bytes(value.memory_available_bytes)} disponibili",
            f"{self._format_bytes(memory_used)} used of "
            f"{self._format_bytes(value.memory_total_bytes)} • "
            f"{self._format_bytes(value.memory_available_bytes)} available",
        )
        if ram_temp is not None:
            memory_details += f" • {ram_temp.value:.0f} °C"
        cards["memory"].update_metric(
            f"{value.memory_used_percent:.0f}%",
            memory_details,
            value.memory_used_percent,
        )

        read_rate = value.disk_read_bytes_per_second
        write_rate = value.disk_write_bytes_per_second
        throughput = sum(rate for rate in (read_rate, write_rate) if rate is not None)
        storage_details = self.tr(
            f"Citire {self._format_rate(read_rate)} • scriere {self._format_rate(write_rate)}",
            f"Read {self._format_rate(read_rate)} • write {self._format_rate(write_rate)}",
        )
        if storage_temp is not None:
            storage_details += self.tr(
                f" • {storage_temp.device}: {storage_temp.value:.0f} °C",
                f" • {storage_temp.device}: {storage_temp.value:.0f} °C",
            )
        cards["storage"].update_metric(
            self.tr("Activitate disc", "Disk activity"),
            storage_details,
            throughput / (1024 * 1024)
            if read_rate is not None or write_rate is not None
            else None,
        )
        self._update_hardware_sensor_list(sensors)

    def _update_hardware_sensor_list(
        self, sensors: tuple[SensorReading, ...]
    ) -> None:
        sensor_list = self.hardware_sensor_list
        if sensor_list is None:
            return
        desired = {
            sensor.identifier: sensor
            for sensor in sensors[:120]
        }
        for identifier in tuple(self._hardware_sensor_items):
            if identifier not in desired:
                item = self._hardware_sensor_items.pop(identifier)
                row = sensor_list.row(item)
                if row >= 0:
                    sensor_list.takeItem(row)
        for identifier, sensor in desired.items():
            text = (
                f"{sensor.device} • {sensor.name}: "
                f"{self._format_sensor_value(sensor)}"
            )
            item = self._hardware_sensor_items.get(identifier)
            if item is None:
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, identifier)
                self._hardware_sensor_items[identifier] = item
                sensor_list.addItem(item)
            elif item.text() != text:
                item.setText(text)

    @staticmethod
    def _format_bytes(value: float | int) -> str:
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024 or unit == "TB":
                return f"{amount:.1f} {unit}"
            amount /= 1024
        return f"{amount:.1f} TB"

    @classmethod
    def _format_rate(cls, value: float | None) -> str:
        return cls._format_bytes(value) + "/s" if value is not None else "—"

    @classmethod
    def _format_sensor_value(cls, sensor: SensorReading) -> str:
        units = {
            "temperature": "°C",
            "load": "%",
            "clock": "MHz",
            "frequency": "Hz",
            "fan": "RPM",
            "power": "W",
            "voltage": "V",
            "current": "A",
            "flow": "L/h",
            "noise": "dBA",
            "humidity": "%",
        }
        sensor_type = sensor.sensor_type.casefold()
        if sensor_type == "data":
            return cls._format_bytes(sensor.value)
        if sensor_type == "throughput":
            return cls._format_bytes(sensor.value) + "/s"
        unit = units.get(sensor_type, "")
        return f"{sensor.value:.1f}{' ' + unit if unit else ''}"

    def page_home(self) -> QWidget:
        """
        CleanMyMac-inspired dashboard page:
        1. Top Hero Card: Smart Care / System Status with real-time health indicator,
           detected bottlenecks/recommendations, and the prominent pulsing Scan/Stop button.
        2. 2x2 Glassmorphism Interactive Grid:
           - Junk Files (cleanup estimate, 1-click clean)
           - Startup Programs (number of autorun apps, open startup manager)
           - RAM Memory (real-time usage %, 1-click optimize)
           - WinGet & Apps (installed software inventory)
        3. Side-by-side latency benchmark and Auto-Game Booster cards.
        4. Collapsible detailed hardware specs and battery wear diagnostics.
        """
        self._home_page_generation += 1
        home_page_generation = self._home_page_generation
        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(6, 6, 6, 16)
        layout.setSpacing(16)

        # -------------------------------------------------------------
        # 1. HERO CARD: SMART CARE / SYSTEM STATUS
        # -------------------------------------------------------------
        hero = QFrame(objectName="heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(26, 20, 26, 20)
        hero_layout.setSpacing(22)

        hero_left = QVBoxLayout()
        hero_left.setSpacing(6)

        tag_row = QHBoxLayout()
        tag_row.setSpacing(8)
        smart_care_tag = QLabel(self.tr("SMART CARE • STARE SISTEM", "SMART CARE • SYSTEM STATUS"))
        smart_care_tag.setObjectName("cardCategory")
        smart_care_tag.setStyleSheet(f"color: {'#38bdf8' if self.dark_mode else '#000000'}; font-weight: 800; letter-spacing: 1.5px;")
        tag_row.addWidget(smart_care_tag)
        tag_row.addStretch()
        hero_left.addLayout(tag_row)

        self.hero_status_title = QLabel(
            self.tr("Sistemul tău este monitorizat și optimizat în timp real.", "Your system is monitored and optimized in real time."),
            objectName="heroTitle",
        )
        self.hero_status_title.setWordWrap(True)
        hero_left.addWidget(self.hero_status_title)

        # Real-time summary subtitle
        memory_status = get_memory_status()
        total_ram = (memory_status.get("total") or 0) / (1024 ** 3)
        used_ram = (memory_status.get("used") or 0) / (1024 ** 3)
        ram_pct = int((used_ram / total_ram * 100)) if total_ram else 0

        self.hero_status_sub = QLabel(
            self.tr(
                f"RAM: {used_ram:.1f}/{total_ram:.1f} GB ({ram_pct}%) • Monitorizare activă • Profil: {self.profile.upper()}",
                f"RAM: {used_ram:.1f}/{total_ram:.1f} GB ({ram_pct}%) • Active monitoring • Profile: {self.profile.upper()}",
            ),
            objectName="heroSub",
        )
        hero_left.addWidget(self.hero_status_sub)

        # Action pills below hero text
        pills_row = QHBoxLayout()
        pills_row.setSpacing(8)

        optimize_btn = QPushButton("✦ " + self.tr("Deschide Optimizarea", "Open Optimization"), objectName="actionPillBtn")
        optimize_btn.clicked.connect(lambda: self.show_page("Optimization"))
        pills_row.addWidget(optimize_btn)

        maintenance_btn = QPushButton("⟲ " + self.tr("Rulează Întreținerea", "Run Maintenance"), objectName="softCardBtn")
        maintenance_btn.clicked.connect(self.run_maintenance)
        pills_row.addWidget(maintenance_btn)

        pills_row.addStretch()
        hero_left.addLayout(pills_row)

        hero_layout.addLayout(hero_left, 1)

        # Right side of Hero: Automated live telemetry pulse radar (no manual scan button)
        hero_right = QVBoxLayout()
        hero_right.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.live_pulse = LivePulseMonitor(hero, diameter=64)
        self.live_pulse.set_dark_mode(self.dark_mode)
        hero_right.addWidget(self.live_pulse)

        hero_layout.addLayout(hero_right)
        layout.addWidget(hero)

        # -------------------------------------------------------------
        # 2. 2x2 GLASSMORPHIC INTERACTIVE DASHBOARD GRID
        # -------------------------------------------------------------
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(16)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        # Card 1: Junk Files / Temporary Cleanup
        self.junk_card = GlassCard(
            title=self.tr("Fișiere Temporare", "Junk Files"),
            category=self.tr("Curățare", "Cleanup"),
            big_stat=self.tr("Calcul...", "Scanning..."),
            stat_sub=self.tr("Junk Files • Cache • Temp", "Junk Files • Cache • Temp"),
            status_tag=self.tr("● Pregătit pentru curățare", "● Ready to clean"),
            accent_color=ACCENT_BLUE_LIGHT,
            icon_symbol="◈",
            action_hint=self.tr("Curăță ➔", "Clean ➔"),
        )
        self.junk_card.set_dark_mode(self.dark_mode)
        self.junk_card.clicked.connect(self.trigger_junk_cleanup)
        grid.addWidget(self.junk_card, 0, 0)

        # Card 2: RAM Optimization
        ram_stat_str = f"{ram_pct}%"
        ram_sub_str = self.tr(f"{used_ram:.1f} GB folosiți din {total_ram:.1f} GB", f"{used_ram:.1f} GB used of {total_ram:.1f} GB")
        ram_tag = self.tr("● Stare normală", "● Optimal") if ram_pct < 80 else self.tr("● Încărcare mare", "● High load")
        self.ram_card = GlassCard(
            title=self.tr("Optimizare RAM", "RAM Optimization"),
            category=self.tr("Performanță", "Performance"),
            big_stat=ram_stat_str,
            stat_sub=ram_sub_str,
            status_tag=ram_tag,
            accent_color=ACCENT_CYAN,
            icon_symbol="⚡",
            action_hint=self.tr("Optimizează ➔", "Optimize ➔"),
        )
        self.ram_card.set_dark_mode(self.dark_mode)
        self.ram_card.clicked.connect(self.clean_ram)
        grid.addWidget(self.ram_card, 0, 1)

        # Card 3: Startup Management
        startup_stat = "—"
        startup_sub = self.tr("Aplicații active la pornire", "Active autorun apps")
        self.startup_card = GlassCard(
            title=self.tr("Programe Startup", "Startup Programs"),
            category=self.tr("Boot", "Boot"),
            big_stat=startup_stat,
            stat_sub=startup_sub,
            status_tag=self.tr("● Gestionează autorun", "● Manage autorun"),
            accent_color=ACCENT_BLUE,
            icon_symbol="▷",
            action_hint=self.tr("Deschide ➔", "Open ➔"),
        )
        self.startup_card.set_dark_mode(self.dark_mode)
        self.startup_card.clicked.connect(self.open_startup)
        grid.addWidget(self.startup_card, 1, 0)
        startup_card = self.startup_card

        def load_startup_summary() -> tuple[int, int]:
            startup_items = get_startup_entries()
            return sum(1 for item in startup_items if item.get("enabled")), len(startup_items)

        def update_startup_summary(result: object) -> None:
            if (
                home_page_generation != self._home_page_generation
                or "Home" not in self._page_cache
            ):
                return
            if not isinstance(result, tuple) or len(result) != 2:
                self.statusBar().showMessage(
                    self.tr("Nu s-a putut actualiza numărul aplicațiilor Startup.", "Could not update the startup app count."),
                    8000,
                )
                return
            enabled_count, total_count = result
            startup_card.update_data(big_stat=f"{int(enabled_count)} / {int(total_count)}")

        self.run_background_task(load_startup_summary, update_startup_summary, silent=True)

        # Card 4: WinGet Software Hub
        self.apps_card = GlassCard(
            title=self.tr("Aplicații WinGet", "WinGet Apps"),
            category=self.tr("Software", "Software"),
            big_stat="79+",
            stat_sub=self.tr("Browsere • Jocuri • Dev • Utilitare", "Browsers • Gaming • Dev • Tools"),
            status_tag=self.tr("● 7 categorii esențiale", "● 7 essential categories"),
            accent_color=ACCENT_GREEN,
            icon_symbol="vector:Winget",
            action_hint=self.tr("Explorează ➔", "Explore ➔"),
        )
        self.apps_card.set_dark_mode(self.dark_mode)
        self.apps_card.clicked.connect(lambda: self.show_page("Winget"))
        grid.addWidget(self.apps_card, 1, 1)

        self.latency_card = GlassCard(
            title=self.tr("Scor rapid / Latencymeter", "Quick System Score / Latencymeter"),
            category=self.tr("Benchmark • 5 secunde", "Benchmark • 5 seconds"),
            big_stat="—",
            stat_sub=self.tr("CPU • RAM • Disk Read/Write", "CPU • RAM • Disk Read/Write"),
            status_tag=self.tr("● Rulează Înainte", "● Run Before"),
            accent_color=ACCENT_ORANGE,
            icon_symbol="⌁",
            action_hint=self.tr("Testează ➔", "Test ➔"),
        )
        self.latency_card.set_dark_mode(self.dark_mode)
        self.latency_card.clicked.connect(self.run_latency_benchmark)

        self.latency_progress = QProgressBar()
        self.latency_progress.setRange(0, 100)
        self.latency_progress.setValue(0)
        self.latency_progress.setTextVisible(False)
        self.latency_progress.setFixedHeight(6)
        self.latency_progress.setStyleSheet("""
            QProgressBar {
                background: rgba(148, 163, 184, 0.14);
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #f59e0b, stop:0.55 #fb923c, stop:1 #10b981);
                border-radius: 3px;
            }
        """)
        self.latency_card._layout.insertWidget(4, self.latency_progress)

        latency_metrics = QHBoxLayout()
        latency_metrics.setSpacing(8)
        self.latency_cpu_label = QLabel(self.tr("CPU —", "CPU —"), objectName="cardBigStatSub")
        self.latency_ram_label = QLabel(self.tr("RAM —", "RAM —"), objectName="cardBigStatSub")
        self.latency_disk_label = QLabel(self.tr("DISK —", "DISK —"), objectName="cardBigStatSub")
        for metric_label in (self.latency_cpu_label, self.latency_ram_label, self.latency_disk_label):
            metric_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            metric_label.setMinimumHeight(28)
            metric_label.setStyleSheet(
                "border-radius: 8px; padding: 5px 8px; "
                "background: rgba(148, 163, 184, 0.09); "
                "border: 1px solid rgba(148, 163, 184, 0.16);"
            )
            latency_metrics.addWidget(metric_label, 1)
        self.latency_card._layout.insertLayout(5, latency_metrics)
        self.latency_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grid.addWidget(self.latency_card, 2, 0)

        self.temp_load_card = GlassCard(
            title=self.tr("CPU / GPU — TEMP & LOAD", "CPU / GPU — TEMP & LOAD"),
            category=self.tr("Live", "Live"),
            big_stat=self.tr("CPU —", "CPU —"),
            stat_sub=self.tr("Se măsoară...", "Measuring..."),
            status_tag=self.tr("● Live", "● Live"),
            accent_color=ACCENT_ORANGE,
            icon_symbol="🌡",
            action_hint=self.tr("Detalii ➔", "Details ➔"),
        )
        self.temp_load_card.set_dark_mode(self.dark_mode)
        self.temp_load_card.clicked.connect(lambda: self.show_page("Hardware"))
        grid.addWidget(self.temp_load_card, 2, 1)
        old_temp_timer = getattr(self, "_temp_load_timer", None)
        if old_temp_timer is not None:
            old_temp_timer.stop()
            old_temp_timer.deleteLater()
        self._temp_load_timer = QTimer(self)
        self._temp_load_timer.setInterval(2000)
        self._temp_load_timer.timeout.connect(self.refresh_temp_load)
        self._temp_load_timer.start()
        self.refresh_temp_load()

        self.disk_health_card = self._build_disk_health_card()
        grid.addWidget(self.disk_health_card, 3, 0, 1, 2)

        layout.addLayout(grid)
        self.refresh_disk_health()

        # Trigger background estimate of temp files to populate junk card
        self.estimate_temp_files_dashboard()

        # -------------------------------------------------------------
        # 3. SYSTEM SPECIFICATIONS & HARDWARE DETAILS CARD
        # -------------------------------------------------------------
        specs = QFrame(objectName="glassCard")
        specs_layout = QVBoxLayout(specs)
        specs_layout.setContentsMargins(18, 16, 18, 16)
        specs_layout.setSpacing(10)

        specs_header = QHBoxLayout()
        specs_title = QLabel(self.tr("SPECIFICAȚII HARDWARE & SISTEM", "SYSTEM SPECIFICATIONS & HARDWARE"))
        specs_title.setObjectName("cardTitle")
        specs_header.addWidget(specs_title)
        specs_header.addStretch()
        specs_layout.addLayout(specs_header)

        if self._home_detailed_cache is None:
            self._home_detailed_cache = (
                {},
                {
                    "available": False,
                    "message": self.tr("Se colectează informațiile despre baterie...", "Collecting battery information..."),
                },
            )
        if not self._home_specs_pending and not self._home_detailed_cache[0]:
            self._home_specs_pending = True
            self.run_background_task(get_system_specs, self._home_specs_loaded, silent=True)
        if not self._home_battery_pending:
            battery = self._home_detailed_cache[1]
            if not battery.get("available") and "message" in battery:
                self._home_battery_pending = True
                self.run_background_task(get_battery_status, self._home_battery_loaded, silent=True)

        detailed, battery = self._home_detailed_cache
        cpu = detailed.get("cpu") or {}
        os_info = detailed.get("os") or {}
        board = detailed.get("board") or {}
        bios_info = detailed.get("bios") or {}
        system_info = detailed.get("system") or {}
        cpu_name = cpu.get("Name") or platform.processor() or platform.machine()
        windows_caption = os_info.get("Caption") or f"Windows {platform.win32_ver()[0] or platform.release()}"
        build_number = os_info.get("BuildNumber") or platform.version()

        specs_data = (
            ("cpu", self.tr("Procesor", "Processor"), f"{cpu_name} — {cpu.get('NumberOfCores', '?')} nuclee / {cpu.get('NumberOfLogicalProcessors', os.cpu_count() or '?')} fire"),
            ("clock", self.tr("Frecvență", "Clock"), f"{(cpu.get('CurrentClockSpeed') or 0) / 1000:.2f} GHz (max {(cpu.get('MaxClockSpeed') or 0) / 1000:.2f} GHz)"),
            ("ram", self.tr("RAM", "RAM"), f"{total_ram:.1f} GB — {len(detailed.get('memory') or [])} module"),
            ("windows", self.tr("Windows", "Windows"), f"{windows_caption} (build {build_number})"),
            ("arch", self.tr("Arhitectură", "Architecture"), str(os_info.get("OSArchitecture") or platform.machine())),
            ("board", self.tr("Placă de bază", "Motherboard"), f"{board.get('Manufacturer', '?')} {board.get('Product', '')}".strip()),
            ("bios", self.tr("BIOS", "BIOS"), f"{bios_info.get('Manufacturer', '?')} {bios_info.get('SMBIOSBIOSVersion', '')}".strip()),
            ("system", self.tr("Sistem", "System"), f"{system_info.get('Manufacturer', '?')} {system_info.get('Model', '')}".strip()),
            ("boot", self.tr("Ultimul boot", "Last boot"), str(os_info.get("LastBootUpTime") or "n/a")),
            ("install", self.tr("Instalat la", "Installed on"), str(os_info.get("InstallDate") or "n/a")),
        )
        spec_grid = QGridLayout()
        spec_grid.setHorizontalSpacing(24)
        spec_grid.setVerticalSpacing(8)
        self._specs_val_labels = {}
        for index, (key, label, value) in enumerate(specs_data):
            row = index // 2
            col = (index % 2) * 2
            spec_grid.addWidget(QLabel(label, objectName="mutedLabel"), row, col)
            val_lbl = QLabel(value, objectName="specValue")
            val_lbl.setWordWrap(True)
            self._specs_val_labels[key] = val_lbl
            spec_grid.addWidget(val_lbl, row, col + 1)
        specs_layout.addLayout(spec_grid)

        # GPU info if present
        gpu_list = detailed.get("gpu") or []
        if gpu_list:
            specs_layout.addSpacing(8)
            gpu_title = QLabel(self.tr("PLACĂ GRAFICĂ", "GRAPHICS"))
            gpu_title.setObjectName("cardCategory")
            specs_layout.addWidget(gpu_title)
            gpu_grid = QGridLayout()
            gpu_grid.setHorizontalSpacing(20)
            gpu_grid.setVerticalSpacing(4)
            for index, gpu in enumerate(gpu_list):
                w = gpu.get("CurrentHorizontalResolution")
                h = gpu.get("CurrentVerticalResolution")
                res = f"{w}x{h}" if w and h else "n/a"
                gpu_grid.addWidget(QLabel(str(gpu.get("Name") or "n/a"), objectName="specValue"), index, 0)
                gpu_grid.addWidget(QLabel(f"Driver: {gpu.get('DriverVersion') or 'n/a'}", objectName="mutedLabel"), index, 1)
                gpu_grid.addWidget(QLabel(f"Rezoluție: {res}", objectName="specValue"), index, 2)
            specs_layout.addLayout(gpu_grid)

        layout.addWidget(specs)

        # Detailed Battery Wear card
        self._battery_card = self._build_battery_card(battery)
        layout.addWidget(self._battery_card)

        scroll.setWidget(container)
        return scroll

    def estimate_temp_files_dashboard(self) -> None:
        """Estimate temporary files in the background without freezing the UI or tearing down widgets."""
        if (
            self._background_task_running
            or self._junk_estimate_running
            or self._junk_cleanup_running
        ):
            return
        self._junk_estimate_running = True
        self._junk_estimate_generation += 1
        generation = self._junk_estimate_generation

        def task():
            return estimate_temp_cleanup()

        def on_done(estimate):
            self._junk_estimate_running = False
            if generation != self._junk_estimate_generation:
                if (
                    not self._junk_cleanup_running
                    and getattr(self, "current_page", "") == "Home"
                ):
                    QTimer.singleShot(0, self.estimate_temp_files_dashboard)
                return
            if self._junk_cleanup_running or getattr(self, "current_page", "") != "Home":
                return
            self._junk_size_bytes = estimate.bytes_total
            self._junk_file_count = estimate.file_count
            self.junk_card.update_data(
                big_stat=format_byte_size(estimate.bytes_total),
                stat_sub=self.tr(
                    f"{estimate.file_count} fișiere temporare",
                    f"{estimate.file_count} temporary files",
                ),
                status_tag=self.tr("● Curățare recomandată", "● Cleanup recommended")
                if estimate.bytes_total > 500 * 1024 * 1024
                else self.tr("● Curat", "● Clean"),
            )

        def on_failed(_error: str) -> None:
            self._junk_estimate_running = False
            if (
                generation != self._junk_estimate_generation
                and not self._junk_cleanup_running
                and getattr(self, "current_page", "") == "Home"
            ):
                QTimer.singleShot(0, self.estimate_temp_files_dashboard)

        if not self.run_background_task(
            task,
            on_done,
            silent=True,
            on_failed=on_failed,
        ):
            self._junk_estimate_running = False

    def trigger_junk_cleanup(self) -> None:
        """Execute Junk / Temp file cleanup directly without popup dialogs."""
        if self._junk_cleanup_running:
            return

        self._junk_cleanup_running = True
        self._junk_estimate_generation += 1
        formatted = format_byte_size(self._junk_size_bytes) if self._junk_size_bytes else self.tr("fișierele temporare", "temporary files")
        self.statusBar().showMessage(self.tr(f"Curățarea fișierelor temporare ({formatted}) este în curs...", f"Cleaning temporary files ({formatted}) in progress..."), 5000)
        if hasattr(self, "junk_card"):
            self.junk_card.update_data(
                big_stat=self.tr("Curățare...", "Cleaning..."),
                status_tag=self.tr("● În curs de curățare...", "● Cleaning in progress..."),
            )

        def restore_card(status_tag: str) -> None:
            if hasattr(self, "junk_card"):
                self.junk_card.update_data(
                    big_stat=format_byte_size(self._junk_size_bytes),
                    stat_sub=self.tr(
                        f"{self._junk_file_count} fișiere temporare",
                        f"{self._junk_file_count} temporary files",
                    ),
                    status_tag=status_tag,
                )

        def on_cleanup_failed(error: str) -> None:
            self._junk_cleanup_running = False
            restore_card(self.tr("● Curățarea a eșuat", "● Cleanup failed"))
            self.statusBar().showMessage(
                self.tr(
                    f"Curățarea fișierelor temporare a eșuat: {error}",
                    f"Temporary file cleanup failed: {error}",
                ),
                10000,
            )

        def on_cleanup_done(res: object) -> None:
            self._junk_cleanup_running = False
            if not isinstance(res, TempCleanupResult):
                on_cleanup_failed(
                    self.tr("Rezultat invalid.", "Invalid cleanup result.")
                )
                return

            deleted_cnt = res.deleted_files
            deleted_bytes = res.deleted_bytes
            self._junk_size_bytes = 0
            self._junk_file_count = 0
            if res.skipped:
                stat_sub = self.tr(
                    f"{deleted_cnt} eliminate • {res.skipped} omise (în uz sau inaccesibile)",
                    f"{deleted_cnt} removed • {res.skipped} skipped (in use or inaccessible)",
                )
                status_tag = self.tr("● Curățare parțială", "● Partially cleaned")
            elif deleted_cnt:
                stat_sub = self.tr(
                    f"{deleted_cnt} fișiere eliminate",
                    f"{deleted_cnt} files removed",
                )
                status_tag = self.tr("● Curățat", "● Cleaned")
            else:
                stat_sub = self.tr(
                    "Nu au fost găsite fișiere temporare",
                    "No temporary files found",
                )
                status_tag = self.tr("● Curat", "● Clean")
            if hasattr(self, "junk_card"):
                self.junk_card.update_data(
                    big_stat=format_byte_size(deleted_bytes),
                    stat_sub=stat_sub,
                    status_tag=status_tag,
                )
            if res.skipped:
                message = self.tr(
                    f"Curățare parțială: {deleted_cnt} fișiere șterse, {res.skipped} omise.",
                    f"Partial cleanup: {deleted_cnt} files deleted, {res.skipped} skipped.",
                )
            elif deleted_cnt:
                message = self.tr(
                    f"Curățare finalizată: {deleted_cnt} fișiere șterse ({format_byte_size(deleted_bytes)} eliberați).",
                    f"Cleanup complete: {deleted_cnt} files deleted ({format_byte_size(deleted_bytes)} freed).",
                )
            else:
                message = self.tr(
                    "Nu au fost găsite fișiere temporare de șters.",
                    "No temporary files were found to delete.",
                )
            self.statusBar().showMessage(message, 8000)
            QTimer.singleShot(1000, self.estimate_temp_files_dashboard)

        started = self.run_background_task(
            purge_temp_files,
            on_cleanup_done,
            on_failed=on_cleanup_failed,
        )
        if not started:
            self._junk_cleanup_running = False
            restore_card(self.tr("● Pregătit pentru curățare", "● Ready to clean"))

    def _home_specs_loaded(self, payload: object) -> None:
        """Store hardware details without waiting for the battery query."""
        self._home_specs_pending = False
        detailed = payload if isinstance(payload, dict) else {}
        _, battery = getattr(self, "_home_detailed_cache", ({}, {"available": False}))
        self._home_detailed_cache = (detailed, battery)
        if getattr(self, "current_page", "") == "Home":
            self._update_home_specs_in_place()

    def _home_battery_loaded(self, payload: object) -> None:
        """Render the latest battery data and continue polling while a battery is available."""
        self._home_battery_pending = False
        battery = payload if isinstance(payload, dict) else {"available": False}
        detailed, previous_battery = getattr(self, "_home_detailed_cache", ({}, {"available": False}))
        self._home_detailed_cache = (detailed, battery)
        if battery.get("available"):
            self._home_battery_refresh_timer.start()
        else:
            self._home_battery_refresh_timer.stop()
        if battery != previous_battery and getattr(self, "current_page", "") == "Home":
            self._update_home_battery_in_place()

    def _refresh_home_battery_status(self) -> None:
        if self._home_battery_pending:
            return
        self._home_battery_pending = True
        if not self.run_background_task(
            get_battery_status,
            self._home_battery_loaded,
            silent=True,
        ):
            self._home_battery_pending = False

    def _update_home_battery_in_place(self) -> None:
        old_card = getattr(self, "_battery_card", None)
        if old_card is None:
            return
        parent = old_card.parentWidget()
        layout = parent.layout() if parent is not None else None
        if layout is None:
            return
        index = layout.indexOf(old_card)
        if index < 0:
            return
        _, battery = getattr(self, "_home_detailed_cache", ({}, {"available": False}))
        new_card = self._build_battery_card(battery)
        layout.insertWidget(index, new_card)
        layout.removeWidget(old_card)
        old_card.deleteLater()
        self._battery_card = new_card

    def _update_home_specs_in_place(self) -> None:
        if not hasattr(self, "_specs_val_labels") or not self._specs_val_labels:
            return
        detailed, battery = getattr(self, "_home_detailed_cache", ({}, {}))
        if not detailed:
            return
        try:
            cpu = detailed.get("cpu") or {}
            os_info = detailed.get("os") or {}
            board = detailed.get("board") or {}
            bios_info = detailed.get("bios") or {}
            system_info = detailed.get("system") or {}
            cpu_name = cpu.get("Name") or platform.processor() or platform.machine()
            windows_caption = os_info.get("Caption") or f"Windows {platform.win32_ver()[0] or platform.release()}"
            build_number = os_info.get("BuildNumber") or platform.version()

            fresh = {
                "cpu": f"{cpu_name} — {cpu.get('NumberOfCores', '?')} nuclee / {cpu.get('NumberOfLogicalProcessors', os.cpu_count() or '?')} fire",
                "clock": f"{(cpu.get('CurrentClockSpeed') or 0) / 1000:.2f} GHz (max {(cpu.get('MaxClockSpeed') or 0) / 1000:.2f} GHz)",
                "windows": f"{windows_caption} (build {build_number})",
                "arch": str(os_info.get("OSArchitecture") or platform.machine()),
                "board": f"{board.get('Manufacturer', '?')} {board.get('Product', '')}".strip(),
                "bios": f"{bios_info.get('Manufacturer', '?')} {bios_info.get('SMBIOSBIOSVersion', '')}".strip(),
                "system": f"{system_info.get('Manufacturer', '?')} {system_info.get('Model', '')}".strip(),
                "boot": str(os_info.get("LastBootUpTime") or "n/a"),
                "install": str(os_info.get("InstallDate") or "n/a"),
            }
            for k, val in fresh.items():
                lbl = self._specs_val_labels.get(k)
                if lbl:
                    try:
                        lbl.setText(val)
                    except RuntimeError:
                        pass
        except Exception:
            pass

    def _build_battery_card(self, battery: dict) -> QFrame:
        """Build the detailed battery wear card shown on the Home page."""
        card = self.card(); card_layout = QVBoxLayout(card)
        card_layout.addWidget(QLabel(self.tr("BATERIE — UZURĂ DETALIATĂ", "BATTERY — DETAILED WEAR"), objectName="cardTitle"))
        if not battery.get("available"):
            message = battery.get("message") or self.tr("Nu a fost detectată nicio baterie pe acest sistem.", "No battery was detected on this system.")
            note = QLabel(message, objectName="muted"); note.setWordWrap(True)
            card_layout.addWidget(note)
            return card
        b = battery.get("battery") or {}
        static = battery.get("static") or {}
        full_info = battery.get("full") or {}
        rate = battery.get("rate") or {}
        design = static.get("DesignedCapacity") or b.get("DesignCapacity") or 0
        full = full_info.get("FullChargedCapacity") or 0
        charge_pct = b.get("EstimatedChargeRemaining") or 0
        voltage = (b.get("DesignVoltage") or 0) / 1000.0
        runtime = b.get("EstimatedRunTime") or 0
        runtime_text = self.tr("n/a (conectat la priză)", "n/a (plugged in)") if runtime >= 71582788 else self.tr(f"{runtime} minute", f"{runtime} minutes")
        status_map = {
            1: self.tr("Descărcare", "Discharging"),
            2: self.tr("La priză / încărcare", "On AC / charging"),
            3: self.tr("Rezervă critică", "Critical reserve"),
            4: self.tr("Parțial descărcată", "Partially discharged"),
            5: self.tr("Rezervă", "Reserve"),
            10: self.tr("Ținută în rezervă", "On standby"),
            11: self.tr("Iniciată", "Initialized"),
        }
        status_text = status_map.get(b.get("BatteryStatus"), str(b.get("BatteryStatus") or "n/a"))
        health_pct = min(100.0, max(0.0, full / design * 100)) if design and full else None
        wear_pct = 100.0 - health_pct if health_pct is not None else None
        if health_pct is None:
            health_text = "n/a"
        else:
            health_text = f"{health_pct:.1f}%"
        if wear_pct is None:
            wear_text = "n/a"
        elif wear_pct < 10:
            wear_text = f"{wear_pct:.1f}% — " + self.tr("stare excelentă", "excellent condition")
        elif wear_pct < 25:
            wear_text = f"{wear_pct:.1f}% — " + self.tr("stare bună", "good condition")
        else:
            wear_text = f"{wear_pct:.1f}% — " + self.tr("uzură avansată, capacitatea reală este redusă", "significant wear, real capacity is reduced")
        rows = (
            (self.tr("Model", "Model"), str(b.get("Name") or "n/a")),
            (self.tr("ID dispozitiv", "Device ID"), str(b.get("DeviceID") or "n/a")),
            (self.tr("Capacitate proiectată", "Design capacity"), f"{design} mWh" if design else "n/a"),
            (self.tr("Capacitate la încărcare completă", "Full-charge capacity"), f"{full} mWh" if full else "n/a"),
            (self.tr("Viață baterie", "Battery health"), health_text),
            (self.tr("Uzură", "Wear"), wear_text),
            (self.tr("Nivel încărcare actual", "Current charge"), f"{charge_pct}%"),
            (self.tr("Tensiune proiectată", "Design voltage"), f"{voltage:.2f} V" if voltage else "n/a"),
            (self.tr("Timp estimat rămas", "Estimated runtime"), runtime_text),
            (self.tr("Stare", "Status"), status_text),
            (self.tr("Se încarcă acum", "Charging now"), self.tr("Da", "Yes") if rate.get("Charging") else self.tr("Nu", "No")),
            (self.tr("Se descarcă acum", "Discharging now"), self.tr("Da", "Yes") if rate.get("Discharging") else self.tr("Nu", "No")),
            (self.tr("Conectat la priză", "Plugged in"), self.tr("Da", "Yes") if rate.get("PowerOnline") else self.tr("Nu", "No")),
            (self.tr("Rată de încărcare", "Charge rate"), f"{rate.get('ChargeRate') or 0} mW"),
            (self.tr("Rată de descărcare", "Discharge rate"), f"{rate.get('DischargeRate') or 0} mW"),
        )
        grid = QGridLayout(); grid.setHorizontalSpacing(24); grid.setVerticalSpacing(6)
        for index, (label, value) in enumerate(rows):
            row = index // 2; column = (index % 2) * 2
            grid.addWidget(QLabel(label, objectName="mutedLabel"), row, column)
            grid.addWidget(QLabel(value, objectName="specValue"), row, column + 1)
        card_layout.addLayout(grid)
        if wear_pct is not None:
            wear_bar = QProgressBar(); wear_bar.setRange(0, 100); wear_bar.setValue(round(health_pct)); wear_bar.setTextVisible(True)
            wear_bar.setFormat(self.tr("Viață baterie: %p%", "Battery health: %p%"))
            card_layout.addSpacing(12)
            card_layout.addWidget(wear_bar)
            if wear_pct >= 25:
                advice = self.tr(
                    "Recomandare: capacitatea reală a scăzut sub 75%. Ai în vedere înlocuirea bateriei, evită descărcarea completă și nu lăsa laptopul la priză permanent la 100%.",
                    "Recommendation: real capacity dropped below 75%. Consider replacing the battery, avoid full discharges and don't keep the laptop plugged at 100% permanently.",
                )
            elif wear_pct >= 10:
                advice = self.tr(
                    "Recomandare: uzură moderată. Evită temperaturile mari și descărcările profunde pentru a încetini degradarea.",
                    "Recommendation: moderate wear. Avoid high temperatures and deep discharges to slow degradation.",
                )
            else:
                advice = self.tr(
                    "Recomandare: bateria este în stare foarte bună. Menține nivelul de încărcare între 20% și 80% când e posibil.",
                    "Recommendation: battery is in excellent condition. Keep charge between 20% and 80% when possible.",
                )
            advice_label = QLabel(advice, objectName="muted"); advice_label.setWordWrap(True)
            card_layout.addSpacing(8)
            card_layout.addWidget(advice_label)
        return card

    def refresh_temp_load(self) -> None:
        if self.current_page != "Home":
            return
        card = getattr(self, "temp_load_card", None)
        if card is None:
            return
        try:
            import psutil

            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            cpu_temp = None
            try:
                temps = psutil.sensors_temperatures()
                for key in ("coretemp", "cpu_thermal", "acpitz", "k10temp"):
                    if key in temps and temps[key]:
                        cpu_temp = round(temps[key][0].current)
                        break
                if cpu_temp is None and temps:
                    first = next(iter(temps.values()))
                    if first:
                        cpu_temp = round(first[0].current)
            except Exception:
                cpu_temp = None
        except Exception:
            return
        temp_txt = self.tr(f"{cpu_temp}°C", f"{cpu_temp}°C") if cpu_temp is not None else self.tr("temp n/a", "temp n/a")
        card.update_data(
            big_stat=self.tr(f"CPU {cpu:.0f}%", f"CPU {cpu:.0f}%"),
            stat_sub=self.tr(f"RAM {ram:.0f}%  •  {temp_txt}", f"RAM {ram:.0f}%  •  {temp_txt}"),
            status_tag=self.tr("● Live", "● Live"),
        )

    def _build_disk_health_card(self) -> QFrame:
        card = QFrame(objectName="glassCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card_layout = QVBoxLayout(card)
        header = QHBoxLayout()
        title = QLabel(
            self.tr("DISC — SĂNĂTATE & UZURĂ (SMART)", "DISK — HEALTH & WEAR (SMART)"),
            objectName="cardTitle",
        )
        header.addWidget(title)
        header.addStretch()
        self._disk_refresh_btn = QPushButton(self.tr("Reîmprospătează", "Refresh"), objectName="headerBtn")
        self._disk_refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._disk_refresh_btn.clicked.connect(self.refresh_disk_health)
        header.addWidget(self._disk_refresh_btn)
        card_layout.addLayout(header)
        self._disk_content = QVBoxLayout()
        self._disk_content.setSpacing(10)
        card_layout.addLayout(self._disk_content)
        self._disk_content.addWidget(
            QLabel(self.tr("Se verifică discurile...", "Checking disks..."), objectName="muted")
        )
        return card

    def _clear_disk_content(self) -> None:
        layout = getattr(self, "_disk_content", None)
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def refresh_disk_health(self) -> None:
        if not hasattr(self, "_disk_content"):
            return
        self._clear_disk_content()
        self._disk_content.addWidget(
            QLabel(self.tr("Se verifică discurile...", "Checking disks..."), objectName="muted")
        )

        def on_done(result: object) -> None:
            self._clear_disk_content()
            if not isinstance(result, dict) or not result.get("available"):
                message = self.tr(
                    "Nu s-au putut citi datele SMART pentru discuri.",
                    "Could not read SMART data for disks.",
                )
                if isinstance(result, dict) and result.get("message"):
                    message = str(result["message"])
                note = QLabel(message, objectName="muted")
                note.setWordWrap(True)
                self._disk_content.addWidget(note)
                return
            for disk in result.get("disks") or []:
                self._disk_content.addWidget(self._build_disk_row(disk))

        self.run_background_task(get_disk_health, on_done, silent=True)

    def _build_disk_row(self, disk: dict) -> QFrame:
        row = QFrame()
        row.setStyleSheet(
            "QFrame { background: rgba(148, 163, 184, 0.07);"
            " border: 2px solid rgba(148, 163, 184, 0.22); border-radius: 10px; }"
        )
        layout = QVBoxLayout(row)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        health = str(disk.get("health") or "Unknown").lower()
        if health in {"healthy", "ok"}:
            health_text = self.tr("Sănătos", "Healthy")
            health_color = "#10b981"
        elif health in {"warning", "unhealthy"}:
            health_text = self.tr("Atenție", "Warning")
            health_color = "#f59e0b"
        else:
            health_text = str(disk.get("health") or "N/A")
            health_color = "#94a3b8"

        top = QHBoxLayout()
        name = QLabel(str(disk.get("name") or "Disk"), objectName="specValue")
        name.setStyleSheet("font-weight: 700; font-size: 10.5pt;")
        top.addWidget(name, 1)
        badge = QLabel(f"● {health_text}")
        badge.setStyleSheet(f"color: {health_color}; font-weight: 700; font-size: 9pt;")
        top.addWidget(badge)
        layout.addLayout(top)

        meta_bits = []
        if disk.get("media"):
            meta_bits.append(str(disk["media"]))
        if disk.get("bus"):
            meta_bits.append(str(disk["bus"]))
        if disk.get("size"):
            meta_bits.append(self.tr(f"{disk['size']} GB", f"{disk['size']} GB"))
        if meta_bits:
            meta = QLabel(" • ".join(meta_bits), objectName="muted")
            meta.setStyleSheet("font-size: 8.5pt;")
            layout.addWidget(meta)

        wear_raw = str(disk.get("wear") or "").strip()
        wear_val = None
        if wear_raw:
            try:
                parsed = float(wear_raw)
            except ValueError:
                parsed = None
            if parsed is not None and 0.0 < parsed < 100.0:
                wear_val = parsed
        if wear_val is not None:
            life = 100.0 - wear_val
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(round(life))
            bar.setTextVisible(True)
            bar.setFormat(
                self.tr(
                    "Viață {0}%  •  Uzură {1}%".format(int(round(life)), int(round(wear_val))),
                    "{0}% life  •  {1}% wear".format(int(round(life)), int(round(wear_val))),
                )
            )
            bar.setStyleSheet(
                "QProgressBar { background: rgba(148,163,184,0.16); border:none;"
                " border-radius:4px; height:14px; font-size:8pt; }"
                "QProgressBar::chunk { border-radius:4px; background: qlineargradient("
                "x1:0,y1:0,x2:1,y2:0, stop:0 #10b981, stop:0.6 #22d3ee, stop:1 #f59e0b); }"
            )
            layout.addWidget(bar)
        else:
            note = QLabel(
                self.tr("Uzură: indisponibilă (SMART nu expune uzura)", "Wear: unavailable (SMART does not expose wear)"),
                objectName="muted",
            )
            note.setStyleSheet("font-size: 8.5pt;")
            layout.addWidget(note)

        details = []
        if wear_val is not None:
            details.append(
                self.tr(f"Sănătate {int(round(100.0 - wear_val))}%", f"Health {int(round(100.0 - wear_val))}%")
            )
        else:
            details.append(self.tr(f"Sănătate: {health_text}", f"Health: {health_text}"))
        if disk.get("temp"):
            temp_txt = self.tr(f"Temp {disk['temp']}°C", f"Temp {disk['temp']}°C")
            if disk.get("temp_max"):
                temp_txt += self.tr(f" (max {disk['temp_max']}°C)", f" (max {disk['temp_max']}°C)")
            details.append(temp_txt)
        if disk.get("hours"):
            details.append(self.tr(f"{disk['hours']} h pornit", f"{disk['hours']} h on"))
        if disk.get("read_errors") or disk.get("write_errors"):
            details.append(
                self.tr(
                    f"Erori R/W {disk.get('read_errors') or 0}/{disk.get('write_errors') or 0}",
                    f"R/W errors {disk.get('read_errors') or 0}/{disk.get('write_errors') or 0}",
                )
            )
        if details:
            detail_lbl = QLabel(" • ".join(details), objectName="muted")
            detail_lbl.setStyleSheet("font-size: 8.5pt;")
            layout.addWidget(detail_lbl)
        return row

    def page_optimization(self) -> QWidget:
        page, layout = self.page_shell(self.tr("Optimizare", "Optimization"), self.tr("Alege un profil și activează doar setările de care ai nevoie.", "Choose a profile and enable only the settings you need."))
        columns = QHBoxLayout()
        profiles = self.card(); profile_layout = QVBoxLayout(profiles)
        profiles.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        profiles.setMinimumHeight(0)
        profile_layout.addWidget(QLabel(self.tr("PROFIL DE PERFORMANȚĂ", "PERFORMANCE PROFILE"), objectName="cardTitle"))
        names = {"low_end": ("PC cu resurse reduse", "Low-end PC"), "gaming": ("PC pentru jocuri", "Gaming PC"), "office": ("PC de birou", "Office PC"), "custom": ("Personalizat", "Custom")}
        icons = {"low_end": "🔋", "gaming": "🎮", "office": "💼", "custom": "🎛️"}
        self.opt_profile_buttons = {}
        for key in self.profile_data:
            btn_text = f"{icons.get(key, '✦')}  {self.tr(*names[key])}"
            button = QPushButton(btn_text, objectName="profileBtn")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, value=key: self.select_profile(value))
            profile_layout.addWidget(button)
            self.opt_profile_buttons[key] = button
        apply_button = QPushButton("✦  " + self.tr("Aplică selecția", "Apply selection"), objectName="primary")
        self.style_primary(apply_button)
        apply_button.clicked.connect(self.run_selected)
        profile_layout.addStretch()
        profile_layout.addWidget(apply_button)
        self.opt_apply_button = apply_button
        revert_button = QPushButton("⟲  " + self.tr("Restaurează setările", "Revert optimizations"), objectName="softCardBtn")
        revert_button.clicked.connect(self.confirm_revert)
        profile_layout.addWidget(revert_button)
        history_button = QPushButton(
            "◷  " + self.tr("Jurnal optimizări", "Optimization history"),
            objectName="softCardBtn",
        )
        history_button.clicked.connect(self.open_optimization_history)
        profile_layout.addWidget(history_button)
        columns.addWidget(profiles, 1)

        actions = self.card(); actions_layout = QVBoxLayout(actions)
        actions.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        actions.setMinimumHeight(0)
        actions_layout.addWidget(QLabel(self.tr("SETĂRI DISPONIBILE", "AVAILABLE SETTINGS"), objectName="cardTitle"))
        self.selected_label = QLabel(objectName="muted"); actions_layout.addWidget(self.selected_label)
        self.validation_label = QLabel(objectName="muted")
        self.validation_label.setWordWrap(True)
        actions_layout.addWidget(self.validation_label)
        scroll = SmoothScrollArea(); scroll.setWidgetResizable(True)
        self.action_container = QFrame(objectName="glassCard")
        self.action_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.action_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.action_layout = QVBoxLayout(self.action_container)
        self.action_layout.setContentsMargins(14, 14, 14, 14)
        self.action_layout.setSpacing(8)
        scroll.setWidget(self.action_container); actions_layout.addWidget(scroll, 1); columns.addWidget(actions, 2)
        layout.addLayout(columns, 1); self.select_profile(self.profile)
        return page

    def select_profile(self, name: str) -> None:
        previous_profile = self.profile
        if self._profile_transition_animations:
            _stop_profile_card_animations(self._profile_transition_animations)
        self.profile = name
        self.settings.setValue("profile", self.profile)
        if hasattr(self, "opt_profile_buttons"):
            for key, btn in self.opt_profile_buttons.items():
                btn.setProperty("selected", key == name)
                btn.style().unpolish(btn)
                btn.style().polish(btn)
        if not hasattr(self, "action_layout"):
            return
        while self.action_layout.count():
            item = self.action_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self.action_checks.clear()
        self.action_handlers.clear()
        self.validation_states.clear()
        actions = self.profile_data[name]["actions"]
        visible = []
        seen_ids = set()
        for action in actions:
            if action["id"] not in seen_ids:
                visible.append(action)
                seen_ids.add(action["id"])
        saved_value = self.settings.value(f"selected/{name}", None)
        saved_ids = {item for item in str(saved_value).split(",") if item}
        has_saved = saved_value is not None and name == "custom"
        all_ids = {a["id"] for a in visible}
        if name == "custom" and has_saved and saved_ids >= all_ids:
            has_saved = False
            saved_ids = set()
        self._loading_settings = True
        groups: dict[str, list[dict]] = {}
        for action in visible:
            cat = ACTION_CATEGORIES.get(action["id"], "general")
            groups.setdefault(cat, []).append(action)
        ordered = [c for c in CATEGORY_ORDER if c in groups] + [
            c for c in groups if c not in CATEGORY_ORDER
        ]
        group_cards: list[QWidget] = []
        for cat in ordered:
            group_card = QFrame(objectName="glassCard")
            group_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            group_cards.append(group_card)
            group_layout = QVBoxLayout(group_card)
            group_layout.setContentsMargins(14, 12, 14, 14)
            group_layout.setSpacing(8)
            header = QLabel(
                "▸ " + self.tr(*CATEGORY_LABELS.get(cat, ("General", "General"))),
                objectName="cardTitle",
            )
            header.setStyleSheet(
                "font-size: 10pt; font-weight: 700;"
                + (" color: #ffffff;" if self.dark_mode else " color: #0f172a;")
            )
            group_layout.addWidget(header)
            for action in groups[cat]:
                if self.lang == "EN":
                    action = {**action, "label": ACTION_LABELS_EN.get(action["id"], action["label"])}
                checked = (
                    action["id"] in saved_ids
                    if has_saved
                    else name != "custom"
                )
                impact = ACTION_IMPACT.get(action["id"])
                row = QWidget(objectName="actionRow")
                row.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                if self.dark_mode:
                    row.setStyleSheet(
                        "QWidget#actionRow { background: rgba(255, 255, 255, 0.04);"
                        " border: 2px solid rgba(255, 255, 255, 0.12); border-radius: 8px; }"
                    )
                else:
                    row.setStyleSheet(
                        "QWidget#actionRow { background: rgba(15, 23, 42, 0.04);"
                        " border: 2px solid rgba(15, 23, 42, 0.12); border-radius: 8px; }"
                    )
                row_l = QHBoxLayout(row)
                row_l.setContentsMargins(12, 6, 12, 6)
                row_l.setSpacing(10)
                name_lbl = QLabel(action["label"], objectName="actionName")
                name_lbl.setWordWrap(True)
                name_lbl.setStyleSheet(
                    "font-weight: 600;"
                    + (" color: #ffffff;" if self.dark_mode else " color: #0f172a;")
                )
                row_l.addWidget(name_lbl, 1)
                if impact:
                    badge = QLabel(self.tr(*IMPACT_SHORT[impact]), objectName="impactBadge")
                    badge.setStyleSheet(
                        f"color: {IMPACT_COLORS[impact]}; font-size: 8pt; font-weight: 600;"
                    )
                    row_l.addWidget(badge, 0)
                switch = QSwitch()
                switch.setChecked(checked)
                row_l.addWidget(switch, 0)
                self.action_checks[action["id"]] = switch
                group_layout.addWidget(row)
                self.action_handlers[action["id"]] = action["handler"]
                switch.toggled.connect(self.mark_settings_changed)
            self.action_layout.addWidget(group_card)
        self.action_layout.addStretch(); self.update_selected()
        self._loading_settings = False
        self.validate_selected_actions()
        if not getattr(self, "_building_page", False) and hasattr(self, "apply_button"):
            self.apply_button.setVisible(True)
        if previous_profile != name and not getattr(self, "_building_page", False):
            self._profile_transition_animations = _animate_profile_cards(group_cards)

    def mark_settings_changed(self, _state: int = 0) -> None:
        if not self._loading_settings and hasattr(self, "apply_button"):
            self.apply_button.setVisible(True)
        self.update_selected()
        if not self._loading_settings:
            self.validate_selected_actions()

    def update_selected(self) -> None:
        if hasattr(self, "selected_label"):
            self.save_preferences()
            count = sum(check.isChecked() for check in self.action_checks.values())
            self.selected_label.setText(
                self.tr(
                    f"{count} setări selectate — apasă «Aplică selecția» pentru activare",
                    f"{count} settings selected — click «Apply selection» to activate"
                )
            )

    def validate_selected_actions(self) -> None:
        if not hasattr(self, "validation_label"):
            return
        self._optimization_validation_generation += 1
        self._optimization_validation_timer.stop()
        self.validation_states.clear()
        if not any(check.isChecked() for check in self.action_checks.values()):
            self.validation_label.clear()
            return
        self.validation_label.setText(
            self.tr("Se verifică starea setărilor...", "Checking settings...")
        )
        self._optimization_validation_timer.start()

    def _run_scheduled_optimization_validation(self) -> None:
        if self._optimization_validation_running:
            return
        generation = self._optimization_validation_generation
        selected = {
            action_id: self.action_handlers.get(action_id)
            for action_id, check in self.action_checks.items()
            if check.isChecked()
        }
        if not selected:
            self.validation_states.clear()
            self.validation_label.clear()
            return

        self._optimization_validation_running = True

        def task() -> dict[str, str]:
            return {
                action_id: get_optimization_state(action_id, handler)
                for action_id, handler in selected.items()
            }

        def finish_task() -> None:
            self._optimization_validation_running = False
            if (
                generation != self._optimization_validation_generation
                and any(check.isChecked() for check in self.action_checks.values())
                and not self._optimization_validation_timer.isActive()
            ):
                self._optimization_validation_timer.start()

        def on_finished(result: object) -> None:
            finish_task()
            if generation != self._optimization_validation_generation:
                return
            if not isinstance(result, dict):
                message = self.tr(
                    "Nu s-a putut verifica starea setărilor.",
                    "Could not verify optimization settings.",
                )
                self.validation_label.setText(message)
                self.statusBar().showMessage(message, 8000)
                return

            states: dict[str, str] = {}
            for action_id, state in result.items():
                if not isinstance(action_id, str) or not isinstance(state, str):
                    message = self.tr(
                        "Răspuns invalid la verificarea setărilor.",
                        "Invalid optimization status response.",
                    )
                    self.validation_label.setText(message)
                    self.statusBar().showMessage(message, 8000)
                    return
                states[action_id] = state

            self.validation_states = states
            already = sum(state == "already_applied" for state in states.values())
            pending = sum(state == "can_apply" for state in states.values())
            unknown = sum(state == "unknown" for state in states.values())
            self.validation_label.setText(
                self.tr(
                    f"Stare verificată: {already} deja active, {pending} pregătite pentru aplicare, {unknown} vor fi verificate la aplicare.",
                    f"Checked now: {already} already active, {pending} ready to apply, {unknown} checked when applying.",
                )
            )

        def on_failed(error: str) -> None:
            finish_task()
            if generation != self._optimization_validation_generation:
                return
            message = self.tr(
                f"Verificarea setărilor a eșuat: {error}",
                f"Settings check failed: {error}",
            )
            self.validation_label.setText(message)
            self.statusBar().showMessage(message, 10000)

        started = self.run_background_task(
            task,
            on_finished,
            silent=True,
            on_failed=on_failed,
        )
        if not started:
            finish_task()
            message = self.tr(
                "Nu s-a putut porni verificarea setărilor.",
                "Could not start settings validation.",
            )
            self.validation_label.setText(message)
            self.statusBar().showMessage(message, 8000)

    def start_menu_entries(self) -> list[Path]:
        roots = []
        program_data = os.environ.get("PROGRAMDATA")
        app_data = os.environ.get("APPDATA")
        if program_data:
            roots.append(Path(program_data) / r"Microsoft\Windows\Start Menu\Programs")
        if app_data:
            roots.append(Path(app_data) / r"Microsoft\Windows\Start Menu\Programs")
        entries: list[Path] = []
        allowed = {".lnk", ".url", ".exe", ".bat", ".cmd"}
        for root in roots:
            if root.exists():
                entries.extend(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in allowed)
        return sorted(set(entries), key=lambda path: path.stem.lower())

    def page_winget(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 2, 4, 10)
        layout.setSpacing(12)

        # 1. Header Hero Panel for Winget Hub
        hero = QFrame(objectName="heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(16)

        left_hero = QVBoxLayout()
        left_hero.setSpacing(4)
        tag = QLabel(self.tr("WINDOWS PACKAGE MANAGER • WINGET SOFTWARE HUB", "WINDOWS PACKAGE MANAGER • WINGET SOFTWARE HUB"))
        tag.setObjectName("cardCategory")
        tag.setStyleSheet(f"color: {'#38bdf8' if self.dark_mode else '#000000'}; font-weight: 800; letter-spacing: 1.5px;")
        left_hero.addWidget(tag)

        h_title = QLabel(self.tr("Instalează Programe Esențiale (79 Disponibile)", "Install Essential Software (79 Available)"), objectName="heroTitle")
        left_hero.addWidget(h_title)

        h_sub = QLabel(
            self.tr(
                "Descarcă și instalează rapid browsere, jocuri, medii de programare și utilitare printr-un singur click, fără reclame sau pași inutili.",
                "Download and install browsers, gaming clients, IDEs and utilities in one click without ads or bloated installers."
            ),
            objectName="heroSub"
        )
        h_sub.setWordWrap(True)
        left_hero.addWidget(h_sub)
        hero_layout.addLayout(left_hero, 1)

        # Right side of Hero: Batch Action Button & Status Counter
        right_hero = QVBoxLayout()
        right_hero.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right_hero.setSpacing(6)

        total_p = len(WINGET_CATALOG)
        inst_cnt = len(self.winget_installed_ids)
        self.winget_count_badge = QLabel(
            self.tr(f"{inst_cnt} instalate / {total_p} total", f"{inst_cnt} installed / {total_p} total"),
            objectName="actionPillBtn"
        )
        right_hero.addWidget(self.winget_count_badge, alignment=Qt.AlignmentFlag.AlignRight)

        cnt_sel = len(self.winget_selected_ids)
        self.batch_install_btn = QPushButton("✦ " + self.tr(f"Instalează selecția ({cnt_sel})", f"Install selected ({cnt_sel})"), objectName="actionPillBtn")
        self.batch_install_btn.setMinimumHeight(38)
        self.batch_install_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.batch_install_btn.clicked.connect(self.run_batch_winget_install)
        right_hero.addWidget(self.batch_install_btn)

        batch_ctrls = QHBoxLayout()
        batch_ctrls.setSpacing(6)
        sel_all_btn = QPushButton(self.tr("Selectează tot", "Select all"), objectName="softCardBtn")
        sel_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        sel_all_btn.clicked.connect(self.winget_select_all)
        desel_all_btn = QPushButton(self.tr("Deselectează", "Deselect"), objectName="softCardBtn")
        desel_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        desel_all_btn.clicked.connect(self.winget_deselect_all)
        batch_ctrls.addWidget(sel_all_btn)
        batch_ctrls.addWidget(desel_all_btn)
        right_hero.addLayout(batch_ctrls)

        hero_layout.addLayout(right_hero)
        layout.addWidget(hero)

        # 2. Search & Category Filters Bar
        ctrl_bar = QHBoxLayout()
        ctrl_bar.setSpacing(10)

        self.winget_search_input = QLineEdit()
        self.winget_search_input.setPlaceholderText("🔍  " + self.tr("Caută aplicație (ex: Chrome, Steam, Discord, VS Code, VLC...)", "Search app (e.g. Chrome, Steam, Discord, VS Code, VLC...)"))
        self.winget_search_input.setText(self.winget_search_query)
        self.winget_search_input.textChanged.connect(self.on_winget_search_changed)
        self.winget_search_input.setMinimumHeight(38)
        ctrl_bar.addWidget(self.winget_search_input, 1)

        # Tools link button
        tools_link_btn = QPushButton("🛠️ " + self.tr("Utilitare && Startup", "Tools && Startup"), objectName="headerBtn")
        tools_link_btn.setMinimumHeight(38)
        tools_link_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        tools_link_btn.clicked.connect(lambda: self.show_page("Apps"))
        ctrl_bar.addWidget(tools_link_btn)

        layout.addLayout(ctrl_bar)

        # Category Filter Pills Scroll Area / Row
        cat_scroll = QScrollArea()
        cat_scroll.setWidgetResizable(True)
        cat_scroll.setFixedHeight(38)
        cat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cat_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cat_widget = QWidget()
        cat_layout = QHBoxLayout(cat_widget)
        cat_layout.setContentsMargins(0, 0, 0, 0)
        cat_layout.setSpacing(6)

        self.category_buttons: dict[str, QPushButton] = {}
        for cat_id, ro_title, en_title in WINGET_CATEGORIES:
            btn_title = self.tr(ro_title, en_title).replace("&", "&&")
            cat_btn = QPushButton(btn_title, objectName="catPillBtn")
            cat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            cat_btn.setFixedHeight(32)
            is_active = (cat_id == self.winget_active_filter)
            cat_btn.setProperty("active", "true" if is_active else "false")
            cat_btn.clicked.connect(lambda _checked=False, c=cat_id: self.filter_winget_category(c))
            self.category_buttons[cat_id] = cat_btn
            cat_layout.addWidget(cat_btn)

        cat_layout.addStretch()
        cat_scroll.setWidget(cat_widget)
        layout.addWidget(cat_scroll)

        # 3. Main Applications Grid in SmoothScrollArea
        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(4, 4, 10, 16)
        content_layout.setSpacing(0)

        self.winget_grid_widget = QWidget()
        self.winget_grid = QGridLayout(self.winget_grid_widget)
        self.winget_grid.setContentsMargins(0, 0, 0, 0)
        self.winget_grid.setHorizontalSpacing(12)
        self.winget_grid.setVerticalSpacing(10)

        content_layout.addWidget(self.winget_grid_widget)
        content_layout.addStretch(1)

        # Populate the catalog after the page is shown so navigation is not blocked.
        self.winget_item_cards = []
        self.winget_loading_label = QLabel(
            self.tr("Se încarcă aplicațiile...", "Loading applications...")
        )
        self.winget_loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.winget_loading_label.setMinimumHeight(100)
        content_layout.addWidget(self.winget_loading_label)
        self.winget_content_layout = content_layout
        self._winget_cards_next_index = 0
        self._winget_page_generation = getattr(self, "_winget_page_generation", 0) + 1
        page_generation = self._winget_page_generation

        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        if not self.winget_installed_ids and not getattr(self, "_winget_detect_running", False):
            self.start_winget_installed_check()

        QTimer.singleShot(16, lambda generation=page_generation: self._populate_winget_cards(generation))
        return page

    def _populate_winget_cards(self, generation: int) -> None:
        if generation != self._winget_page_generation:
            return

        if self.winget_loading_label is not None:
            self.winget_content_layout.removeWidget(self.winget_loading_label)
            self.winget_loading_label.deleteLater()
            self.winget_loading_label = None

        end_index = min(self._winget_cards_next_index + 6, len(WINGET_CATALOG))
        for index in range(self._winget_cards_next_index, end_index):
            pkg = WINGET_CATALOG[index]
            card = QFrame(objectName="taskItemRow")
            card.setFixedHeight(68)
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(14, 10, 14, 10)
            card_layout.setSpacing(12)

            # Checkbox for batch selection
            chk = QCheckBox()
            chk.setFixedSize(22, 22)
            chk.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chk.setChecked(pkg["id"] in self.winget_selected_ids)
            chk.stateChanged.connect(lambda state, p=pkg["id"]: self.on_winget_pkg_checked(p, bool(state)))
            card_layout.addWidget(chk, alignment=Qt.AlignmentFlag.AlignVCenter)

            # Category icon badge
            cat_symbol = pkg["category_title"].split()[0]
            badge = QLabel(cat_symbol, objectName="cardBadge")
            badge.setFixedSize(36, 36)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(badge, alignment=Qt.AlignmentFlag.AlignVCenter)

            # Info column: Name, Description
            info_col = QVBoxLayout()
            info_col.setSpacing(2)

            name_lbl = QLabel(pkg["name"], objectName="taskTitle")
            info_col.addWidget(name_lbl)

            desc_text = self.tr(pkg["desc"], pkg.get("desc_en", pkg["desc"]))
            desc_lbl = QLabel(desc_text, objectName="taskDesc")
            desc_lbl.setWordWrap(True)
            info_col.addWidget(desc_lbl)

            card.setToolTip(f"{pkg['name']} (ID: {pkg['id']})")
            card_layout.addLayout(info_col, 1)

            # Action install button
            inst_btn = QPushButton("⬇ " + self.tr("Instalează", "Install"), objectName="softCardBtn")
            inst_btn.setFixedSize(104, 32)
            inst_btn.setCursor(Qt.CursorShape.PointingHandCursor)

            if pkg["id"] in self.winget_installing_ids:
                inst_btn.setText("⏳ " + self.tr("În curs...", "Installing..."))
                inst_btn.setEnabled(False)
            elif pkg["id"] in self.winget_installed_ids:
                inst_btn.setText("✓ " + self.tr("Instalat", "Installed"))
                inst_btn.setEnabled(False)
                inst_btn.setStyleSheet("color: #10b981; font-weight: 700; border: 1px solid rgba(16, 185, 129, 0.35); background: rgba(16, 185, 129, 0.10); border-radius: 9px;")
                chk.setChecked(False)
                chk.setEnabled(False)
            else:
                inst_btn.clicked.connect(lambda _checked=False, p=pkg: self.install_single_winget_package(p))

            card_layout.addWidget(inst_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
            self.winget_grid.addWidget(card, index // 2, index % 2)
            self.winget_item_cards.append((pkg, card, chk, inst_btn))

        self._winget_cards_next_index = end_index
        self.relayout_winget_grid()

        if end_index < len(WINGET_CATALOG):
            QTimer.singleShot(16, lambda: self._populate_winget_cards(generation))

    def style_category_pill(self, button: QPushButton, active: bool = False) -> None:
        if active:
            bg = (
                "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2b87db, stop:1 #1b63a8)"
                if self.dark_mode
                else "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #cbd2dc, stop:1 #e2e8f0)"
            )
            fg = "#ffffff" if self.dark_mode else "#1e293b"
            border = "rgba(125,211,252,0.48)" if self.dark_mode else "#94a3b8"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; "
                "border-radius: 12px; padding: 4px 14px; font-weight: 700; font-size: 8.5pt; }"
            )
        else:
            is_dark = self.dark_mode
            bg = "rgba(255, 255, 255, 0.06)" if is_dark else "#cbd2dc"
            fg = "#cbd5e1" if is_dark else "#0f172a"
            border = "rgba(255, 255, 255, 0.10)" if is_dark else "#94a3b8"
            hover_bg = "rgba(255, 255, 255, 0.12)" if is_dark else "#b8c2d0"
            hover_fg = "#ffffff" if is_dark else "#0f172a"
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {border}; border-radius: 12px; padding: 4px 14px; font-weight: 600; font-size: 8.5pt; }} "
                f"QPushButton:hover {{ background: {hover_bg}; color: {hover_fg}; border-color: #94a3b8; }}"
            )

    def filter_winget_category(self, cat_id: str) -> None:
        self.winget_active_filter = cat_id
        if hasattr(self, "category_buttons"):
            for cid, btn in self.category_buttons.items():
                is_act = (cid == cat_id)
                btn.setProperty("active", "true" if is_act else "false")
                btn.style().unpolish(btn)
                btn.style().polish(btn)
        self.relayout_winget_grid()

    def on_winget_search_changed(self, text: str) -> None:
        self.winget_search_query = text
        if text.strip() and self.winget_active_filter != "all":
            self.winget_active_filter = "all"
            if hasattr(self, "category_buttons"):
                for cid, btn in self.category_buttons.items():
                    is_act = (cid == "all")
                    btn.setProperty("active", "true" if is_act else "false")
                    btn.style().unpolish(btn)
                    btn.style().polish(btn)
        self.relayout_winget_grid()

    def relayout_winget_grid(self) -> None:
        if not hasattr(self, "winget_item_cards") or not hasattr(self, "winget_grid"):
            return

        query = self.winget_search_query.lower().strip()
        cat_filter = self.winget_active_filter

        self.winget_grid_widget.setUpdatesEnabled(False)

        # Remove cards from current grid positions without deleting layout
        for pkg, card, _chk, _btn in self.winget_item_cards:
            self.winget_grid.removeWidget(card)

        visible_index = 0
        for pkg, card, _chk, _btn in self.winget_item_cards:
            matches_cat = (cat_filter == "all" or pkg["category"] == cat_filter)
            matches_search = (
                not query
                or query in pkg["name"].lower()
                or query in pkg["id"].lower()
                or query in pkg["desc"].lower()
                or query in pkg.get("desc_en", "").lower()
            )

            is_visible = bool(matches_cat and matches_search)
            card.setVisible(is_visible)
            if is_visible:
                row = visible_index // 2
                col = visible_index % 2
                self.winget_grid.addWidget(card, row, col)
                visible_index += 1

        self.winget_grid_widget.setUpdatesEnabled(True)

    def on_winget_pkg_checked(self, pkg_id: str, checked: bool) -> None:
        if checked:
            self.winget_selected_ids.add(pkg_id)
        else:
            self.winget_selected_ids.discard(pkg_id)
        self.update_batch_btn_text()

    def winget_select_all(self) -> None:
        for pkg, card, chk, _btn in getattr(self, "winget_item_cards", []):
            if card.isVisible() and pkg["id"] not in self.winget_installed_ids:
                chk.setChecked(True)
                self.winget_selected_ids.add(pkg["id"])
        self.update_batch_btn_text()

    def winget_deselect_all(self) -> None:
        for _pkg, _card, chk, _btn in getattr(self, "winget_item_cards", []):
            chk.setChecked(False)
        self.winget_selected_ids.clear()
        self.update_batch_btn_text()

    def update_batch_btn_text(self) -> None:
        if hasattr(self, "batch_install_btn") and self.batch_install_btn:
            cnt = len(self.winget_selected_ids)
            self.batch_install_btn.setText("✦ " + self.tr(f"Instalează selecția ({cnt})", f"Install selected ({cnt})"))

    def install_single_winget_package(self, pkg: dict) -> None:
        pkg_id = pkg["id"]
        if pkg_id in self.winget_installing_ids:
            return

        if pkg_id in self.winget_installed_ids:
            self.statusBar().showMessage(self.tr(f"{pkg['name']} este deja instalat.", f"{pkg['name']} is already installed."), 4000)
            return

        self.winget_installing_ids.add(pkg_id)
        self._update_winget_card_btn(pkg_id)
        self.statusBar().showMessage(self.tr(f"Se instalează {pkg['name']} prin WinGet...", f"Installing {pkg['name']} via WinGet..."), 5000)

        thread = QThread(self)
        worker = WingetWorker([pkg])
        worker.moveToThread(thread)
        self._active_winget_workers.append((thread, worker))

        thread.started.connect(worker.run)
        worker.progress.connect(self._on_winget_progress)
        worker.finished.connect(self._on_winget_finished)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)

        def cleanup_thread(t=thread, w=worker):
            try:
                if (t, w) in self._active_winget_workers:
                    self._active_winget_workers.remove((t, w))
            except Exception:
                pass
            t.deleteLater()

        thread.finished.connect(cleanup_thread)
        thread.start()

    def run_batch_winget_install(self) -> None:
        if not self.winget_selected_ids:
            self.statusBar().showMessage(
                self.tr("Selectează cel puțin o aplicație din listă pentru instalare.", "Select at least one application from the list to install."),
                5000,
            )
            return

        selected_pkgs = [p for p in WINGET_CATALOG if p["id"] in self.winget_selected_ids and p["id"] not in self.winget_installing_ids and p["id"] not in self.winget_installed_ids]
        if not selected_pkgs:
            self.statusBar().showMessage(
                self.tr("Toate aplicațiile selectate sunt deja instalate.", "All selected applications are already installed."),
                5000,
            )
            return

        cnt = len(selected_pkgs)
        for p in selected_pkgs:
            self.winget_installing_ids.add(p["id"])
            self._update_winget_card_btn(p["id"])

        self.statusBar().showMessage(self.tr(f"Instalarea a {cnt} aplicații a început în fundal...", f"Installation of {cnt} apps started in the background..."), 6000)

        thread = QThread(self)
        worker = WingetWorker(selected_pkgs)
        worker.moveToThread(thread)
        self._active_winget_workers.append((thread, worker))

        thread.started.connect(worker.run)
        worker.progress.connect(self._on_winget_progress)
        worker.finished.connect(self._on_winget_finished)
        worker.batch_finished.connect(self._on_winget_batch_finished)
        worker.batch_finished.connect(thread.quit)
        worker.batch_finished.connect(worker.deleteLater)

        def cleanup_batch(t=thread, w=worker):
            try:
                if (t, w) in self._active_winget_workers:
                    self._active_winget_workers.remove((t, w))
            except Exception:
                pass
            t.deleteLater()

        thread.finished.connect(cleanup_batch)
        thread.start()

    @Slot(str, str)
    def _on_winget_progress(self, pkg_id: str, line: str) -> None:
        self.statusBar().showMessage(f"WinGet [{pkg_id}]: {line}", 4000)
        progress_text = None
        lower_line = line.lower()
        if "%" in line:
            for part in line.split():
                if "%" in part:
                    progress_text = f"⏳ {part}"
                    break
        elif "download" in lower_line or "descarcă" in lower_line:
            progress_text = "⏳ Descărcare..."
        elif "install" in lower_line or "instalare" in lower_line:
            progress_text = "⏳ Instalare..."

        if progress_text:
            for pkg, _card, _chk, btn in getattr(self, "winget_item_cards", []):
                if pkg["id"] == pkg_id:
                    btn.setText(progress_text)
                    break

    @Slot(str, bool, str)
    def _on_winget_finished(self, pkg_id: str, success: bool, msg: str) -> None:
        self.winget_installing_ids.discard(pkg_id)
        if success:
            self.winget_installed_ids.add(pkg_id)
            self.winget_selected_ids.discard(pkg_id)
            self.update_batch_btn_text()

        self._update_winget_card_btn(pkg_id, success, msg)
        if hasattr(self, "winget_count_badge") and self.winget_count_badge:
            cnt = len(self.winget_installed_ids)
            total = len(WINGET_CATALOG)
            self.winget_count_badge.setText(
                self.tr(f"{cnt} instalate / {total} total", f"{cnt} installed / {total} total")
            )
        if hasattr(self, "apps_card") and self.apps_card:
            self.apps_card.update_data(big_stat=f"{len(self.winget_installed_ids)}+")
        prefix = "✓ " if success else "⚠ "
        self.statusBar().showMessage(f"{prefix}WinGet [{pkg_id}]: {msg}", 7000)

    @Slot(int, int)
    def _on_winget_batch_finished(self, installed: int, total: int) -> None:
        self.statusBar().showMessage(
            self.tr(f"Instalare finalizată: {installed} din {total} aplicații instalate cu succes.", f"Installation finished: {installed} of {total} apps installed successfully."),
            8000
        )

    def start_winget_installed_check(self) -> None:
        """Check installed packages without blocking the UI or touching it from a worker."""
        if getattr(self, "_winget_detect_running", False):
            return
        self._winget_detect_running = True

        started = self.run_background_task(
            lambda: check_installed_packages([p["id"] for p in WINGET_CATALOG]),
            self._on_winget_installed_detected,
            silent=True,
            on_failed=self._winget_installed_detection_failed,
        )
        if not started:
            self._winget_detect_running = False

    @Slot(str)
    def _winget_installed_detection_failed(self, _error: str) -> None:
        self._winget_detect_running = False

    @Slot(object)
    def _on_winget_installed_detected(self, installed_set: object) -> None:
        self._winget_detect_running = False
        if isinstance(installed_set, set):
            self.winget_installed_ids.update(installed_set)
            for pid in installed_set:
                self._update_winget_card_btn(pid)
            if hasattr(self, "winget_count_badge") and self.winget_count_badge:
                cnt = len(self.winget_installed_ids)
                total = len(WINGET_CATALOG)
                self.winget_count_badge.setText(
                    self.tr(f"{cnt} instalate / {total} total", f"{cnt} installed / {total} total")
                )
            if hasattr(self, "apps_card") and self.apps_card:
                self.apps_card.update_data(big_stat=f"{len(self.winget_installed_ids)}+")

    def _update_winget_card_btn(self, pkg_id: str, success: Optional[bool] = None, msg: str = "") -> None:
        for pkg, _card, chk, btn in getattr(self, "winget_item_cards", []):
            if pkg["id"] == pkg_id:
                if pkg_id in self.winget_installing_ids:
                    btn.setText("⏳ " + self.tr("În curs...", "Installing..."))
                    btn.setEnabled(False)
                    btn.setStyleSheet("")
                elif pkg_id in self.winget_installed_ids or success is True:
                    btn.setText("✓ " + self.tr("Instalat", "Installed"))
                    btn.setEnabled(False)
                    btn.setStyleSheet("color: #10b981; font-weight: 700; border: 1px solid rgba(16, 185, 129, 0.35); background: rgba(16, 185, 129, 0.10); border-radius: 9px;")
                    chk.setChecked(False)
                    chk.setEnabled(False)
                elif success is False:
                    btn.setText("⚠ " + self.tr("Reîncearcă", "Retry"))
                    btn.setEnabled(True)
                    btn.setStyleSheet("color: #ef4444; font-weight: 700; border: 1px solid rgba(239, 68, 68, 0.35);")
                    chk.setEnabled(True)
                else:
                    btn.setText("⬇ " + self.tr("Instalează", "Install"))
                    btn.setEnabled(True)
                    btn.setStyleSheet("")
                    chk.setEnabled(True)
                break

    def page_startup(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 2, 4, 10)
        layout.setSpacing(12)

        # Header Hero Card for Startup Management
        hero = QFrame(objectName="heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(16)

        header_text = QVBoxLayout()
        header_text.setSpacing(4)
        cat_tag = QLabel(self.tr("VITEZĂ BOOT • GESTIUNE STARTUP", "BOOT SPEED • STARTUP MANAGEMENT"))
        cat_tag.setObjectName("cardCategory")
        cat_tag.setStyleSheet(f"color: {'#38bdf8' if self.dark_mode else '#000000'}; font-weight: 800; letter-spacing: 1.5px;")
        header_text.addWidget(cat_tag)

        title = QLabel(self.tr("Programe de Pornire (Startup)", "Startup Programs"), objectName="heroTitle")
        subtitle = QLabel(
            self.tr("Aplicațiile și serviciile care pornesc automat odată cu Windows. Dezactivează aplicațiile inutile pentru un boot mult mai rapid.",
                    "Applications and services that launch automatically with Windows. Disable unused apps for faster boot."),
            objectName="heroSub"
        )
        subtitle.setWordWrap(True)
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        hero_layout.addLayout(header_text, 1)

        # Right side: Count badge and Refresh
        right_hero = QVBoxLayout()
        right_hero.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right_hero.setSpacing(8)

        self.startup_count_badge = QLabel(objectName="actionPillBtn")
        right_hero.addWidget(self.startup_count_badge)

        refresh_btn = QPushButton("⟲ " + self.tr("Reîmprospătează", "Refresh"), objectName="softCardBtn")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self._refresh_startup_entries)
        right_hero.addWidget(refresh_btn)

        hero_layout.addLayout(right_hero)
        layout.addWidget(hero)

        # Smooth Scroll Area with taskItemRow cards
        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content_widget = QWidget()
        self._startup_listing = QVBoxLayout(content_widget)
        self._startup_listing.setContentsMargins(2, 2, 8, 12)
        self._startup_listing.setSpacing(8)
        self._startup_loading_label = QLabel(
            self.tr("Se încarcă aplicațiile...", "Loading startup applications...")
        )
        self._startup_loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._startup_loading_label.setMinimumHeight(100)
        self._startup_listing.addWidget(self._startup_loading_label)
        self._startup_page_generation = getattr(self, "_startup_page_generation", 0) + 1

        scroll.setWidget(content_widget)
        layout.addWidget(scroll, 1)

        return page

    def _refresh_startup_entries(self) -> None:
        if not hasattr(self, "_startup_listing") or self._startup_listing is None:
            return
        if getattr(self, "_startup_refresh_running", False):
            return

        self._startup_refresh_running = True
        generation = self._startup_page_generation

        def fetch_entries() -> list[dict]:
            raw_entries = get_startup_entries()
            seen = set()
            entries = []
            for entry in raw_entries:
                key = (entry.get("name", "").lower(), entry.get("command", "").lower())
                if key not in seen:
                    seen.add(key)
                    entries.append(entry)
            return entries

        def on_done(result: object) -> None:
            self._startup_refresh_running = False
            if generation != self._startup_page_generation:
                QTimer.singleShot(0, self._refresh_startup_entries)
                return
            if not isinstance(result, list):
                return
            self._render_startup_entries(result)

        def on_failed(_error: str) -> None:
            self._startup_refresh_running = False
            if generation != self._startup_page_generation:
                QTimer.singleShot(0, self._refresh_startup_entries)
                return
            if self._startup_loading_label is not None:
                self._startup_loading_label.setText(
                    self.tr("Nu s-au putut încărca aplicațiile Startup.", "Startup applications could not be loaded.")
                )

        if not self.run_background_task(fetch_entries, on_done, silent=True, on_failed=on_failed):
            self._startup_refresh_running = False

    def _render_startup_entries(self, entries: list[dict]) -> None:
        while self._startup_listing.count():
            item = self._startup_listing.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

        self._startup_loading_label = None
        self._startup_entries = entries
        self._startup_status_labels: dict[str, QLabel] = {}
        total = len(entries)
        enabled_count = sum(1 for e in entries if e.get("enabled"))

        if hasattr(self, "startup_count_badge") and self.startup_count_badge:
            self.startup_count_badge.setText(
                self.tr(f"{enabled_count} active / {total} total", f"{enabled_count} active / {total} total")
            )

        is_dark = self.dark_mode
        badge_bg = "rgba(59, 130, 246, 0.12)" if is_dark else "rgba(37, 99, 235, 0.08)"
        badge_color = "#00d2ff" if is_dark else "#1685e8"
        badge_border = "rgba(59, 130, 246, 0.25)" if is_dark else "rgba(37, 99, 235, 0.20)"

        if not entries:
            empty_lbl = QLabel(self.tr("Nicio aplicație nu este configurată pentru pornire automată.", "No applications are set to run at startup."), objectName="taskDesc")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._startup_listing.addWidget(empty_lbl)
        else:
            for entry in entries:
                row = QFrame(objectName="taskItemRow")
                row.setFixedHeight(72)
                row.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                row_layout = QHBoxLayout(row)
                row_layout.setContentsMargins(14, 10, 14, 10)
                row_layout.setSpacing(12)

                badge = QLabel("▷", objectName="cardBadge")
                badge.setFixedSize(36, 36)
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setStyleSheet(f"font-size: 13pt; color: {badge_color}; background: {badge_bg}; border-radius: 8px; border: 1px solid {badge_border}; font-weight: bold;")
                row_layout.addWidget(badge, alignment=Qt.AlignmentFlag.AlignVCenter)

                text_col = QVBoxLayout()
                text_col.setSpacing(2)

                top_line = QHBoxLayout()
                top_line.setSpacing(8)
                name_lbl = QLabel(entry["name"], objectName="taskTitle")
                top_line.addWidget(name_lbl)

                status_lbl = QLabel()
                status_lbl.setText(self.tr("Se verifică...", "Checking..."))
                status_lbl.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")
                self._startup_status_labels[entry["id"]] = status_lbl
                top_line.addWidget(status_lbl)
                top_line.addStretch()
                text_col.addLayout(top_line)

                desc_lbl = QLabel(f"{entry['location']} • {entry['command']}", objectName="taskDesc")
                desc_lbl.setWordWrap(True)
                text_col.addWidget(desc_lbl)
                row_layout.addLayout(text_col, 1)

                # Action buttons: Open (Deschide) and Close (Inchide)
                action_box = QHBoxLayout()
                action_box.setSpacing(6)

                btn_open = QPushButton("▷ " + self.tr("Deschide", "Open"), objectName="softCardBtn")
                btn_open.setToolTip(self.tr("Pornește această aplicație acum", "Launch this application now"))
                btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_open.clicked.connect(lambda _c=False, cmd=entry["command"]: self.launch_app_action(cmd))
                action_box.addWidget(btn_open)

                btn_kill = QPushButton("✕ " + self.tr("Închide", "Close"), objectName="softCardBtn")
                btn_kill.setToolTip(self.tr("Oprește procesul care rulează în fundal", "Kill running background process"))
                btn_kill.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_kill.clicked.connect(lambda _c=False, cmd=entry["command"]: self.close_app_action(cmd))
                action_box.addWidget(btn_kill)

                row_layout.addLayout(action_box)

                # Switch for automatic Windows startup
                switch = AnimatedToggleSwitch(row, checked=bool(entry["enabled"]))
                switch.setToolTip(self.tr("Pornire automată cu Windows", "Auto-start with Windows"))
                switch.toggled.connect(lambda checked, item=entry, control=switch: self.on_startup_toggled_page(checked, item, control))
                row_layout.addWidget(switch, alignment=Qt.AlignmentFlag.AlignVCenter)

                self._startup_listing.addWidget(row)

        self._startup_listing.addStretch()
        self._refresh_startup_process_states(entries, self._startup_page_generation)

    def _refresh_startup_process_states(self, entries: list[dict], page_generation: int) -> None:
        self._startup_status_generation = getattr(self, "_startup_status_generation", 0) + 1
        status_generation = self._startup_status_generation

        def fetch_states() -> dict[str, bool]:
            return {
                entry["id"]: is_startup_app_running(entry.get("command", ""))
                for entry in entries
            }

        def on_done(result: object) -> None:
            if (
                page_generation != self._startup_page_generation
                or status_generation != self._startup_status_generation
                or not isinstance(result, dict)
            ):
                return
            for entry_id, is_running in result.items():
                label = self._startup_status_labels.get(entry_id)
                if label is None:
                    continue
                if is_running:
                    label.setText("● " + self.tr("Rulează acum", "Running now"))
                    label.setStyleSheet("font-size: 8pt; color: #10b981; font-weight: 700;")
                else:
                    label.setText("○ " + self.tr("Nu rulează", "Not running"))
                    label.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")

        def on_failed(_error: str) -> None:
            if page_generation != self._startup_page_generation:
                return
            for label in self._startup_status_labels.values():
                label.setText(self.tr("Stare indisponibilă", "Status unavailable"))
                label.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")

        self.run_background_task(fetch_states, on_done, silent=True, on_failed=on_failed)

    def launch_app_action(self, command: str) -> None:
        msg = launch_startup_app(command)
        self.statusBar().showMessage(msg, 5000)
        QTimer.singleShot(1500, self._refresh_startup_entries)

    def close_app_action(self, command: str) -> None:
        msg = close_startup_app(command)
        self.statusBar().showMessage(msg, 5000)
        QTimer.singleShot(1000, self._refresh_startup_entries)

    def on_startup_toggled_page(self, checked: bool, entry: dict, control: AnimatedToggleSwitch) -> None:
        previous = bool(entry.get("enabled"))
        result = set_startup_entry_enabled(entry, checked)
        failed = "eroare" in result.lower() or "failed" in result.lower() or "eșuat" in result.lower()
        if failed:
            control.blockSignals(True)
            control.setChecked(previous)
            control.blockSignals(False)
            self.statusBar().showMessage(self.tr(f"Eroare: {result}", f"Error: {result}"), 5000)
        else:
            entry["enabled"] = checked
            self.statusBar().showMessage(self.tr(f"{entry['name']}: {result}", f"{entry['name']}: {result}"), 4000)
            entries = getattr(self, "_startup_entries", [])
            total = len(entries)
            en = sum(1 for e in entries if e.get("enabled"))
            if hasattr(self, "startup_count_badge") and self.startup_count_badge:
                self.startup_count_badge.setText(self.tr(f"{en} active / {total} total", f"{en} active / {total} total"))
            if hasattr(self, "startup_card") and self.startup_card:
                self.startup_card.update_data(
                    big_stat=f"{en} / {total}",
                    stat_sub=self.tr("Aplicații active la pornire", "Active autorun apps"),
                )

    def page_apps(self) -> QWidget:
        page, layout = self.page_shell(
            self.tr("Utilitare & Dezinstalare Programe", "Utilities & App Uninstaller"),
            self.tr("Gestionează programele instalate, dezinstalează aplicații, curăță cache-ul și reziduurile de sistem.",
                    "Manage installed programs, uninstall apps, clean browser cache and system residue.")
        )
        card = self.card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)

        # Header row: Title + responsive search + count badge
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        sec_title = QLabel(self.tr("APLICAȚII INSTALATE & DEZINSTALARE", "INSTALLED APPS & UNINSTALL"))
        sec_title.setObjectName("cardTitle")
        header_row.addWidget(sec_title)

        self.installed_apps_search = QLineEdit()
        self.installed_apps_search.setPlaceholderText("🔍  " + self.tr("Caută aplicație...", "Search apps..."))
        self.installed_apps_search.setMinimumWidth(180)
        self.installed_apps_search.setMaximumWidth(320)
        self.installed_apps_search.setMinimumHeight(40)
        self.installed_apps_search.textChanged.connect(self.on_installed_app_search)
        header_row.addWidget(self.installed_apps_search, 1)

        self.installed_apps_count_lbl = QLabel(objectName="appCountBadge")
        self.installed_apps_count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.installed_apps_count_lbl.setMaximumHeight(32)
        header_row.addWidget(self.installed_apps_count_lbl)

        card_layout.addLayout(header_row)

        # Installed programs list
        self.installed_apps_widget = SmoothListWidget()
        self.installed_apps_widget.setObjectName("appsList")
        self.installed_apps_widget.setIconSize(QSize(20, 20))
        self.installed_apps_widget.setAlternatingRowColors(False)
        self.installed_apps_widget.setSpacing(6)
        self.installed_apps_widget.setMinimumHeight(320)
        self.installed_apps_widget.itemSelectionChanged.connect(self.on_installed_app_selected)
        self.installed_apps_widget.itemDoubleClicked.connect(lambda _it: self.trigger_uninstall_selected())
        card_layout.addWidget(self.installed_apps_widget, 1)

        # Uninstaller Actions Row
        uninst_row = QHBoxLayout()
        uninst_row.setSpacing(8)

        self.uninstall_btn = QPushButton("🗑️ " + self.tr("Dezinstalează programul selectat", "Uninstall selected app"), objectName="primary")
        self.uninstall_btn.setEnabled(False)
        self.uninstall_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.style_primary(self.uninstall_btn)
        self.uninstall_btn.clicked.connect(self.trigger_uninstall_selected)
        uninst_row.addWidget(self.uninstall_btn, 1)

        appwiz_btn = QPushButton("⚙️ " + self.tr("Panou Dezinstalare Windows", "Windows Uninstall Panel"), objectName="softCardBtn")
        appwiz_btn.setToolTip(self.tr("Deschide panoul oficial Windows pentru dezinstalare Programe și Caracteristici", "Open official Windows Installed Apps / Programs and Features panel"))
        appwiz_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        appwiz_btn.clicked.connect(open_windows_uninstaller_panel)
        uninst_row.addWidget(appwiz_btn, 1)

        refresh_apps_btn = QPushButton("⟲ " + self.tr("Reîmprospătează lista", "Refresh list"), objectName="softCardBtn")
        refresh_apps_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_apps_btn.clicked.connect(self.refresh_installed_programs)
        uninst_row.addWidget(refresh_apps_btn)

        card_layout.addLayout(uninst_row)

        # Utility Shortcuts Row
        utility_row = QHBoxLayout()
        utility_row.setSpacing(8)

        startup_btn = QPushButton(self.tr("Programe Startup", "Startup programs"), objectName="softCardBtn")
        startup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        startup_btn.clicked.connect(self.open_startup)
        utility_row.addWidget(startup_btn, 1)

        cleanup_btn = QPushButton(self.tr("Curăță reziduuri Windows Update", "Clean Windows Update residue"), objectName="softCardBtn")
        cleanup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cleanup_btn.clicked.connect(self.confirm_update_cleanup)
        utility_row.addWidget(cleanup_btn, 1)

        activation_btn = QPushButton(self.tr("Deschide Activatorul Massgravel", "Open Massgravel Activator"), objectName="softCardBtn")
        activation_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        activation_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://massgrave.dev/")))
        utility_row.addWidget(activation_btn, 1)

        card_layout.addLayout(utility_row)

        # Browser Cache Cleaning Row
        browser_row = QHBoxLayout()
        browser_row.setSpacing(8)
        for browser, label in (("chrome", "Chrome"), ("edge", "Edge"), ("firefox", "Firefox")):
            cache_button = QPushButton(self.tr(f"Curăță {label}", f"Clean {label}"), objectName="softCardBtn")
            cache_button.setCursor(Qt.CursorShape.PointingHandCursor)
            cache_button.clicked.connect(lambda _checked=False, name=browser: self.confirm_browser_cleanup(name))
            browser_row.addWidget(cache_button)
        card_layout.addLayout(browser_row)

        layout.addWidget(card, 1)

        # Populate list
        self.refresh_installed_programs()

        return page

    def refresh_installed_programs(self) -> None:
        """Query real Windows installed programs and populate the list widget."""
        if not hasattr(self, "installed_apps_widget") or self.installed_apps_widget is None:
            return

        if self._apps_refresh_running:
            return

        self._apps_refresh_running = True
        self.installed_apps_count_lbl.setText(self.tr("Se încarcă...", "Loading..."))

        def fetch_applications() -> list[dict[str, str | None]]:
            return [
                {
                    "name": app.name,
                    "publisher": app.publisher,
                    "version": app.version,
                    "uninstall_cmd": app.uninstall_command,
                    "product_code": app.product_code,
                    "icon_path": app.icon_path,
                }
                for app in get_installed_applications()
            ]

        def on_done(result: object) -> None:
            self._apps_refresh_running = False
            if "Apps" not in self._page_cache:
                return
            if not isinstance(result, list):
                self.installed_apps_count_lbl.setText(
                    self.tr("Eroare la încărcare", "Load failed")
                )
                self.statusBar().showMessage(
                    self.tr("Lista aplicațiilor instalate nu a putut fi încărcată.", "The installed app list could not be loaded."),
                    8000,
                )
                return
            self.installed_programs_list = result
            self.populate_installed_programs_list()

        def on_failed(_error: str) -> None:
            self._apps_refresh_running = False
            if "Apps" in self._page_cache and self.installed_apps_count_lbl is not None:
                self.installed_apps_count_lbl.setText(
                    self.tr("Eroare la încărcare", "Load failed")
                )

        started = self.run_background_task(
            fetch_applications,
            on_done,
            silent=True,
            on_failed=on_failed,
        )
        if not started:
            self._apps_refresh_running = False
            self.installed_apps_count_lbl.setText(
                self.tr("Eroare la încărcare", "Load failed")
            )

    def populate_installed_programs_list(self) -> None:
        if not hasattr(self, "installed_apps_widget") or self.installed_apps_widget is None:
            return

        self.installed_apps_widget.clear()
        self._installed_app_icon_generation += 1
        generation = self._installed_app_icon_generation
        self._installed_app_icon_queue = []
        query = (self.installed_apps_search.text() if self.installed_apps_search else "").strip().lower()

        visible_count = 0
        for prog in self.installed_programs_list:
            name = prog["name"]
            publisher = prog.get("publisher", "")
            version = prog.get("version", "")
            search_str = f"{name} {publisher} {version}".lower()

            if query and query not in search_str:
                continue

            visible_count += 1
            ver_tag = f" v{version}" if version else ""
            pub_tag = f"  —  {publisher}" if publisher else "  —  Aplicație Windows"
            item_text = f"{name}{ver_tag}{pub_tag}"

            item = QListWidgetItem(item_text)
            icon_path = prog.get("icon_path")
            if icon_path:
                self._installed_app_icon_queue.append((item, str(icon_path)))
            item.setIcon(
                self._installed_app_icon_provider.icon(QFileIconProvider.IconType.File)
            )
            item.setToolTip(f"{name}\nComandă dezinstalare: {prog.get('uninstall_cmd')}")
            item.setData(Qt.ItemDataRole.UserRole, prog)
            self.installed_apps_widget.addItem(item)

        if self._installed_app_icon_queue:
            QTimer.singleShot(
                0,
                lambda current_generation=generation:
                    self._load_installed_app_icon_batch(current_generation),
            )

        if hasattr(self, "installed_apps_count_lbl") and self.installed_apps_count_lbl:
            self.installed_apps_count_lbl.setText(
                self.tr(f"{visible_count} aplicații", f"{visible_count} apps")
            )

        if hasattr(self, "uninstall_btn") and self.uninstall_btn:
            self.uninstall_btn.setEnabled(False)
            self.uninstall_btn.setText("🗑️ " + self.tr("Dezinstalează programul selectat", "Uninstall selected app"))

    def _load_installed_app_icon_batch(self, generation: int) -> None:
        if generation != self._installed_app_icon_generation:
            return
        widget = self.installed_apps_widget
        if widget is None:
            return

        batch = self._installed_app_icon_queue[:8]
        del self._installed_app_icon_queue[:8]
        for item, icon_location in batch:
            if item.listWidget() is not widget:
                continue
            icon_path = self._installed_app_icon_path(icon_location)
            if not icon_path or not os.path.isfile(icon_path):
                continue
            cache_key = os.path.normcase(os.path.abspath(icon_path))
            icon = self._installed_app_icon_cache.get(cache_key)
            if icon is None:
                if Path(icon_path).suffix.casefold() in {
                    ".ico",
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".bmp",
                }:
                    icon = QIcon(icon_path)
                else:
                    icon = self._installed_app_icon_provider.icon(QFileInfo(icon_path))
                if icon.isNull():
                    continue
                self._installed_app_icon_cache[cache_key] = icon
            item.setIcon(icon)

        if self._installed_app_icon_queue:
            QTimer.singleShot(
                0,
                lambda current_generation=generation:
                    self._load_installed_app_icon_batch(current_generation),
            )

    @staticmethod
    def _installed_app_icon_path(icon_location: str) -> str:
        value = icon_location.strip()
        if value.startswith('"'):
            closing_quote = value.find('"', 1)
            path = value[1:closing_quote] if closing_quote > 0 else value.strip('"')
        else:
            path = value.rsplit(",", 1)[0].strip() if "," in value else value
        return os.path.expanduser(os.path.expandvars(path))

    def on_installed_app_search(self, _text: str) -> None:
        self.populate_installed_programs_list()

    def on_installed_app_selected(self) -> None:
        if not hasattr(self, "installed_apps_widget") or not self.installed_apps_widget:
            return
        items = self.installed_apps_widget.selectedItems()
        if not items:
            if hasattr(self, "uninstall_btn") and self.uninstall_btn:
                self.uninstall_btn.setEnabled(False)
                self.uninstall_btn.setText("🗑️ " + self.tr("Dezinstalează programul selectat", "Uninstall selected app"))
            return

        prog = items[0].data(Qt.ItemDataRole.UserRole)
        if prog and hasattr(self, "uninstall_btn") and self.uninstall_btn:
            self.uninstall_btn.setEnabled(True)
            short_name = prog['name'][:22] + "..." if len(prog['name']) > 22 else prog['name']
            self.uninstall_btn.setText("🗑️ " + self.tr(f"Dezinstalează {short_name}", f"Uninstall {short_name}"))

    def trigger_uninstall_selected(self) -> None:
        if not hasattr(self, "installed_apps_widget") or not self.installed_apps_widget:
            return
        items = self.installed_apps_widget.selectedItems()
        if not items:
            return

        prog = items[0].data(Qt.ItemDataRole.UserRole)
        if not prog or (not prog.get("uninstall_cmd") and not prog.get("product_code")):
            return

        if not self.confirm_uninstall_application(prog["name"]):
            return

        application = InstalledApplication(
            name=prog["name"],
            version=prog.get("version", ""),
            publisher=prog.get("publisher", ""),
            uninstall_command=prog.get("uninstall_cmd", ""),
            product_code=prog.get("product_code"),
        )
        try:
            launch_uninstaller(application)
        except (OSError, ValueError) as exc:
            self.statusBar().showMessage(
                self.tr(
                    f"Eroare la dezinstalarea {prog['name']}: {exc}",
                    f"Could not uninstall {prog['name']}: {exc}",
                ),
                10000,
            )
            return

        self.statusBar().showMessage(
            self.tr(
                f"Dezinstalatorul pentru {prog['name']} a fost pornit.",
                f"Uninstaller for {prog['name']} was launched.",
            ),
            6000,
        )
        QTimer.singleShot(3000, self.refresh_installed_programs)

    def confirm_uninstall_application(self, app_name: str) -> bool:
        dialog = QDialog(self, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        dialog.setWindowTitle(self.tr("Dezinstalare aplicație", "Uninstall application"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.setStyleSheet(self.styleSheet())
        dialog.setFixedWidth(440)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(16)

        title_row = QHBoxLayout()
        title = QLabel(self.tr("Dezinstalare aplicație", "Uninstall application"))
        title.setObjectName("cardTitle")
        title_row.addWidget(title)
        title_row.addStretch()

        close_button = QPushButton("×")
        close_button.setObjectName("headerBtn")
        close_button.setFixedSize(32, 30)
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.clicked.connect(dialog.reject)
        title_row.addWidget(close_button)
        layout.addLayout(title_row)

        content = QHBoxLayout()
        content.setSpacing(14)
        icon = QLabel("!")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(42, 42)
        icon.setStyleSheet(
            "background: rgba(245, 158, 11, 0.16);"
            "border: 1px solid rgba(245, 158, 11, 0.45);"
            "border-radius: 21px; color: #f59e0b;"
            "font-size: 20pt; font-weight: 700;"
        )
        content.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)

        message_layout = QVBoxLayout()
        message_layout.setSpacing(6)
        question = QLabel(
            self.tr(
                f"Dezinstalezi {app_name}?",
                f"Uninstall {app_name}?",
            )
        )
        question.setWordWrap(True)
        question.setStyleSheet("font-size: 11pt; font-weight: 700;")
        message_layout.addWidget(question)

        detail = QLabel(
            self.tr(
                "Va fi pornit dezinstalatorul oficial al programului.",
                "The application's official uninstaller will be launched.",
            )
        )
        detail.setObjectName("mutedLabel")
        detail.setWordWrap(True)
        message_layout.addWidget(detail)
        content.addLayout(message_layout, 1)
        layout.addLayout(content)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_button = QPushButton(self.tr("Anulează", "Cancel"))
        cancel_button.setObjectName("softCardBtn")
        cancel_button.setMinimumWidth(110)
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.clicked.connect(dialog.reject)
        buttons.addWidget(cancel_button)

        uninstall_button = QPushButton(self.tr("Dezinstalează", "Uninstall"))
        uninstall_button.setObjectName("actionPillBtn")
        uninstall_button.setMinimumWidth(130)
        uninstall_button.setCursor(Qt.CursorShape.PointingHandCursor)
        uninstall_button.clicked.connect(dialog.accept)
        uninstall_button.setDefault(True)
        buttons.addWidget(uninstall_button)
        layout.addLayout(buttons)

        dialog.adjustSize()
        dialog.move(self.geometry().center() - dialog.rect().center())
        confirmed = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        return confirmed

    def page_services(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 2, 4, 10)
        layout.setSpacing(12)

        # 1. Header Hero Card for Services Hub
        hero = QFrame(objectName="heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(16)

        left_hero = QVBoxLayout()
        left_hero.setSpacing(4)
        tag = QLabel(self.tr("SERVICII WINDOWS • CONTROL PARAMETRI ÎN TIMP REAL", "WINDOWS SERVICES • LIVE PARAMETERS CONTROL"))
        tag.setObjectName("cardCategory")
        tag.setStyleSheet(f"color: {'#38bdf8' if self.dark_mode else '#000000'}; font-weight: 800; letter-spacing: 1.5px;")
        left_hero.addWidget(tag)

        h_title = QLabel(self.tr("Servicii & Procese de Fundal (Octane Engine)", "Windows Services & Background Processes (Octane Engine)"), objectName="heroTitle")
        left_hero.addWidget(h_title)

        h_sub = QLabel(
            self.tr(
                "Monitorizează parametrii reali de execuție ai serviciilor Windows. Activează sau dezactivează procesele consumatoare de resurse în deplină siguranță.",
                "Monitor real Windows service parameters. Safely enable or disable background resource-heavy services in real time."
            ),
            objectName="heroSub"
        )
        h_sub.setWordWrap(True)
        left_hero.addWidget(h_sub)
        hero_layout.addLayout(left_hero, 1)

        # Right side of Hero: Summary Badge and Quick Actions
        right_hero = QVBoxLayout()
        right_hero.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right_hero.setSpacing(8)

        self.services_summary_badge = QLabel(objectName="actionPillBtn")
        right_hero.addWidget(self.services_summary_badge, alignment=Qt.AlignmentFlag.AlignRight)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(6)

        gaming_btn = QPushButton("⚡ " + self.tr("Optimizare Gaming", "Gaming Preset"), objectName="softCardBtn")
        gaming_btn.setToolTip(self.tr("Dezactivează telemetria, SysMain, erorile și registry la distanță pentru performanță maximă", "Disables telemetry, SysMain, error reporting, and remote registry for top performance"))
        gaming_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gaming_btn.clicked.connect(self.apply_gaming_services_preset)
        actions_row.addWidget(gaming_btn)

        refresh_btn = QPushButton("⟲ " + self.tr("Reîmprospătează", "Refresh"), objectName="softCardBtn")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh_services_page)
        actions_row.addWidget(refresh_btn)

        right_hero.addLayout(actions_row)
        hero_layout.addLayout(right_hero)
        layout.addWidget(hero)

        # 2. Main Smooth Scroll Area containing the Services List
        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(4, 2, 8, 12)
        content_layout.setSpacing(8)

        self.service_status_labels.clear()
        self.service_switches.clear()

        is_dark = self.dark_mode
        badge_bg = "rgba(59, 130, 246, 0.12)" if is_dark else "rgba(37, 99, 235, 0.08)"
        badge_color = "#00d2ff" if is_dark else "#1685e8"
        badge_border = "rgba(59, 130, 246, 0.25)" if is_dark else "rgba(37, 99, 235, 0.20)"

        for title, service_name, icon, desc_ro, desc_en in SERVICES_CATALOG:
            item_frame = QFrame(objectName="taskItemRow")
            item_frame.setFixedHeight(72)
            item_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            row = QHBoxLayout(item_frame)
            row.setContentsMargins(14, 10, 14, 10)
            row.setSpacing(12)

            # Left badge
            badge = QLabel(icon, objectName="cardBadge")
            badge.setFixedSize(36, 36)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setStyleSheet(f"font-size: 13pt; color: {badge_color}; background: {badge_bg}; border-radius: 8px; border: 1px solid {badge_border}; font-weight: bold;")
            row.addWidget(badge, alignment=Qt.AlignmentFlag.AlignVCenter)

            # Center Info Column
            text_col = QVBoxLayout()
            text_col.setSpacing(2)

            top_line = QHBoxLayout()
            top_line.setSpacing(8)
            lbl_title = QLabel(title, objectName="taskTitle")
            top_line.addWidget(lbl_title)

            id_pill = QLabel(service_name)
            id_pill.setStyleSheet("font-size: 7.5pt; color: #38bdf8; background: rgba(56, 189, 248, 0.10); border: 1px solid rgba(56, 189, 248, 0.25); border-radius: 5px; padding: 1px 6px; font-weight: 600;")
            top_line.addWidget(id_pill)

            lbl_status = QLabel(self.tr("Se încarcă...", "Loading..."))
            lbl_status.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")
            top_line.addWidget(lbl_status)
            top_line.addStretch()
            text_col.addLayout(top_line)

            lbl_desc = QLabel(self.tr(desc_ro, desc_en), objectName="taskDesc")
            lbl_desc.setWordWrap(True)
            text_col.addWidget(lbl_desc)

            row.addLayout(text_col, 1)

            switch = AnimatedToggleSwitch(item_frame, checked=False)
            switch.setEnabled(False)
            switch.toggled.connect(lambda checked, s=service_name: self.on_service_switch_toggled(s, checked))
            row.addWidget(switch, alignment=Qt.AlignmentFlag.AlignVCenter)

            self.service_status_labels[service_name] = lbl_status
            self.service_switches[service_name] = switch

            content_layout.addWidget(item_frame)

        # 3. Dedicated Windows Update Card
        wu_frame = QFrame(objectName="taskItemRow")
        wu_frame.setFixedHeight(72)
        wu_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        wu_row = QHBoxLayout(wu_frame)
        wu_row.setContentsMargins(14, 10, 14, 10)
        wu_row.setSpacing(12)

        wu_badge = QLabel("❚❚", objectName="cardBadge")
        wu_badge.setFixedSize(36, 36)
        wu_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wu_badge.setStyleSheet("font-size: 11pt; color: #f59e0b; background: rgba(245, 158, 11, 0.12); border-radius: 8px; border: 1px solid rgba(245, 158, 11, 0.25); font-weight: bold;")
        wu_row.addWidget(wu_badge, alignment=Qt.AlignmentFlag.AlignVCenter)

        wu_text = QVBoxLayout()
        wu_text.setSpacing(2)

        wu_top = QHBoxLayout()
        wu_top.setSpacing(8)
        wu_title = QLabel(self.tr("Pauzează Windows Update", "Pause Windows Update"), objectName="taskTitle")
        wu_top.addWidget(wu_title)

        wu_id = QLabel("wuauserv")
        wu_id.setStyleSheet("font-size: 7.5pt; color: #f59e0b; background: rgba(245, 158, 11, 0.10); border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 5px; padding: 1px 6px; font-weight: 600;")
        wu_top.addWidget(wu_id)

        self.wu_status_lbl = QLabel(self.tr("Se încarcă...", "Loading..."))
        self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")

        wu_top.addWidget(self.wu_status_lbl)
        wu_top.addStretch()
        wu_text.addLayout(wu_top)

        wu_desc = QLabel(self.tr("Oprește descărcările automate și verificările de actualizări în timpul sesiunilor active.",
                                "Pauses automatic update downloads and background checks during active sessions."), objectName="taskDesc")
        wu_desc.setWordWrap(True)
        wu_text.addWidget(wu_desc)
        wu_row.addLayout(wu_text, 1)

        self.wu_switch = AnimatedToggleSwitch(wu_frame, checked=False)
        self.wu_switch.setEnabled(False)
        self.wu_switch.toggled.connect(self.on_windows_update_toggled)
        wu_row.addWidget(self.wu_switch, alignment=Qt.AlignmentFlag.AlignVCenter)

        content_layout.addWidget(wu_frame)
        content_layout.addStretch()

        self.services_summary_badge.setText(self.tr("Se încarcă serviciile...", "Loading services..."))

        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        return page

    def refresh_services_page(self) -> None:
        """Query Windows service states in the background and update the page when ready."""
        if getattr(self, "_services_refresh_running", False):
            return
        self._services_refresh_running = True

        for switch in self.service_switches.values():
            switch.setEnabled(False)
        if hasattr(self, "wu_switch") and self.wu_switch:
            self.wu_switch.setEnabled(False)

        def fetch_all():
            results = {}
            for _title, sname, _icon, _ro, _en in SERVICES_CATALOG:
                results[sname] = get_service_info(sname)
            results["wuauserv"] = get_service_info("wuauserv")
            return results

        def on_done(results_obj):
            self._services_refresh_running = False
            if not isinstance(results_obj, dict):
                return
            enabled_cnt = 0
            disabled_cnt = 0
            stopped_cnt = 0

            for sname, info in results_obj.items():
                if sname == "wuauserv":
                    if hasattr(self, "wu_switch") and self.wu_switch:
                        is_paused = not info.get("enabled", True)
                        self.wu_switch.blockSignals(True)
                        self.wu_switch.setChecked(is_paused)
                        self.wu_switch.blockSignals(False)
                        self.wu_switch.setEnabled(True)
                    if hasattr(self, "wu_status_lbl") and self.wu_status_lbl:
                        if not info.get("enabled", True):
                            self.wu_status_lbl.setText("❚❚ " + self.tr("Actualizări Pauzate (Dezactivat)", "Updates Paused (Disabled)"))
                            self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #f59e0b; font-weight: 700;")
                        else:
                            st = self.tr("Active (Rulează)", "Active (Running)") if info.get("running") else self.tr("Active (Manual)", "Active (Manual)")
                            self.wu_status_lbl.setText("● " + st)
                            self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #10b981; font-weight: 700;")
                    continue

                lbl = self.service_status_labels.get(sname)
                sw = self.service_switches.get(sname)

                is_en = bool(info.get("enabled"))
                is_run = bool(info.get("running"))

                if is_run:
                    enabled_cnt += 1
                elif is_en:
                    stopped_cnt += 1
                else:
                    disabled_cnt += 1

                if sw is not None:
                    sw.blockSignals(True)
                    sw.setChecked(is_en)
                    sw.blockSignals(False)
                    sw.setEnabled(True)

                if lbl is not None:
                    if is_run:
                        lbl.setText("● " + self.tr(f"Rulează ({info.get('start_type_text')})", f"Running ({info.get('start_type_text')})"))
                        lbl.setStyleSheet("font-size: 8pt; color: #10b981; font-weight: 700;")
                    elif not is_en:
                        lbl.setText("○ " + self.tr("Oprit • Dezactivat", "Stopped • Disabled"))
                        lbl.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")
                    else:
                        lbl.setText("◐ " + self.tr(f"Oprit ({info.get('start_type_text')})", f"Stopped ({info.get('start_type_text')})"))
                        lbl.setStyleSheet("font-size: 8pt; color: #38bdf8; font-weight: 600;")

            if hasattr(self, "services_summary_badge") and self.services_summary_badge:
                self.services_summary_badge.setText(
                    self.tr(f"● {enabled_cnt + stopped_cnt} Active • ○ {disabled_cnt} Dezactivate",
                            f"● {enabled_cnt + stopped_cnt} Active • ○ {disabled_cnt} Disabled")
                )

        def on_failed(_error: str) -> None:
            self._services_refresh_running = False
            for switch in self.service_switches.values():
                switch.setEnabled(False)
            if hasattr(self, "wu_switch") and self.wu_switch:
                self.wu_switch.setEnabled(False)
            if hasattr(self, "services_summary_badge") and self.services_summary_badge:
                self.services_summary_badge.setText(
                    self.tr("Serviciile nu au putut fi încărcate", "Services could not be loaded")
                )

        if not self.run_background_task(fetch_all, on_done, silent=True, on_failed=on_failed):
            self._services_refresh_running = False

    def on_service_switch_toggled(self, service_name: str, enabled: bool) -> None:
        sw = self.service_switches.get(service_name)
        if sw:
            sw.setEnabled(False)
        lbl = self.service_status_labels.get(service_name)
        if lbl:
            lbl.setText(self.tr("Se aplică...", "Applying..."))
            lbl.setStyleSheet("font-size: 8pt; color: #f59e0b; font-weight: 600;")

        self.statusBar().showMessage(
            self.tr(f"Se modifică starea serviciului {service_name}...", f"Updating {service_name} service..."),
            4000,
        )

        def task():
            res = set_windows_service_state(service_name, enabled)
            fresh_info = get_service_info(service_name)
            return res, fresh_info

        def on_done(result_tuple):
            if sw:
                sw.setEnabled(True)
            if not isinstance(result_tuple, tuple):
                return
            msg, info = result_tuple
            is_en = bool(info.get("enabled"))
            is_run = bool(info.get("running"))

            if sw:
                sw.blockSignals(True)
                sw.setChecked(is_en)
                sw.blockSignals(False)

            if lbl:
                if is_run:
                    lbl.setText("● " + self.tr(f"Rulează ({info.get('start_type_text')})", f"Running ({info.get('start_type_text')})"))
                    lbl.setStyleSheet("font-size: 8pt; color: #10b981; font-weight: 700;")
                elif not is_en:
                    lbl.setText("○ " + self.tr("Oprit • Dezactivat", "Stopped • Disabled"))
                    lbl.setStyleSheet("font-size: 8pt; color: #94a3b8; font-weight: 600;")
                else:
                    lbl.setText("◐ " + self.tr(f"Oprit ({info.get('start_type_text')})", f"Stopped ({info.get('start_type_text')})"))
                    lbl.setStyleSheet("font-size: 8pt; color: #38bdf8; font-weight: 600;")

            # Update header summary badge
            if hasattr(self, "services_summary_badge") and self.services_summary_badge:
                active_c = sum(1 for s in self.service_switches.values() if s.isChecked())
                disabled_c = len(self.service_switches) - active_c
                self.services_summary_badge.setText(
                    self.tr(f"● {active_c} Active • ○ {disabled_c} Dezactivate",
                            f"● {active_c} Active • ○ {disabled_c} Disabled")
                )

            self.statusBar().showMessage(str(msg), 7000)

        self.run_background_task(task, on_done, silent=True)

    def on_windows_update_toggled(self, paused: bool) -> None:
        if hasattr(self, "wu_switch") and self.wu_switch:
            self.wu_switch.setEnabled(False)
        if hasattr(self, "wu_status_lbl") and self.wu_status_lbl:
            self.wu_status_lbl.setText(self.tr("Se aplică...", "Applying..."))
            self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #f59e0b; font-weight: 600;")

        def task():
            msg = set_windows_update_paused(paused)
            fresh = get_service_info("wuauserv")
            return msg, fresh

        def on_done(res):
            if hasattr(self, "wu_switch") and self.wu_switch:
                self.wu_switch.setEnabled(True)
            if not isinstance(res, tuple):
                return
            msg, info = res
            is_paused = not info.get("enabled", True)
            if hasattr(self, "wu_switch") and self.wu_switch:
                self.wu_switch.blockSignals(True)
                self.wu_switch.setChecked(is_paused)
                self.wu_switch.blockSignals(False)
            if hasattr(self, "wu_status_lbl") and self.wu_status_lbl:
                if is_paused:
                    self.wu_status_lbl.setText("❚❚ " + self.tr("Actualizări Pauzate (Dezactivat)", "Updates Paused (Disabled)"))
                    self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #f59e0b; font-weight: 700;")
                else:
                    st = self.tr("Active (Rulează)", "Active (Running)") if info.get("running") else self.tr("Active (Manual)", "Active (Manual)")
                    self.wu_status_lbl.setText("● " + st)
                    self.wu_status_lbl.setStyleSheet("font-size: 8pt; color: #10b981; font-weight: 700;")
            self.statusBar().showMessage(str(msg), 7000)

        self.run_background_task(task, on_done, silent=True)

    def apply_gaming_services_preset(self) -> None:
        """One-click gaming preset: disables telemetry, SysMain, Delivery Optimization, remote registry, error reporting, maps."""
        gaming_targets = ["DiagTrack", "SysMain", "DoSvc", "RemoteRegistry", "WerSvc", "MapsBroker"]
        self.statusBar().showMessage(
            self.tr("Se aplică profilul de servicii pentru Gaming...", "Applying Gaming services profile..."),
            5000
        )

        def task():
            results = []
            for sname in gaming_targets:
                res = set_windows_service_state(sname, False)
                results.append(res)
            return results

        def on_done(_res):
            self.refresh_services_page()
            self.statusBar().showMessage(
                self.tr("Profilul de servicii pentru Gaming a fost aplicat cu succes!", "Gaming services profile applied successfully!"),
                8000
            )

        self.run_background_task(task, on_done, silent=True)

    def page_settings(self) -> QWidget:
        page, layout = self.page_shell(self.tr("Setări", "Settings"), self.tr("Personalizează modul în care funcționează VATRIXTweaker.", "Customize how VATRIXTweaker works."))
        background_card = self.card(); background_layout = QHBoxLayout(background_card); background_text = QVBoxLayout()
        background_text.addWidget(QLabel(self.tr("Rulare în fundal", "Background mode"), objectName="cardTitle"))
        background_text.addWidget(QLabel(self.tr("Păstrează VATRIXTweaker activ în zona de notificări când închizi fereastra.", "Keep VATRIXTweaker running in the tray when you close the window."), objectName="muted"))
        self.background_switch = QCheckBox()
        self.background_switch.setChecked(self.background_mode)
        self.background_switch.toggled.connect(self.toggle_background_mode)
        background_layout.addLayout(background_text, 1); background_layout.addWidget(self.background_switch)
        layout.addWidget(background_card); layout.addStretch(); return page

    def refresh_memory(self) -> None:
        if not hasattr(self, "memory_progress"):
            return
        status = get_memory_status(); total = status.get("total", 0); used = status.get("used", 0)
        ratio = used / total if total else 0
        self.memory_progress.setValue(round(max(0, min(1, ratio)) * 100))
        self.memory_label.setText(self.tr(f"RAM folosită: {used / 1024 ** 3:.1f} GB din {total / 1024 ** 3:.1f} GB", f"RAM used: {used / 1024 ** 3:.1f} GB of {total / 1024 ** 3:.1f} GB"))

    def run_latency_benchmark(self) -> None:
        if getattr(self, "_latency_benchmark_running", False):
            return
        self._latency_benchmark_running = True
        self.latency_progress.setValue(0)
        if hasattr(self, "latency_countdown_timer"):
            self.latency_countdown_timer.stop()
        self.latency_countdown_timer = QTimer(self)
        self.latency_countdown_timer.setInterval(100)
        self.latency_elapsed = 0.0

        def advance_progress():
            self.latency_elapsed += 0.1
            progress = min(100, int((self.latency_elapsed / 5.0) * 100))
            self.latency_progress.setValue(progress)
            remaining = max(0, 5 - int(self.latency_elapsed))
            self.latency_card.update_data(
                status_tag=self.tr(
                    f"● Test în curs — {remaining}s",
                    f"● Test running — {remaining}s",
                )
            )
            if progress >= 100:
                self.latency_countdown_timer.stop()

        self.latency_countdown_timer.timeout.connect(advance_progress)
        self.latency_countdown_timer.start()
        if hasattr(self, "latency_card"):
            self.latency_card.update_data(
                big_stat="0",
                stat_sub=self.tr("Testare CPU • RAM • Disk...", "Testing CPU • RAM • Disk..."),
                status_tag=self.tr("● Test în curs — 5 secunde", "● Test running — 5 seconds"),
            )
        self.statusBar().showMessage(self.tr("Rulez testul rapid de 5 secunde...", "Running the 5-second quick test..."), 5000)

        def finished(result):
            self._latency_benchmark_running = False
            if not isinstance(result, dict) or result.get("error"):
                self.latency_card.update_data(
                    big_stat="—",
                    stat_sub=self.tr("Test indisponibil", "Test unavailable"),
                    status_tag=self.tr("● Eroare", "● Error"),
                )
                self.statusBar().showMessage(str(result.get("error") if isinstance(result, dict) else result), 8000)
                return
            self._display_latency_result(result)

        def failed(error):
            self._latency_benchmark_running = False
            self.statusBar().showMessage(self.tr(f"Testul a eșuat: {error}", f"Test failed: {error}"), 8000)

        self.run_background_task(run_latency_benchmark, finished, silent=True, on_failed=failed)

    def _display_latency_result(self, result: dict) -> None:
        if hasattr(self, "latency_countdown_timer"):
            self.latency_countdown_timer.stop()
        self.latency_progress.setValue(100)
        self.latency_cpu_label.setText(f"CPU  {result['cpu_usage']:.1f}%")
        self.latency_ram_label.setText(f"RAM  {result['ram_used_percent']:.1f}%")
        self.latency_disk_label.setText(
            f"R {result['disk_read_mb_s']:.1f}  •  W {result['disk_write_mb_s']:.1f} MB/s"
        )

        if self._latency_before is None:
            self._latency_before = result
            phase_before = self.tr("Înainte", "Before")
            status = self.tr("● Înainte salvat — rulează După", "● Before saved — run After")
            action_hint = self.tr("Testează după ➔", "Test after ➔")
        else:
            self._latency_after = result
            phase_before = self.tr("Comparație După / Înainte", "After / Before comparison")
            status = self.tr("● După salvat", "● After saved")
            action_hint = self.tr("Testează din nou ➔", "Test again ➔")

        score = int(result["score"])
        cpu_usage = result["cpu_usage"]
        ram_used = result["ram_used_percent"]
        read_mb = result["disk_read_mb_s"]
        write_mb = result["disk_write_mb_s"]

        sub = (
            f"{phase_before} • "
            f"{self.tr('CPU', 'CPU')} {cpu_usage}% • "
            f"{self.tr('RAM', 'RAM')} {ram_used}% • "
            f"R {read_mb:.1f} MB/s • W {write_mb:.1f} MB/s"
        )

        if self._latency_after is not None:
            before = self._latency_before
            after = self._latency_after
            score_delta = int(after["score"] - before["score"])
            read_delta = after["disk_read_mb_s"] - before["disk_read_mb_s"]
            write_delta = after["disk_write_mb_s"] - before["disk_write_mb_s"]
            ram_delta = after["ram_used_percent"] - before["ram_used_percent"]
            sub = (
                f"{self.tr('Scor', 'Score')} {score_delta:+d} • "
                f"{self.tr('RAM', 'RAM')} {ram_delta:+.1f} pp • "
                f"R {read_delta:+.1f} MB/s • W {write_delta:+.1f} MB/s"
            )
            score = int(after["score"])
            status = self.tr("● Comparație finalizată", "● Comparison complete")

        self.latency_card.update_data(
            big_stat="0",
            stat_sub=sub,
            status_tag=status,
        )
        if hasattr(self, "latency_score_timer"):
            self.latency_score_timer.stop()
        self.latency_score_timer = QTimer(self)
        self.latency_score_timer.setInterval(18)
        self.latency_score_value = 0
        self.latency_target_score = score

        def animate_score():
            remaining = self.latency_target_score - self.latency_score_value
            if remaining <= 0:
                self.latency_score_timer.stop()
                self.latency_card.update_data(big_stat=str(self.latency_target_score))
                return
            step = max(1, min(12, remaining // 8 + 1))
            self.latency_score_value = min(self.latency_target_score, self.latency_score_value + step)
            self.latency_card.update_data(big_stat=str(self.latency_score_value))

        self.latency_score_timer.timeout.connect(animate_score)
        self.latency_score_timer.start()
        self.statusBar().showMessage(
            self.tr(
                f"Test încheiat: scor {score}, CPU {cpu_usage}%, RAM {ram_used}%, citire {read_mb:.1f} MB/s, scriere {write_mb:.1f} MB/s.",
                f"Test complete: score {score}, CPU {cpu_usage}%, RAM {ram_used}%, read {read_mb:.1f} MB/s, write {write_mb:.1f} MB/s.",
            ),
            10000,
        )

    def clean_ram(self) -> None:
        result = flush_ram()
        self.statusBar().showMessage(result, 6000)
        self.refresh_memory()
        if hasattr(self, "ram_card"):
            status = get_memory_status()
            total = status.get("total", 0) / 1024 ** 3
            used = status.get("used", 0) / 1024 ** 3
            pct = int((used / total * 100)) if total else 0
            self.ram_card.update_data(
                big_stat=f"{pct}%",
                stat_sub=self.tr(f"{used:.1f} GB folosiți din {total:.1f} GB", f"{used:.1f} GB used of {total:.1f} GB"),
                status_tag=self.tr("● RAM Optimizat", "● RAM Optimized"),
            )

    def confirm_spectre_meltdown(self) -> bool:
        dialog = QDialog(self)
        dialog.setWindowTitle(self.tr("Avertisment de securitate", "Security warning"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.setModal(True)
        dialog.setMinimumWidth(520)
        dialog.setStyleSheet(self.styleSheet())

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        title = QLabel(self.tr("Dezactivezi protecțiile Spectre & Meltdown?", "Disable Spectre & Meltdown protections?"))
        title.setStyleSheet("font-size: 15pt; font-weight: 800;")
        layout.addWidget(title)

        warning = QLabel(
            self.tr(
                "Această setare dezactivează mitigările de execuție speculativă ale procesorului în Windows.\n\n"
                "Riscuri: sistemul poate deveni mai vulnerabil la atacuri locale și vărsări de date.\n"
                "Beneficiu posibil: 5–15% performanță suplimentară pe unele procesoare Intel/AMD mai vechi.\n\n"
                "Necesită repornire. Aplică această modificare doar dacă înțelegi riscul.",
                "This setting disables Windows CPU speculative-execution mitigations.\n\n"
                "Risks: the system may become more vulnerable to local attacks and data leaks.\n"
                "Possible benefit: 5–15% more performance on some older Intel/AMD CPUs.\n\n"
                "A restart is required. Apply only if you understand the risk.",
            )
        )
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #f59e0b; font-size: 10pt;")
        layout.addWidget(warning)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton(self.tr("Anulează", "Cancel"), objectName="softCardBtn")
        accept = QPushButton(self.tr("Accept riscul și aplică", "Accept risk and apply"), objectName="primary")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        accept.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(dialog.reject)
        accept.clicked.connect(dialog.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(accept)
        layout.addLayout(buttons)

        dialog.adjustSize()
        dialog.move(self.geometry().center() - dialog.rect().center())
        confirmed = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        return confirmed

    def run_selected(self) -> None:
        if self.running:
            return
        selected = [name for name, check in self.action_checks.items() if check.isChecked()]
        if not selected:
            self.statusBar().showMessage(self.tr("Selectează cel puțin o setare.", "Select at least one setting."), 5000)
            return
        if "spectre_meltdown" in selected and not self.confirm_spectre_meltdown():
            check = self.action_checks.get("spectre_meltdown")
            if check is not None:
                check.setChecked(False)
            self.statusBar().showMessage(self.tr("Spectre/Meltdown nu a fost modificat.", "Spectre/Meltdown setting was not changed."), 5000)
            selected.remove("spectre_meltdown")
            if not selected:
                return
        self.current_run_selected = selected
        self.current_run_profile = self.profile
        self.running = True

        self._update_optimization_notification(
            self.tr("Se aplică tweak-urile", "Applying tweaks"),
            self.tr(
                f"Se procesează {len(selected)} setări selectate...",
                f"Processing {len(selected)} selected settings...",
            ),
            0,
            len(selected),
        )

        if hasattr(self, "opt_apply_button") and self.opt_apply_button:
            self.opt_apply_button.setText("⏳ " + self.tr("Se aplică optimizările...", "Applying optimizations..."))
            self.opt_apply_button.setEnabled(False)
        if hasattr(self, "apply_button") and self.apply_button:
            self.apply_button.setText("⏳ " + self.tr("Se aplică...", "Applying..."))
            self.apply_button.setEnabled(False)

        self.worker_thread = QThread(self)
        self.worker = OptimizerWorker(self.profile, selected)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.failed.connect(self.on_failed)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.thread_finished)
        self.worker_thread.start()

    @Slot(int, int, str, str)
    def on_progress(self, done: int, total: int, action: str, result: str) -> None:
        self.statusBar().showMessage(f"[{done}/{total}] {action}: {result}", 5000)
        self._update_optimization_notification(
            self.tr(
                f"Se aplică tweak-urile · {done}/{total}",
                f"Applying tweaks · {done}/{total}",
            ),
            f"{action}\n{result}",
            done,
            total,
        )
        if hasattr(self, "opt_apply_button") and self.opt_apply_button:
            self.opt_apply_button.setText(f"⏳ [{done}/{total}]...")

    @Slot(object)
    def on_finished(self, run: OptimizationRun) -> None:
        self._update_optimization_notification(
            self.tr("Aplicarea s-a încheiat", "Tweaks finished"),
            self.tr(
                f"{len(run.results)} setări au fost procesate. Verifică rezultatele în jurnal.",
                f"{len(run.results)} settings were processed. Review the results in history.",
            ),
            1,
            1,
            state="success",
        )
        profile = run.profile
        selected = run.action_ids
        self.settings.setValue(f"applied/{profile}", ",".join(selected))
        self.settings.sync()
        if hasattr(self, "apply_button") and self.apply_button:
            self.apply_button.setVisible(False)
            self.apply_button.setEnabled(True)
            self.apply_button.setText(self.tr("Aplică optimizările", "Apply optimizations"))

        if hasattr(self, "opt_apply_button") and self.opt_apply_button:
            self.opt_apply_button.setText("✓ " + self.tr("Optimizări aplicate cu succes!", "Optimizations applied successfully!"))
            self.opt_apply_button.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2b87db, stop:1 #1b63a8); "
                "color: #ffffff; border: 1px solid rgba(125,211,252,0.48); border-radius: 10px; font-weight: 700; padding: 8px 14px; }"
            )
            QTimer.singleShot(3500, self._reset_apply_button)

        self.statusBar().showMessage(self.tr("Optimizarea s-a terminat cu succes.", "Optimization finished successfully."), 8000)
        self._record_optimization_history(
            profile,
            selected,
            run.results,
            {
                "before": run.before,
                "after": run.after,
                "revertible_action_ids": run.revertible_action_ids,
                "non_revertible_action_ids": run.non_revertible_action_ids,
            },
        )
        self.validate_selected_actions()

    def _record_optimization_history(
        self,
        profile: str,
        action_ids: list[str],
        results: list[str],
        undo: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "id": uuid.uuid4().hex,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "profile": profile,
            "action_ids": action_ids,
            "results": results,
        }
        if undo is not None:
            entry["undo"] = undo
        try:
            history = append_optimization_history(
                self.settings.value("optimization_history", "[]"),
                entry,
            )
        except (TypeError, ValueError) as exc:
            self.statusBar().showMessage(
                self.tr(
                    f"Jurnalul optimizărilor nu a putut fi actualizat: {exc}",
                    f"Could not update optimization history: {exc}",
                ),
                10000,
            )
            return

        self.settings.setValue("optimization_history", history)
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            self.statusBar().showMessage(
                self.tr(
                    "Jurnalul optimizărilor nu a putut fi salvat în setările aplicației.",
                    "Could not save optimization history to application settings.",
                ),
                10000,
            )

    def open_optimization_history(self) -> None:
        try:
            history = load_optimization_history(
                self.settings.value("optimization_history", "[]")
            )
        except ValueError as exc:
            self.statusBar().showMessage(
                self.tr(
                    f"Jurnalul optimizărilor nu poate fi citit: {exc}",
                    f"Could not read optimization history: {exc}",
                ),
                10000,
            )
            history = []

        dialog = QDialog(self)
        dialog.setWindowTitle(self.tr("Jurnal optimizări", "Optimization history"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.resize(680, 560)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        intro = QLabel(
            self.tr(
                "Ultimele 50 de aplicări sunt salvate local, împreună cu profilul, ora și setările selectate.",
                "The latest 50 runs are stored locally with their profile, time, and selected settings.",
            ),
            objectName="muted",
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        history_content = QWidget()
        history_layout = QVBoxLayout(history_content)
        history_layout.setContentsMargins(2, 2, 2, 2)
        history_layout.setSpacing(8)
        if not history:
            empty = QLabel(
                self.tr(
                    "Încă nu există aplicări de optimizări înregistrate.",
                    "No optimization runs have been recorded yet.",
                ),
                objectName="muted",
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            history_layout.addWidget(empty)
        else:
            profile_names = {
                "low_end": ("PC cu resurse reduse", "Low-end PC"),
                "gaming": ("PC pentru jocuri", "Gaming PC"),
                "office": ("PC de birou", "Office PC"),
                "custom": ("Personalizat", "Custom"),
            }
            for entry in reversed(history):
                run_card = QFrame(objectName="glassCard")
                run_layout = QVBoxLayout(run_card)
                run_layout.setContentsMargins(14, 12, 14, 12)
                run_layout.setSpacing(6)

                profile = entry["profile"]
                profile_label = self.tr(
                    *profile_names.get(profile, (profile, profile))
                )
                try:
                    timestamp = datetime.fromisoformat(
                        entry["timestamp"]
                    ).astimezone().strftime("%d.%m.%Y  %H:%M")
                except ValueError:
                    timestamp = entry["timestamp"]
                title = QLabel(
                    f"{profile_label}  •  {timestamp}",
                    objectName="cardTitle",
                )
                run_layout.addWidget(title)

                action_names = self._drift_action_names(entry["action_ids"])
                summary = QLabel(
                    self.tr(
                        f"{len(action_names)} setări aplicate",
                        f"{len(action_names)} settings applied",
                    ),
                    objectName="muted",
                )
                run_layout.addWidget(summary)
                details = QLabel(
                    "\n".join(
                        f"• {result}"
                        for result in entry["results"]
                    )
                    or "\n".join(f"• {name}" for name in action_names)
                )
                details.setWordWrap(True)
                details.setVisible(False)
                run_layout.addWidget(details)

                details_button = QPushButton(
                    self.tr("Vezi setările", "Show settings"),
                    objectName="headerBtn",
                )
                details_button.setCursor(Qt.CursorShape.PointingHandCursor)
                details_button.clicked.connect(
                    lambda _checked=False, label=details, button=details_button:
                    self._toggle_history_details(label, button)
                )
                run_layout.addWidget(details_button, alignment=Qt.AlignmentFlag.AlignLeft)
                undo = entry.get("undo")
                if isinstance(undo, dict):
                    revertible_ids = undo["revertible_action_ids"]
                    non_revertible_ids = undo["non_revertible_action_ids"]
                    if non_revertible_ids:
                        run_layout.addWidget(
                            QLabel(
                                self.tr(
                                    f"{len(non_revertible_ids)} acțiuni nu pot fi inversate automat.",
                                    f"{len(non_revertible_ids)} actions cannot be undone automatically.",
                                ),
                                objectName="muted",
                            )
                        )
                    if revertible_ids:
                        if entry.get("reverted_at"):
                            reverted_button = QPushButton(
                                "✓  " + self.tr("Restaurată", "Restored"),
                                objectName="headerBtn",
                            )
                            reverted_button.setEnabled(False)
                            run_layout.addWidget(
                                reverted_button, alignment=Qt.AlignmentFlag.AlignLeft
                            )
                        else:
                            undo_button = QPushButton(
                                self.tr(
                                    f"⟲  Revino la starea anterioară ({len(revertible_ids)})",
                                    f"⟲  Restore previous state ({len(revertible_ids)})",
                                ),
                                objectName="headerBtn",
                            )
                            undo_button.setCursor(Qt.CursorShape.PointingHandCursor)
                            undo_button.clicked.connect(
                                lambda _checked=False, run_id=entry.get("id", ""),
                                ids=list(revertible_ids), snapshot=undo,
                                button=undo_button: self.restore_history_run(
                                    run_id, ids, snapshot, button
                                )
                            )
                            run_layout.addWidget(
                                undo_button, alignment=Qt.AlignmentFlag.AlignLeft
                            )
                history_layout.addWidget(run_card)
        history_layout.addStretch()
        scroll.setWidget(history_content)
        layout.addWidget(scroll, 1)

        note = QLabel(
            self.tr(
                "Revenirea pe o rulare restaurează doar valorile de registry cunoscute și numai dacă nu au fost schimbate între timp. Acțiunile marcate nerestaurabile (de exemplu curățări, dezinstalări, servicii sau planuri de alimentare) nu sunt inversate. „Restaurează” folosește backup-ul inițial de registry.",
                "Per-run restore changes only known registry values and only if they have not changed since that run. Actions marked non-restorable (such as cleanups, uninstallations, services, or power plans) are not undone. “Restore settings” uses the initial registry backup.",
            ),
            objectName="muted",
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        buttons = QHBoxLayout()
        restore_button = QPushButton(
            "⟲  " + self.tr("Restaurează", "Restore settings"),
            objectName="softCardBtn",
        )
        restore_button.clicked.connect(
            lambda: (dialog.accept(), self.confirm_revert())
        )
        buttons.addWidget(restore_button)
        buttons.addStretch()
        close_button = QPushButton(
            self.tr("Închide", "Close"),
            objectName="actionPillBtn",
        )
        close_button.clicked.connect(dialog.accept)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)
        dialog.exec()

    def restore_history_run(
        self,
        entry_id: str,
        action_ids: list[str],
        undo: dict[str, Any],
        button: QPushButton,
    ) -> None:
        if not entry_id:
            self.statusBar().showMessage(
                self.tr(
                    "Această intrare veche nu are un identificator sigur pentru restaurare.",
                    "This older entry has no safe identifier for restoration.",
                ),
                8000,
            )
            return
        button.setEnabled(False)
        button.setText(self.tr("Se restaurează...", "Restoring..."))

        def restored(result: object) -> None:
            if not isinstance(result, OptimizationRestoreResult):
                self._set_history_restore_button(
                    button, self.tr("Reîncearcă restaurarea", "Retry restore"), True
                )
                self.statusBar().showMessage(
                    self.tr(
                        "Rezultatul restaurării are un format neașteptat.",
                        "Restore returned an unexpected result.",
                    ),
                    10000,
                )
                return
            message = self.tr(
                f"Restaurate: {result.restored_values}; deja la starea inițială: {result.unchanged_values}; conflicte omise: {result.conflict_values}; erori: {result.failed_values}.",
                f"Restored: {result.restored_values}; already original: {result.unchanged_values}; conflicts skipped: {result.conflict_values}; errors: {result.failed_values}.",
            )
            if result.complete:
                try:
                    saved = mark_optimization_history_reverted(
                        self.settings.value("optimization_history", "[]"),
                        entry_id,
                        datetime.now().astimezone().isoformat(timespec="seconds"),
                    )
                    self.settings.setValue("optimization_history", saved)
                    self.settings.sync()
                    if self.settings.status() != QSettings.Status.NoError:
                        raise OSError("Could not save the updated optimization history.")
                    self._set_history_restore_button(
                        button, "✓  " + self.tr("Restaurată", "Restored"), False
                    )
                except (TypeError, ValueError, OSError) as exc:
                    self._set_history_restore_button(
                        button, self.tr("Reîncearcă restaurarea", "Retry restore"), True
                    )
                    message += self.tr(
                        f" Jurnalul nu a putut fi actualizat: {exc}",
                        f" History could not be updated: {exc}",
                    )
            else:
                self._set_history_restore_button(
                    button, self.tr("Reîncearcă restaurarea", "Retry restore"), True
                )
            self.statusBar().showMessage(message, 12000)

        def failed(error: str) -> None:
            self._set_history_restore_button(
                button, self.tr("Reîncearcă restaurarea", "Retry restore"), True
            )
            self.statusBar().showMessage(
                self.tr(
                    f"Restaurarea pe rulare a eșuat: {error}",
                    f"Per-run restore failed: {error}",
                ),
                10000,
            )

        started = self.run_background_task(
            lambda: restore_optimization_run(
                action_ids, undo["before"], undo["after"]
            ),
            restored,
            on_failed=failed,
        )
        if not started:
            self._set_history_restore_button(
                button,
                self.tr(
                    f"⟲  Revino la starea anterioară ({len(action_ids)})",
                    f"⟲  Restore previous state ({len(action_ids)})",
                ),
                True,
            )

    @staticmethod
    def _set_history_restore_button(
        button: QPushButton, text: str, enabled: bool
    ) -> None:
        try:
            button.setText(text)
            button.setEnabled(enabled)
        except RuntimeError:
            pass

    def _toggle_history_details(self, details: QLabel, button: QPushButton) -> None:
        visible = not details.isVisible()
        details.setVisible(visible)
        button.setText(
            self.tr("Ascunde setările", "Hide settings")
            if visible
            else self.tr("Vezi setările", "Show settings")
        )

    def _reset_apply_button(self) -> None:
        if hasattr(self, "opt_apply_button") and self.opt_apply_button:
            self.opt_apply_button.setText("✦  " + self.tr("Aplică selecția", "Apply selection"))
            self.style_primary(self.opt_apply_button)
            self.opt_apply_button.setEnabled(True)

    @Slot(str)
    def on_failed(self, error: str) -> None:
        self._update_optimization_notification(
            self.tr("Aplicarea a eșuat", "Applying tweaks failed"),
            error,
            state="error",
        )
        self.statusBar().showMessage(self.tr(f"Optimizarea a eșuat: {error}", f"Optimization failed: {error}"), 10000)

    @Slot()
    def thread_finished(self) -> None:
        self.running = False; self.worker = None; self.worker_thread = None

    def open_startup(self) -> None:
        self.show_page("Startup")

    def toggle_autostart(self, enabled: bool) -> None:
        result = set_autostart(enabled)
        self.settings.setValue("autostart", enabled)
        self.settings.sync()
        self.statusBar().showMessage(result, 5000)

    def run_background_task(
        self,
        task: Callable[[], object],
        on_finished: Callable[[object], None],
        silent: bool = False,
        on_failed: Callable[[str], None] | None = None,
    ) -> bool:
        if not silent and (self.running or self._maintenance_running or self._background_task_running):
            self.statusBar().showMessage(
                self.tr("O altă operație rulează deja în fundal.", "Another background operation is already running."),
                5000,
            )
            return False

        thread = QThread(self)
        worker = BackgroundTaskWorker(task)

        def deliver_failed(error: str) -> None:
            self._background_task_failed(error)
            if on_failed is not None:
                on_failed(error)

        dispatcher = BackgroundTaskDispatcher(
            on_finished,
            deliver_failed,
            self,
        )
        worker.moveToThread(thread)
        item = (thread, worker)
        if not hasattr(self, "_active_bg_workers"):
            self._active_bg_workers = []
        self._active_bg_workers.append(item)

        thread.started.connect(worker.run)
        worker.finished.connect(dispatcher.deliver_finished)
        worker.failed.connect(dispatcher.deliver_failed)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)

        def cleanup_bg(t=thread, w=worker, pair=item):
            try:
                if pair in self._active_bg_workers:
                    self._active_bg_workers.remove(pair)
            except Exception:
                pass
            t.deleteLater()
            dispatcher.deleteLater()

        thread.finished.connect(cleanup_bg)
        thread.start()
        return True

    def _background_task_failed(self, error: str) -> None:
        self.statusBar().showMessage(
            self.tr(f"Operația a eșuat: {error}", f"Operation failed: {error}"),
            10000,
        )
        if self._pending_update_state is not None and hasattr(self, "update_switch"):
            self.update_switch.blockSignals(True)
            self.update_switch.setChecked(not self._pending_update_state)
            self.update_switch.blockSignals(False)
            self._pending_update_state = None
        if self._pending_service is not None:
            control, previous = self._pending_service
            control.blockSignals(True)
            control.setChecked(previous)
            control.blockSignals(False)
            control.setEnabled(True)
            self._pending_service = None

    def _background_task_thread_finished(self) -> None:
        self._background_task_running = False
        self._background_task_worker = None
        self._background_task_thread = None

    def confirm_service_toggle(self, service_name: str, enabled: bool, control: QCheckBox) -> None:
        previous = not enabled
        self._pending_service = (control, previous)
        control.setEnabled(False)
        self.statusBar().showMessage(
            self.tr(f"Se modifică starea serviciului {service_name}...", f"Updating {service_name} service..."),
            4000,
        )
        started = self.run_background_task(
            lambda: set_windows_service_state(service_name, enabled),
            lambda result: self._service_toggle_finished(service_name, enabled, control, result),
        )
        if not started:
            control.setEnabled(True)
            self._pending_service = None

    def _service_toggle_finished(self, service_name: str, enabled: bool, control: QCheckBox, result: object) -> None:
        message = str(result)
        failed = "failed" in message.lower() or "eșuat" in message.lower()
        if not failed:
            self.settings.setValue(f"service/{service_name}", enabled)
            self.settings.sync()
            self._pending_service = None
        else:
            control.blockSignals(True)
            control.setChecked(not enabled)
            control.blockSignals(False)
            self._pending_service = None
        self.statusBar().showMessage(message, 10000)
        control.setEnabled(True)

    def confirm_update_cleanup(self) -> None:
        self.statusBar().showMessage(
            self.tr("Curățarea reziduurilor Windows Update rulează în fundal...", "Windows Update residue cleanup is running in the background..."),
            6000,
        )
        self.run_background_task(
            lambda: cleanup_update_residue(preview=False),
            lambda result: self.statusBar().showMessage(str(result), 10000),
        )

    def confirm_browser_cleanup(self, browser: str) -> None:
        self.statusBar().showMessage(
            self.tr(f"Curățarea cache-ului {browser.title()} rulează în fundal...", f"Cleaning {browser.title()} cache in the background..."),
            5000,
        )
        self.run_background_task(
            lambda: clean_browser_cache(browser, include_cookies=True),
            lambda result: self.statusBar().showMessage(str(result), 7000),
        )

    def confirm_windows_update_toggle(self, paused: bool) -> None:
        self._pending_update_state = paused
        self.statusBar().showMessage(
            self.tr("Se modifică Windows Update în fundal...", "Updating Windows Update in the background..."),
            5000,
        )
        self.run_background_task(
            lambda: set_windows_update_paused(paused),
            lambda result: self._background_update_finished(result),
        )

    def _background_update_finished(self, result: object) -> None:
        self._pending_update_state = None
        self.statusBar().showMessage(str(result), 10000)

    def confirm_revert(self) -> None:
        self.statusBar().showMessage(
            self.tr("Restaurarea setărilor rulează în fundal...", "Restoring settings in the background..."),
            5000,
        )
        self.run_background_task(
            revert_optimizations,
            lambda result: self.statusBar().showMessage(str(result), 10000),
        )

    def setup_tray(self) -> None:
        self.tray_icon = QSystemTrayIcon(QIcon(str(ROOT / "VATRIXTweaker.ico")), self)
        self.tray_icon.setToolTip("VATRIXTweaker")
        menu = QMenu(self)
        show_action = QAction(self.tr("Deschide VATRIXTweaker", "Open VATRIXTweaker"), self)
        show_action.triggered.connect(self.show_from_tray)
        menu.addAction(show_action)
        exit_action = QAction(self.tr("Ieșire", "Exit"), self)
        exit_action.triggered.connect(self.exit_from_tray)
        menu.addAction(exit_action)
        self.tray_icon.setContextMenu(menu)
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        if self.tray_available:
            self.tray_icon.activated.connect(self._tray_activated)
            if self.background_mode:
                self.tray_icon.show()
        elif self.background_mode:
            self.background_mode = False
            self.settings.setValue("background_mode", False)
            self.settings.sync()

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in {
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        }:
            self.show_from_tray()

    def setup_maintenance(self) -> None:
        self.maintenance_timer = QTimer(self)
        self.maintenance_timer.setInterval(48 * 60 * 60 * 1000)
        self.maintenance_timer.timeout.connect(self.run_maintenance)
        self.maintenance_timer.start()
        last_run = float(self.settings.value("maintenance/last_run", 0) or 0)
        if time.time() - last_run >= 48 * 60 * 60:
            QTimer.singleShot(10000, self.run_maintenance)

    def setup_monitoring(self) -> None:
        self.monitor_timer = QTimer(self)
        self.monitor_timer.setInterval(60 * 1000)
        self.monitor_timer.timeout.connect(self.monitor_optimizations)
        self.monitor_timer.start()

    def setup_live_updates(self) -> None:
        """Setup automatic real-time telemetry updates for RAM, CPU and system metrics."""
        self.live_timer = QTimer(self)
        self.live_timer.setInterval(2000)  # Every 2 seconds
        self.live_timer.timeout.connect(self.auto_refresh_live_data)
        self.live_timer.start()

        # Periodic background junk files check (every 45 seconds)
        self.junk_timer = QTimer(self)
        self.junk_timer.setInterval(45000)
        self.junk_timer.timeout.connect(self._auto_refresh_junk)
        self.junk_timer.start()

    def auto_refresh_live_data(self) -> None:
        """Automatically refresh RAM and dashboard status metrics in real time."""
        if getattr(self, "current_page", "") != "Home":
            return
        try:
            mem = get_memory_status()
            total = (mem.get("total") or 0) / (1024 ** 3)
            used = (mem.get("used") or 0) / (1024 ** 3)
            pct = int((used / total * 100)) if total else 0

            # 1. Update Home RAM Card safely
            if hasattr(self, "ram_card") and self.ram_card is not None:
                try:
                    tag = self.tr("● Stare normală", "● Optimal") if pct < 80 else self.tr("● Încărcare mare", "● High load")
                    self.ram_card.update_data(
                        big_stat=f"{pct}%",
                        stat_sub=self.tr(f"{used:.1f} GB folosiți din {total:.1f} GB", f"{used:.1f} GB used of {total:.1f} GB"),
                        status_tag=tag,
                    )
                except (RuntimeError, Exception):
                    pass

            # 2. Update Hero status subtitle safely
            if hasattr(self, "hero_status_sub") and self.hero_status_sub is not None:
                try:
                    self.hero_status_sub.setText(
                        self.tr(
                            f"RAM: {used:.1f}/{total:.1f} GB ({pct}%) • Auto-scan activ • Profil: {self.profile.upper()}",
                            f"RAM: {used:.1f}/{total:.1f} GB ({pct}%) • Active auto-scan • Profile: {self.profile.upper()}",
                        )
                    )
                except (RuntimeError, Exception):
                    pass

            # 3. If memory progress bar exists in Settings/Tools, update it as well
            if hasattr(self, "memory_progress") and self.memory_progress is not None:
                try:
                    self.memory_progress.setValue(pct)
                except (RuntimeError, Exception):
                    pass
            if hasattr(self, "memory_label") and self.memory_label is not None:
                try:
                    self.memory_label.setText(
                        self.tr(
                            f"RAM folosită: {used:.1f} GB din {total:.1f} GB",
                            f"RAM used: {used:.1f} GB of {total:.1f} GB",
                        )
                    )
                except (RuntimeError, Exception):
                    pass
        except Exception:
            pass

    def _auto_refresh_junk(self) -> None:
        """Periodically re-estimate temporary files in the background if idle."""
        if getattr(self, "current_page", "") != "Home":
            return
        if not self._background_task_running and not self.running and not getattr(self, "scan_running", False):
            self.estimate_temp_files_dashboard()

    def monitor_optimizations(self) -> None:
        applied = self.settings.value(f"applied/{self.profile}", "")
        selected_ids = [item for item in str(applied).split(",") if item]
        drift = detect_optimization_drift(selected_ids)
        if drift and drift != getattr(self, "_last_drift", []):
            self._last_drift = drift
            if hasattr(self, "drift_label"):
                self.drift_label.setText(
                    self.tr("Setare modificată", "Setting changed")
                )
                self.drift_label.setVisible(True)
            if hasattr(self, "apply_button"):
                self.apply_button.setVisible(True)
            self._show_drift_flash_card(drift, self.profile)
            if hasattr(self, "tray_icon") and self.tray_icon.isVisible():
                self.tray_icon.showMessage(
                    "VATRIXTweaker",
                    self.tr(
                        f"Windows a modificat: {', '.join(self._drift_action_names(drift))}.",
                        f"Windows changed: {', '.join(self._drift_action_names(drift))}.",
                    ),
                    QSystemTrayIcon.MessageIcon.Warning,
                    4000,
                )
        elif not drift:
            self._last_drift = []
            if hasattr(self, "drift_label"):
                self.drift_label.setVisible(False)
            self._hide_drift_flash_card()

    def _drift_action_names(self, action_ids: list[str]) -> list[str]:
        labels: dict[str, str] = {}
        for profile in self.profile_data.values():
            for action in profile.get("actions", []):
                labels.setdefault(action["id"], action["label"])
        names = []
        for action_id in action_ids:
            label = labels.get(action_id, action_id.replace("_", " ").capitalize())
            if self.lang == "EN":
                label = ACTION_LABELS_EN.get(action_id, label)
            names.append(label)
        return names

    def _reopen_drift_flash_card(self) -> None:
        action_ids = getattr(self, "_last_drift", [])
        if action_ids:
            self._show_drift_flash_card(action_ids, self.profile)

    def _show_drift_flash_card(self, action_ids: list[str], profile: str) -> None:
        if self._drift_flash_card is not None:
            self._drift_flash_card.deleteLater()

        card = QFrame(self, objectName="driftFlashCard")
        card.setFixedWidth(380)
        card_background = "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #132b45,stop:1 #0a1728)" if self.dark_mode else "#ffffff"
        card_text = "#e2e8f0" if self.dark_mode else "#1e293b"
        card.setStyleSheet(f"""
            QFrame#driftFlashCard {{
                background: {card_background};
                border: 2px solid #f59e0b;
                border-radius: 14px;
            }}
            QLabel {{
                color: {card_text};
                background: transparent;
                border: none;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(9)

        header = QHBoxLayout()
        title = QLabel(self.tr("⚠ SETARE MODIFICATĂ", "⚠ SETTING CHANGED"))
        title.setStyleSheet("font-weight: 800; color: #fbbf24;")
        header.addWidget(title, 1)
        dismiss = QPushButton("×")
        dismiss.setFixedSize(26, 26)
        dismiss.setToolTip(self.tr("Închide notificarea", "Dismiss notification"))
        dismiss.clicked.connect(self._hide_drift_flash_card)
        header.addWidget(dismiss)
        layout.addLayout(header)

        detail = QLabel(
            self.tr(
                "Windows a schimbat următoarele optimizări:",
                "Windows changed these optimizations:",
            )
            + "\n"
            + "\n".join(f"• {name}" for name in self._drift_action_names(action_ids))
        )
        detail.setWordWrap(True)
        layout.addWidget(detail)

        restore = QPushButton(
            "⟲  " + self.tr("Restaurează optimizarea", "Restore optimization"),
            objectName="actionPillBtn",
        )
        restore.setProperty("driftRestoreButton", True)
        restore.setToolTip(
            self.tr(
                "Reaplică doar optimizările listate.",
                "Reapply only the listed optimizations.",
            )
        )
        restore.clicked.connect(
            lambda _checked=False, p=profile, ids=action_ids[:], button=restore:
                self._restore_drifted_settings(p, ids, button)
        )
        layout.addWidget(restore)

        self._drift_flash_card = card
        card.adjustSize()
        card.move(max(12, self.width() - card.width() - 18), 48)
        card.raise_()
        card.show()
        self._drift_flash_timer.start()

    def _hide_drift_flash_card(self) -> None:
        self._drift_flash_timer.stop()
        if self._drift_flash_card is not None:
            self._drift_flash_card.hide()

    def _restore_drifted_settings(
        self,
        profile: str,
        action_ids: list[str],
        button: QPushButton,
    ) -> None:
        if self.running:
            self.statusBar().showMessage(
                self.tr("Așteaptă finalizarea optimizării curente.", "Wait for the current optimization to finish."),
                5000,
            )
            return

        button.setEnabled(False)
        button.setText("⏳ " + self.tr("Se restaurează...", "Restoring..."))
        self._drift_flash_timer.stop()

        def restored(result: object) -> None:
            details = " | ".join(str(item) for item in result) if isinstance(result, list) else str(result)
            self.statusBar().showMessage(
                self.tr(
                    f"Optimizările modificate au fost reaplicate: {details}",
                    f"Changed optimizations have been reapplied: {details}",
                ),
                8000,
            )
            self._hide_drift_flash_card()
            QTimer.singleShot(500, self.monitor_optimizations)

        def failed(error: str) -> None:
            button.setEnabled(True)
            button.setText("⟲  " + self.tr("Restaurează optimizarea", "Restore optimization"))
            self.statusBar().showMessage(
                self.tr(f"Restaurarea optimizării a eșuat: {error}", f"Could not restore optimization: {error}"),
                10000,
            )

        self.run_background_task(
            lambda: apply_profile(profile, action_ids),
            restored,
            silent=True,
            on_failed=failed,
        )

    def run_maintenance(self) -> None:
        if self._maintenance_running or self.running:
            return
        self._maintenance_running = True
        self._maintenance_thread = QThread(self)
        self._maintenance_worker = MaintenanceWorker()
        self._maintenance_worker.moveToThread(self._maintenance_thread)
        self._maintenance_thread.started.connect(self._maintenance_worker.run)
        self._maintenance_worker.finished.connect(self._maintenance_finished)
        self._maintenance_worker.failed.connect(self._maintenance_failed)
        self._maintenance_worker.finished.connect(self._maintenance_thread.quit)
        self._maintenance_worker.failed.connect(self._maintenance_thread.quit)
        self._maintenance_thread.finished.connect(self._maintenance_worker.deleteLater)
        self._maintenance_thread.finished.connect(self._maintenance_thread_finished)
        self._maintenance_thread.start()

    @Slot(str)
    def _maintenance_finished(self, result: str) -> None:
        self.settings.setValue("maintenance/last_run", time.time())
        self.settings.sync()
        self.statusBar().showMessage(result, 6000)

    @Slot(str)
    def _maintenance_failed(self, error: str) -> None:
        self.statusBar().showMessage(
            self.tr(f"Întreținerea a eșuat: {error}", f"Maintenance failed: {error}"),
            10000,
        )

    @Slot()
    def _maintenance_thread_finished(self) -> None:
        self._maintenance_running = False
        self._maintenance_worker = None
        self._maintenance_thread = None

    def show_from_tray(self) -> None:
        self.show()
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def exit_from_tray(self) -> None:
        self._allow_close = True
        if hasattr(self, "tray_icon"):
            self.tray_icon.hide()
        self.close()

    def _running_worker_threads(self) -> list[QThread]:
        threads: list[QThread] = []
        thread_attributes = (
            "_background_task_thread",
            "_maintenance_thread",
            "worker_thread",
            "_winget_worker_thread",
            "_winget_detect_thread",
            "_hardware_monitor_worker",
            "_stutter_worker",
        )
        for attr in thread_attributes:
            thread = getattr(self, attr, None)
            if thread is not None and thread.isRunning() and thread not in threads:
                threads.append(thread)

        for collection_attr in ("_active_winget_workers", "_active_bg_workers"):
            for item in getattr(self, collection_attr, []):
                thread = item[0]
                if thread is not None and thread.isRunning() and thread not in threads:
                    threads.append(thread)
        return threads

    def _wait_for_workers_before_exit(self) -> None:
        timer = getattr(self, "_shutdown_wait_timer", None)
        if timer is not None and timer.isActive():
            return

        for child_timer in self.findChildren(QTimer):
            child_timer.stop()
        for thread in self._running_worker_threads():
            thread.quit()

        self._closing_after_animation = False
        self.setWindowOpacity(1.0)
        if not self.isVisible():
            self.show()
            self.showNormal()
            self.raise_()
            self.activateWindow()
        self.statusBar().showMessage(
            self.tr(
                "Se așteaptă terminarea operațiilor active înainte de închidere...",
                "Waiting for active operations to finish before closing...",
            )
        )

        self._shutdown_wait_timer = QTimer(self)
        self._shutdown_wait_timer.setInterval(100)
        self._shutdown_wait_timer.timeout.connect(self._finish_exit_when_workers_stop)
        self._shutdown_wait_timer.start()

    def _finish_exit_when_workers_stop(self) -> None:
        if self._running_worker_threads():
            return
        self._shutdown_wait_timer.stop()
        self._allow_close = True
        self.close()

    def _cleanup_threads_on_close(self) -> None:
        self.stop_hardware_monitor()
        self.stop_stutter_diagnostics()
        for timer in self.findChildren(QTimer):
            timer.stop()
        for th_attr in ("_background_task_thread", "_maintenance_thread", "worker_thread", "_winget_worker_thread", "_winget_detect_thread", "_hardware_monitor_worker", "_stutter_worker"):
            try:
                th = getattr(self, th_attr, None)
                if th is not None and hasattr(th, "isRunning") and th.isRunning():
                    th.quit()
                    th.wait(300)
            except Exception:
                pass
        for item in getattr(self, "_active_winget_workers", []):
            try:
                th = item[0]
                if th is not None and th.isRunning():
                    th.quit()
                    th.wait(300)
            except Exception:
                pass
        for item in getattr(self, "_active_bg_workers", []):
            try:
                th = item[0]
                if th is not None and th.isRunning():
                    th.quit()
                    th.wait(300)
            except Exception:
                pass

    def keyPressEvent(self, event: Any) -> None:
        if hasattr(self, "_intro_advance_timer") and self._intro_advance_timer and self._intro_advance_timer.isActive():
            self._finish_intro()
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: Any) -> None:
        if hasattr(self, "_intro_advance_timer") and self._intro_advance_timer and self._intro_advance_timer.isActive():
            self._finish_intro()
            event.accept()
            return
        super().mousePressEvent(event)

    def _animate_window_opacity(
        self,
        start: float,
        end: float,
        duration: int,
        on_finished: Callable[[], None] | None = None,
    ) -> None:
        current = self._window_opacity_animation
        if current is not None:
            current.stop()
            current.deleteLater()

        self.setWindowOpacity(start)
        animation = QPropertyAnimation(self, b"windowOpacity", self)
        animation.setDuration(duration)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._window_opacity_animation = animation

        def finish() -> None:
            if self._window_opacity_animation is not animation:
                return
            self._window_opacity_animation = None
            animation.deleteLater()
            if on_finished is not None:
                on_finished()

        animation.finished.connect(finish)
        animation.start()

    def _finish_window_state_transition(self) -> None:
        self._window_state_transition = False

    def minimize_animated(self) -> None:
        if self._window_state_transition or self.isMinimized():
            return
        self._window_state_transition = True
        self._animate_window_opacity(
            self.windowOpacity(),
            0.0,
            120,
            self._minimize_after_fade,
        )

    def _minimize_after_fade(self) -> None:
        self.showMinimized()
        self._window_state_transition = False

    def toggle_window_maximized(self) -> None:
        if self._window_state_transition:
            return
        self._window_state_transition = True
        self.setWindowOpacity(0.0)
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._animate_window_opacity(
            0.0,
            1.0,
            160,
            self._finish_window_state_transition,
        )

    def _snap_to_top_if_needed(self, global_pos: QPoint) -> bool:
        screen = QApplication.screenAt(global_pos)
        if screen is None or global_pos.y() > screen.geometry().top() + 8:
            return False
        if not self.isMaximized():
            self.showMaximized()
        return True

    def close_animated(self) -> None:
        if self._closing_after_animation:
            return
        self._closing_after_animation = True
        self._window_state_transition = True
        self._animate_window_opacity(
            self.windowOpacity(),
            0.0,
            140,
            self._close_after_fade,
        )

    def _close_after_fade(self) -> None:
        self._window_state_transition = False
        self.close()
        if self.background_mode and self._booster_enabled and not self._allow_close:
            self.setWindowOpacity(1.0)
        self._closing_after_animation = False

    def changeEvent(self, event: Any) -> None:
        if event.type() == event.Type.WindowStateChange:
            if hasattr(self, "custom_title_bar") and self.custom_title_bar:
                self.custom_title_bar.btn_max.set_maximized(self.isMaximized())
            was_minimized = self._window_was_minimized
            self._window_was_minimized = self.isMinimized()
            if (
                was_minimized
                and not self._window_was_minimized
                and not self._window_state_transition
            ):
                self._window_state_transition = True
                self._animate_window_opacity(
                    0.0,
                    1.0,
                    160,
                    self._finish_window_state_transition,
                )
        super().changeEvent(event)

    def nativeEvent(self, eventType: Any, message: Any) -> tuple[bool, int]:
        if sys.platform.startswith("win") and message:
            try:
                import ctypes
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                WM_NCHITTEST = 0x0084
                WM_NCLBUTTONDOWN = 0x00A1
                WM_NCLBUTTONDBLCLK = 0x00A3
                WM_EXITSIZEMOVE = 0x0232
                if msg.message == WM_NCLBUTTONDOWN:
                    self._native_titlebar_drag = msg.wParam == 2
                elif msg.message == WM_EXITSIZEMOVE and self._native_titlebar_drag:
                    self._native_titlebar_drag = False
                    frame = self.frameGeometry()
                    screen = QApplication.screenAt(frame.center())
                    if screen is not None and frame.top() <= screen.geometry().top() + 8:
                        if not self.isMaximized():
                            self.showMaximized()
                    return False, 0
                if msg.message == WM_NCLBUTTONDBLCLK and msg.wParam == 2:
                    self.toggle_window_maximized()
                    return True, 0
                if msg.message == WM_NCHITTEST:
                    x = ctypes.c_short(msg.lParam & 0xFFFF).value
                    y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
                    local_pos = self.mapFromGlobal(QPoint(x, y))
                    border = 7
                    w = self.width()
                    h = self.height()

                    # Only allow border resize if not maximized
                    if not self.isMaximized():
                        # Corners
                        if local_pos.x() < border and local_pos.y() < border:
                            return True, 13  # HTTOPLEFT
                        if local_pos.x() > w - border and local_pos.y() < border:
                            return True, 14  # HTTOPRIGHT
                        if local_pos.x() < border and local_pos.y() > h - border:
                            return True, 16  # HTBOTTOMLEFT
                        if local_pos.x() > w - border and local_pos.y() > h - border:
                            return True, 17  # HTBOTTOMRIGHT

                        # Edges
                        if local_pos.x() < border:
                            return True, 10  # HTLEFT
                        if local_pos.x() > w - border:
                            return True, 11  # HTRIGHT
                        if local_pos.y() < border:
                            return True, 12  # HTTOP
                        if local_pos.y() > h - border:
                            return True, 15  # HTBOTTOM

                    # Title bar area
                    if hasattr(self, "custom_title_bar") and self.custom_title_bar and self.custom_title_bar.isVisible():
                        if local_pos.y() <= self.custom_title_bar.height():
                            child = self.custom_title_bar.childAt(self.custom_title_bar.mapFromParent(local_pos))
                            if isinstance(child, QPushButton):
                                return False, 0
                            return True, 2  # HTCAPTION
            except Exception:
                pass

        return super().nativeEvent(eventType, message)

    def closeEvent(self, event: Any) -> None:
        if not self._allow_close and not self._closing_after_animation:
            event.ignore()
            self.close_animated()
            return
        self.stop_hardware_monitor()
        self.stop_stutter_diagnostics()
        keep_running_in_tray = (
            getattr(self, "background_mode", False)
            and getattr(self, "_booster_enabled", False)
        )
        if (
            (not keep_running_in_tray or self._allow_close)
            and self._running_worker_threads()
        ):
            event.ignore()
            self._wait_for_workers_before_exit()
            return
        if keep_running_in_tray and not self._allow_close:
            event.ignore()
            self.hide()
            if hasattr(self, "tray_icon") and self.tray_icon.isVisible():
                self.tray_icon.showMessage(
                    "VATRIXTweaker",
                    self.tr("Aplicația continuă să ruleze în System Tray.", "The app continues running in the System Tray."),
                    QSystemTrayIcon.MessageIcon.Information,
                    3000,
                )
            return
        if (
            getattr(self, "background_mode", False)
            and not getattr(self, "_booster_enabled", False)
        ):
            self._cleanup_threads_on_close()
            if hasattr(self, "tray_icon"):
                self.tray_icon.hide()
            event.accept()
            self.deleteLater()
            return
        self._cleanup_threads_on_close()
        if hasattr(self, "tray_icon"):
            self.tray_icon.hide()
        event.accept()
        QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("VATRIXTweaker")
    app.setQuitOnLastWindowClosed(True)
    window = VATRIXTweaker()
    window.showMaximized()
    sys.exit(app.exec())

WinTweaker = VATRIXTweaker
