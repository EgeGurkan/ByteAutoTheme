# 🌗 ByteAutoTheme

**Automatic light and dark mode switching**

ByteAutoTheme makes it easy to keep your Windows desktop comfortable throughout the day. Switch between light and dark mode whenever you want, set your own schedule, or let the app follow sunrise and sunset in your city.

You can also change wallpapers, adjust screen colors, and prevent theme changes from interrupting games or other activities — all from a simple desktop app.

## ✨ Features

- **Automatic theme switching** — Choose specific times or use local sunrise and sunset. Manual switching is always available.
- **Customize what changes** — Control Windows and app themes separately, with optional accent colors, touch keyboard settings, and color filters.
- **Light and dark wallpapers (static & live)** — Pick a different wallpaper for each mode using static images (`PNG`, `JPG`, `BMP`, `WEBP`), animated **GIF**, video (**MP4**, **MKV**, **AVI**, **WEBM**), or **Wallpaper Engine** (`project.json` / `.pkg`) packages.
- **Live wallpaper controls** — Set an FPS limit (`Original`, `15`, `24`, `30`, `45`, `60 FPS`), toggle audio on or off, choose fit modes (`Fill`, `Fit`, `Stretch`, `Tile`, `Span`, `Center`), configure per-monitor settings, and automatically pause only the monitor running a fullscreen app or game.
- **Wallpaper Engine `.pkg` & `project.json` support** — Video, GIF, image, and `.pkg` packages (including embedded MP4/PNG/JPG/RGBA/DXT `.tex` media) are extracted and applied directly inside ByteAutoTheme without needing Wallpaper Engine installed. Interactive web/shader scenes without extractable media fall back to Wallpaper Engine when installed.
- **Keyboard light** — Turn the keyboard backlight on or off and automate it (on supported hardware).
- **Windows theme files** — Use your own `.theme` files for a more personalized setup.
- **Comfortable screen colors** — Adjust color temperature and dimming for daytime or nighttime, with smooth transitions and a daily preview graph.
- **Per-monitor adjustments** — Detect connected displays and set individual color temperature adjustments, dimming, and RGB tint levels for each supported monitor.
- **Smart pause options** — Delay automatic switches while certain apps are running, GPU usage is high, or you're actively using your PC.
- **Runs in the background** — Single-click the system tray icon to open the window, use the themed right-click menu for quick actions, launch with Windows, and enable optional notifications.
- **English and Turkish interface** — Choose your preferred language and app appearance.

## 💻 Requirements

- **Windows 10 or Windows 11**
- **Python 3.10 or newer** if running the source code
- An internet connection is only needed when searching for cities not included in the app's built-in list.

## 🚀 Getting Started

### Download the Windows executable

Download **`ByteAutoTheme.exe`** from the [Releases page](https://github.com/EgeGurkan/ByteAutoTheme/releases) and run it.

### Run from source

1. Download this repository using **Code → Download ZIP**, then extract it to a folder.
2. Install [Python](https://www.python.org/downloads/) if you don't already have it.
3. Open **PowerShell** or **Command Prompt** in the extracted folder.
4. Install the required packages, then run the script:

   ```
   py -m pip install PySide6 psutil astral tzdata imageio-ffmpeg pillow
   py "Byte Auto Theme.py"
   ```

The project includes the Python application, its icon, and Windows version metadata (`version_info.txt`). No separate configuration file is needed.

### Build a Windows executable

If you prefer a standalone `.exe`, you can build one from the source:

```
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name "ByteAutoTheme" --icon "ByteAutoTheme.ico" --version-file "version_info.txt" --collect-all tzdata --collect-all astral --collect-data imageio_ffmpeg --hidden-import PIL.Image --hidden-import PIL.DdsImagePlugin "Byte Auto Theme.py"
```

Your executable will be created at **`dist\ByteAutoTheme.exe`**.

## 🛠️ How to Use

Once ByteAutoTheme is open, you'll find six main sections:

| Section | What it does |
| --- | --- |
| **Quick Settings** | Switch between light and dark mode instantly. |
| **Automation** | Choose manual, scheduled, or sunrise/sunset switching. |
| **Conditions** | Pause automatic changes while gaming, using selected apps, or actively working. |
| **Personalization** | Choose static/live wallpapers (FPS, audio, fit modes, per-monitor rules), Windows themes, keyboard light, and system appearance options. |
| **Screen** | Set screen warmth, dimming, and individual monitor color adjustments. |
| **General** | Manage startup, notifications, language, and system tray behavior. |

**A simple setup:** Open **Automation**, choose **Sunrise / Sunset**, and select your city. Then visit **Personalization** to choose what should change when the mode switches. You can enable screen adjustments separately in **Screen**.

Your preferences are saved automatically.

## 📌 Good to Know

- **Closing the window doesn't exit the app.** ByteAutoTheme continues running in the background. Use **Exit Completely** from the app or system tray when you want to stop it.
- **Multi-monitor color controls depend on your hardware.** HDR, mirrored displays, some graphics drivers, or Windows Night Light may limit independent color adjustments.
- **Sunrise and sunset times** are calculated for your selected city. Common Turkish cities are available offline; searching for other cities may require internet access.
- **Live wallpapers and codecs:** Most videos play directly via Qt's built-in FFmpeg backend. Formats needing extra codecs (such as VP8/VP9 `.webm`) are automatically converted once in the background and cached in `%LOCALAPPDATA%\ByteAutoTheme\cache` for instant playback on subsequent runs.
- **Wallpaper Engine `.pkg` packages:** ByteAutoTheme extracts playable video, GIF, or `.tex` background media directly from `.pkg` files (cached in `%LOCALAPPDATA%\ByteAutoTheme\cache`) with no Wallpaper Engine installation required. Purely interactive web/shader scenes fall back to Wallpaper Engine if installed.
- **Settings are stored locally** in your Windows user settings. No account or cloud service is required for normal use.

## 🤝 Feedback and Contributions

Found a bug or have an idea for an improvement? Feel free to [open an issue](https://github.com/EgeGurkan/ByteAutoTheme/issues). Suggestions and contributions are welcome.

## ⚖️ Disclaimer

- ByteAutoTheme is an independent, non-commercial hobby project. It is **not affiliated with, endorsed by or sponsored by Microsoft Corporation** or any hardware, display or graphics-driver manufacturer. "Windows" and other product names are trademarks of their respective owners and are used only to describe compatibility.
- The app changes Windows personalization settings, wallpapers, display color/gamma values, startup entries and, on supported hardware, keyboard backlight settings. These changes are made **at your own risk**. Results depend on your hardware, drivers and Windows version.
- Sunrise and sunset times are calculated estimates and may not be exact. City search uses the third-party Open-Meteo geocoding service when needed, subject to that service's terms.
- The software is provided **"as is", without warranty of any kind**, express or implied. To the maximum extent permitted by law, the author is not liable for any damages, data loss, system instability or other liability arising from the use of this software. Keep backups of anything you consider important.

## 📜 License

Released under the [MIT License](LICENSE) © 2026 ByteAutoTheme Contributors.
