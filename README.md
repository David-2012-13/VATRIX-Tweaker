<p align="center">
  <img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:0A2342,50:0B8EC7,100:9D4EDD&height=190&section=header&text=VATRIXTweaker%20v1.3&fontSize=42&fontColor=FFFFFF&animation=fadeIn&fontAlignY=38&desc=Windows%20Gaming%20Tweaker&descAlignY=60&descSize=18" alt="Animated gradient banner for VATRIXTweaker v1.3" />
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=20&pause=1100&color=58A6FF&center=true&vCenter=true&width=780&height=50&lines=Tune+Windows+for+gaming;Monitor+hardware+live;Investigate+game+stutters" alt="Animated VATRIXTweaker feature tagline" />
</p>

<p align="center">
  <a href="https://github.com/David-2012-13/VATRIX-Tweaker/releases/download/v1.3/VATRIXTweaker.exe">
    <img src="https://img.shields.io/badge/Download-v1.3-2ea44f?style=for-the-badge" alt="Download VATRIXTweaker v1.3" />
  </a>
  <a href="https://www.virustotal.com/gui/file/c194818b573146867aa0908af26156d5f87794e69ee02da92734816d9b4a8702">
    <img src="https://img.shields.io/badge/VirusTotal-Scan-394EFF?style=for-the-badge&logo=virustotal" alt="VirusTotal scan for the v1.3 release" />
  </a>
</p>

VATRIXTweaker v1.3 brings Windows tuning and practical system diagnostics together in one app. It can help reduce unnecessary background activity and make Windows feel more responsive, but results vary by PC and it does not promise a specific FPS or 1% low improvement.

## Main Features

| Feature | What it does |
| --- | --- |
| **Live Hardware Monitor** | Shows live graphs and available hardware readings through LibreHardwareMonitor, with Windows readings as a fallback when needed. |
| **Stutter Detective** | Keeps a local 60-second sample buffer and adds 10 seconds after you capture a stutter. It reviews CPU, RAM, disk activity, and possible background-process suspects. These are clues, not proof that a process caused a hitch. |
| **Optimization categories** | Offers tweaks for CPU, GPU, RAM, Windows, networking, storage, gaming, security, and peripherals. Choose the settings you want to apply. |
| **PC profiles** | Includes Low-end PC, Gaming PC, and Office PC profiles to group relevant Windows settings. |
| **History & Revert** | Keeps a record of optimization runs and can restore supported settings from a run. Revert does not automatically undo every action, such as file cleanup, app removal, or service changes. |
| **System Tray & Game Booster** | Can stay available in the system tray, run periodic maintenance, and activate Game Booster when a game starts. |
| **Animated interface** | Uses animated page transitions, a fade when changing themes, smooth scrolling, and animated hover and selection states. Switch between Dark and Light themes. |
| **Windows tools** | Includes WinGet, startup management, installed-app management, and Windows service controls. |

### Stutter Detective limits

Stutter Detective helps point out CPU, memory, disk, and process activity that may be worth checking. It does not directly measure FPS, frame times, GPU load, temperatures, or network latency, so it cannot confirm the cause of a stutter or calculate 1% lows.

## Installation and Quick Start

1. Download **[VATRIXTweaker.exe](https://github.com/David-2012-13/VATRIX-Tweaker/releases/download/v1.3/VATRIXTweaker.exe)** from the v1.3 release.
2. Right-click the file and choose **Run as Administrator**, then approve the Windows UAC prompt.
3. Choose a profile or review the individual tweaks, then apply the settings you want. Open Stutter Detective if you want to investigate a hitch.

## Safety and Transparency

- **Open source:** The project source is published under the MIT License. See [LICENSE.txt](LICENSE.txt).
- **Local diagnostics:** Hardware readings and Stutter Detective samples are used locally by the app. The 60-second sample buffer is kept in memory while the app runs.
- **Revert limits:** Revert restores supported saved Windows settings. It cannot automatically reverse every cleanup, app removal, service operation, or other system action.
- **SmartScreen:** Windows SmartScreen may show a warning because the release executable does not have a paid, publicly trusted code-signing certificate. Download the file from this official release, then select **More info** -> **Run anyway** if you want to continue.
- **No FPS promises:** Results depend on your hardware, drivers, games, and workload. VATRIXTweaker does not guarantee higher FPS or improved 1% lows.

---

<p align="center"><sub>VATRIXTweaker v1.3 | Windows tuning and diagnostics for gamers</sub></p>
