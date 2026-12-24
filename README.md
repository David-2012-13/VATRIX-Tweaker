# VATRIXTweaker 1.4

Tune Windows for gaming, keep an eye on system load, and investigate stutters with practical diagnostics and reversible settings. VATRIXTweaker can help reduce unnecessary background activity, but results depend on your PC and it does not promise a specific FPS or 1% low improvement.

<!-- Replace the release owner/repository and VirusTotal SHA-256 placeholders before publishing. -->
[![Download Latest Release (v1.4)](https://img.shields.io/badge/Download-Latest%20Release%20v1.4-2ea44f?style=for-the-badge)](https://github.com/YOUR_GITHUB_OWNER/VATRIXTweaker/releases/latest)
[![VirusTotal Scan](https://img.shields.io/badge/VirusTotal-Scan%20Release-394EFF?style=for-the-badge&logo=virustotal)](https://www.virustotal.com/gui/file/YOUR_RELEASE_SHA256)

## Main Features

| Feature | What it does |
| --- | --- |
| **Live Hardware Monitor** | Displays CPU and per-core usage, memory use, and disk read/write activity. Additional sensor readings are available when the hardware sensor helper and the sensor are supported. |
| **Stutter Detective** | Keeps a rolling 60-second sample buffer in memory. Capture a stutter to collect 10 more samples and review CPU load, the busiest CPU core, RAM pressure, disk activity, and possible background-process suspects. |
| **Hardware-aware profiles** | Includes Low-end PC, Gaming PC, Office PC, Custom, and a Pre-2010 laptop profile. Hardware recommendations use detected system information to suggest relevant actions. |
| **Optimization categories** | Select individual Windows tweaks across CPU & power, GPU & drivers, RAM & processes, Network, Storage & cleanup, Apps & startup, and Windows & interface. |
| **History & one-click Revert** | Review recent optimization runs and restore supported registry changes from a run. Revert skips values that have changed since the tweak was applied. |
| **Auto-Game Booster and System Tray** | When enabled, detects supported or user-configured game processes, temporarily enables Windows Game Mode and turns off background Game DVR capture. Optional per-game priority changes can be configured. The booster attempts to restore saved Windows settings and process priorities when it stops or no game remains. The app can remain available in the system tray. |
| **Dark and Light themes** | Switch between the two interface themes; the selection is saved locally. |
| **Windows management tools** | Includes startup and installed-app management, a WinGet app catalog, service controls, a read-only storage analyzer, and a Windows repair assistant for checks and confirmed SFC/DISM repairs. |

### Stutter Detective: what it can and cannot tell you

The report points out resource pressure and processes that may be worth checking. These are clues, not proof that a process caused a stutter. Stutter Detective does not measure FPS, frame times, GPU load, temperatures, or network latency directly, so it cannot confirm or calculate 1% lows.

## Installation and Quick Start

1. Download `VATRIXTweaker_WebView.exe` from the [latest release](https://github.com/YOUR_GITHUB_OWNER/VATRIXTweaker/releases/latest).
2. Start the app. If Microsoft Edge WebView2 Runtime is missing, VATRIXTweaker offers to open Microsoft's download page. Install the runtime and start the app again.
3. Right-click the executable, choose **Run as Administrator**, and approve the Windows UAC prompt. Review the selected tweaks before applying them.

**Requirements:** Windows 10 or Windows 11, 64-bit. WebView2 Runtime is required for the WebView interface. WinGet features also require Microsoft's App Installer/WinGet; the app provides setup guidance if it is unavailable.

### Build from source

From the project directory, run:

```bat
build_webview.bat
```

The script installs the WebView build dependencies and creates `dist\VATRIXTweaker_WebView.exe`.

## Safety and Transparency

- **Open source:** The complete VATRIXTweaker-authored source is 100% open source under the MIT license. Third-party components keep their own licenses and notices; see `LICENSE.txt` and `hardware_monitor_helper\licenses\`.
- **Per-run Revert:** History records optimization runs. Revert can restore supported registry values and skips values changed after the run. App removals, file cleanup, service changes, and other external actions cannot all be undone automatically.
- **Local diagnostics:** Stutter samples are held in memory while the app runs; capture data is not written to a diagnostic file.
- **Review before applying:** Some advanced tweaks can change Windows security or service settings. Read the selected actions and confirm any high-impact operation. Presets do not remove Microsoft Defender, the firewall, or Windows Update.
- **SmartScreen:** The release executable is not signed with a paid, trusted public code-signing certificate, so Windows SmartScreen may show a warning, especially on a first download. Only continue if the file came from the official project release and you have checked the VirusTotal result for that exact release. To proceed, select **More info** and then **Run anyway**.
- **No FPS promises:** Windows tweaks can change background load or responsiveness, but their effects vary by hardware, drivers, games, and workload. VATRIXTweaker does not guarantee higher FPS or better 1% lows.
