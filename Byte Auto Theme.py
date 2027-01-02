# -*- coding: utf-8 -*-
"""ByteAutoTheme | Windows 10/11 | PySide6 + psutil + astral + tzdata.

All application preferences: HKCU\\Software\\ByteAutoTheme.
There is no settings JSON, backup subsystem, extra launcher, or console window
when launched with pythonw.exe / a PyInstaller --windowed executable.
"""
from __future__ import annotations

import ctypes
import datetime as datetime
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import unicodedata
import uuid
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

# Support #
# Update Python # py -m pip install --upgrade pip
# Install Components # py -m pip install --upgrade PySide6 psutil astral tzdata imageio-ffmpeg pillow pyinstaller
# Compile # py -m PyInstaller --noconfirm --clean --onefile --windowed --name "ByteAutoTheme" --icon "ByteAutoTheme.ICO" --version-file "version_info.txt" --collect-all tzdata --collect-all astral --collect-data imageio_ffmpeg --hidden-import PIL.Image --hidden-import PIL.DdsImagePlugin "Byte Auto Theme.py"

import psutil
from astral import LocationInfo
from astral.sun import sun
from PySide6.QtCore import (Qt, QEasingCurve, QLocale, QObject, QPointF, QRect, QRectF, QSize,
                            QThread, QTime, QTimer, QUrl, QVariantAnimation, Signal)
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QMovie, QPainter, QPainterPath, QPen, QPixmap
try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
    QT_MULTIMEDIA_OK = True
except ImportError:
    QAudioOutput = QMediaPlayer = QVideoSink = None
    QT_MULTIMEDIA_OK = False
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QColorDialog, QDialog, QFileDialog, QScrollArea,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMenu, QProgressBar, QPushButton, QSlider, QSpinBox, QStackedWidget,
    QSystemTrayIcon, QTimeEdit, QVBoxLayout, QWidget, QGraphicsOpacityEffect,
)

WINDOWS = sys.platform == "win32"
if WINDOWS:
    import winreg
    os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")

APP = "ByteAutoTheme"  # registry / startup identifier, do not rename
DISPLAY_NAME = "Byte Auto Theme"  # name shown in the system tray
SETTINGS_KEY = r"Software\ByteAutoTheme"
PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
DWM = r"Software\Microsoft\Windows\DWM"
TOUCH = r"Software\Microsoft\TabletTip\1.7"
COLOR_FILTER = r"Software\Microsoft\ColorFiltering"
STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

DEFAULTS = {
    "schedule_kind": "manual", "light_time": "07:00", "dark_time": "19:00",
    "city": "", "city_confirmed": False, "latitude": 41.0082,
    "longitude": 28.9784, "timezone": "Europe/Istanbul",
    "windows_mode": True, "app_mode": True, "title_accent": False,
    "taskbar_accent": False, "touch_theme": False, "color_filter": False,
    "wallpaper_enabled": False, "wallpaper_light": "", "wallpaper_dark": "",
    "wallpaper_same": False,
    "wallpaper_fps": 30, "wallpaper_audio": False, "wallpaper_fit": "fill",
    "wallpaper_pause_fullscreen": True, "wallpaper_monitors": "{}",
    "theme_enabled": False, "theme_light": "", "theme_dark": "",
    "game_guard": False, "gpu_threshold": 30, "gpu_interval": 6,
    "apps_guard": False, "blocked_apps": "", "idle_guard": False,
    "idle_minutes": 5, "startup": False, "notify": True,
    "hide_tray": False, "language": "system", "ui_theme": "auto",
    "screen_enabled": False, "screen_auto": True,
    "screen_day_kelvin": 6500, "screen_night_kelvin": 3800,
    "screen_manual_kelvin": 4500, "screen_night_dim": 12,
    "screen_transition": 90, "screen_follow_theme": True,
    "monitor_profiles": "{}",
    "kbd_on": False, "kbd_power": 75, "kbd_schedule": "manual",
    "kbd_on_time": "19:00", "kbd_off_time": "07:00",
}

# Explicit local matches work without networking, including dotted/dotless I.
TR_CITIES = {
    "istanbul": ("İstanbul", 41.0082, 28.9784),
    "ankara": ("Ankara", 39.9334, 32.8597),
    "izmir": ("İzmir", 38.4237, 27.1428),
    "bursa": ("Bursa", 40.1885, 29.0610),
    "antalya": ("Antalya", 36.8969, 30.7133),
    "adana": ("Adana", 37.0000, 35.3213),
    "konya": ("Konya", 37.8746, 32.4932),
    "gaziantep": ("Gaziantep", 37.0662, 37.3833),
    "mersin": ("Mersin", 36.8121, 34.6415),
    "kayseri": ("Kayseri", 38.7225, 35.4875),
    "eskisehir": ("Eskişehir", 39.7667, 30.5256),
    "diyarbakir": ("Diyarbakır", 37.9144, 40.2306),
    "samsun": ("Samsun", 41.2867, 36.3300),
    "trabzon": ("Trabzon", 41.0027, 39.7168),
    "erzurum": ("Erzurum", 39.9043, 41.2679),
    "malatya": ("Malatya", 38.3552, 38.3095),
    "sakarya": ("Sakarya", 40.7569, 30.3781),
    "kocaeli": ("Kocaeli", 40.7654, 29.9408),
    "tekirdag": ("Tekirdağ", 40.9781, 27.5117),
    "edirne": ("Edirne", 41.6772, 26.5559),
    "hatay": ("Hatay", 36.2021, 36.1602),
    "denizli": ("Denizli", 37.7765, 29.0864),
    "mugla": ("Muğla", 37.2153, 28.3636),
    "balikesir": ("Balıkesir", 39.6484, 27.8826),
    "manisa": ("Manisa", 38.6191, 27.4289),
    "ordu": ("Ordu", 40.9862, 37.8797),
    "rize": ("Rize", 41.0201, 40.5234),
    "van": ("Van", 38.4891, 43.4089),
    "sanliurfa": ("Şanlıurfa", 37.1674, 38.7955),
    "kahramanmaras": ("Kahramanmaraş", 37.5753, 36.9228),
    "afyonkarahisar": ("Afyonkarahisar", 38.7569, 30.5387),
    "canakkale": ("Çanakkale", 40.1467, 26.4086),
    "kutahya": ("Kütahya", 39.4242, 29.9833),
    "usak": ("Uşak", 38.6823, 29.4082),
    "bolu": ("Bolu", 40.7395, 31.6116),
    "zonguldak": ("Zonguldak", 41.4564, 31.7987),
    "amasya": ("Amasya", 40.6539, 35.8330),
    "tokat": ("Tokat", 40.3167, 36.5500),
    "corum": ("Çorum", 40.5489, 34.9533),
    "sivas": ("Sivas", 39.7500, 37.0167),
    "elazig": ("Elazığ", 38.6743, 39.2232),
    "kars": ("Kars", 40.6013, 43.0975),
    "igdir": ("Iğdır", 39.9208, 44.0440),
    "yalova": ("Yalova", 40.6550, 29.2769),
}

# Translation keys are unique to the UI; no numbered/duplicated headings.
TEXT = {
    "quick": ("Hızlı Ayarlar", "Quick Settings"),
    "automation": ("Otomasyon", "Automation"),
    "personalization": ("Kişiselleştirme", "Personalization"),
    "system": ("Sistem Alanları", "System Areas"),
    "conditions": ("Geçiş Koşulları", "Conditions"),
    "general": ("Genel", "General"),
    "screen": ("Ekran", "Screen"),
    "system_heading": ("Sistem Alanları", "System Areas"),
    "wallpaper_heading": ("Masaüstü Arka Planı", "Desktop Wallpaper"),
    "theme_heading": ("Windows Tema Dosyası", "Windows Theme File"),
    "short_windows_mode": ("Windows modu", "Windows mode"),
    "short_app_mode": ("Uygulama modu", "App mode"),
    "short_title_accent": ("Başlık / kenarlık rengi", "Title / border accent"),
    "short_taskbar_accent": ("Görev çubuğu rengi", "Taskbar accent"),
    "short_touch_theme": ("Dokunmatik klavye", "Touch keyboard"),
    "short_color_filter": ("Renk filtresi", "Color filter"),
    "screen_enabled": ("Ekran rengini ayarla", "Adjust screen colors"),
    "screen_auto": ("Gün boyunca otomatik değiştir", "Change automatically through the day"),
    "screen_follow_theme": ("Açık/koyu tema ile ekran renklerini eşitle", "Synchronize screen colors with light/dark theme"),
    "monitor_options": ("Monitöre Özel Renk Ayarları…", "Per-Monitor Color Settings…"),
    "monitor_choose": ("Bağlı ekran", "Connected display"),
    "monitor_enabled": ("Bu monitöre renk düzeltmesi uygula", "Apply color correction to this monitor"),
    "monitor_offset": ("Sıcaklık farkı", "Temperature adjustment"),
    "monitor_dim": ("Ek karartma", "Additional dimming"),
    "monitor_red": ("Kırmızı seviyesi", "Red level"),
    "monitor_green": ("Yeşil seviyesi", "Green level"),
    "monitor_blue": ("Mavi seviyesi", "Blue level"),
    "monitor_pick": ("Monitöre renk tonu seç…", "Choose display tint…"),
    "monitor_reset": ("Monitör ayarlarını sıfırla", "Reset display settings"),
    "monitor_close": ("Kapat", "Close"),
    "monitor_empty": ("Bağlı monitör bulunamadı", "No connected display found"),
    "monitor_note": ("Ayarlar seçili ekrana özeldir ve kayıtlı kalır. RGB seviyeleri en fazla %100'dür. HDR, klonlama veya bazı sürücüler bağımsız renk düzeltmesini desteklemeyebilir.",
                     "Settings apply only to the selected display and are saved. RGB levels are at most 100%. HDR, mirrored displays, and some drivers may not support independent correction."),

    "screen_day_kelvin": ("Gündüz sıcaklığı", "Daytime temperature"),
    "screen_night_kelvin": ("Gece sıcaklığı", "Nighttime temperature"),
    "screen_manual_kelvin": ("Sabit sıcaklık", "Fixed temperature"),
    "screen_night_dim": ("Ekran karartma", "Screen dimming"),
    "screen_transition": ("Yumuşak geçiş", "Smooth transition"),
    "screen_now": ("Şimdi: {temp} K · %{dim} karartma", "Now: {temp} K · {dim}% dimming"),
    "screen_off": ("Ekran ayarı kapalı", "Screen adjustment off"),
    "screen_unavailable": ("Ekranların renk ayarı uygulanamadı (HDR veya sürücü kısıtı olabilir)",
                           "Could not adjust displays (HDR or driver restriction may apply)"),
    "screen_monitors": ("Monitörler: {ok}/{total}", "Monitors: {ok}/{total}"),
    "screen_partial": ("Uygulanamayan: {names}", "Not applied: {names}"),
    "screen_note": ("Şehir seçiliyse güneş saatleri, değilse gündüz/gece saatleri kullanılır. HDR veya Gece Işığı etkileyebilir.",
                    "Uses sunrise/sunset when a city is set; otherwise day/night times. HDR or Night light may interfere."),
    "system_ui": ("Sistem temasını izle", "Follow system theme"),
    "ui_theme_tip": ("Arayüz: {now} · Tıkla → {next}", "Interface: {now} · Click → {next}"),
    "light_ui": ("Açık arayüz", "Light interface"),
    "dark_ui": ("Koyu arayüz", "Dark interface"),
    "dark": ("☾  Koyu Mod", "☾  Dark Mode"),
    "light": ("☀  Açık Mod", "☀  Light Mode"),
    "open_windows": ("Windows Kişiselleştirme", "Windows Personalization"),
    "current": ("Windows uygulama teması: {mode}", "Windows app theme: {mode}"),
    "light_word": ("Açık", "Light"),
    "dark_word": ("Koyu", "Dark"),
    "schedule": ("Zamanlama", "Schedule"),
    "manual": ("Manuel", "Manual"),
    "time": ("Saat aralığı", "Time range"),
    "sun": ("Gün doğumu / gün batımı", "Sunrise / sunset"),
    "light_start": ("Gündüz başlangıcı", "Day starts"),
    "dark_start": ("Gece başlangıcı", "Night starts"),
    "city_search": ("Şehir ara", "Search city"),
    "search": ("Ara", "Search"),
    "solar_empty": ("Güneş saatleri için şehir seç.", "Select a city for sunrise and sunset."),
    "solar_result": ("Doğuş {rise}  ·  Batış {set}", "Sunrise {rise}  ·  Sunset {set}"),
    "solar_failed": ("Güneş saatleri hesaplanamadı.", "Sunrise/sunset could not be calculated."),
    "wallpaper_enabled": ("Masaüstü arka planını değiştir", "Change desktop wallpaper"),
    "wallpaper_same": ("Her ikisine de uygula", "Apply to both modes"),
    "wall_pick_light": ("☀  Açık Tema", "☀  Light Mode"),
    "wall_pick_dark": ("☾  Koyu Tema", "☾  Dark Mode"),
    "wall_pick_both": ("Dosya Seç", "Choose File"),
    "wall_light": ("Açık arka plan", "Light wallpaper"),
    "wall_dark": ("Koyu arka plan", "Dark wallpaper"),
    "wallpaper_fps": ("FPS sınırı", "FPS limit"),
    "wallpaper_fps_orig": ("Orijinal", "Original"),
    "wallpaper_audio": ("Ses açık", "Audio on"),
    "wallpaper_fit": ("Yerleşim", "Fit mode"),
    "fit_fill": ("Doldur", "Fill"),
    "fit_fit": ("Sığdır", "Fit"),
    "fit_stretch": ("Uzat", "Stretch"),
    "fit_tile": ("Döşe", "Tile"),
    "fit_span": ("Genişlet (Tüm ekranlar)", "Span (All displays)"),
    "fit_center": ("Ortala", "Center"),
    "fit_default": ("Genel ayarı kullan", "Use global setting"),
    "wallpaper_pause_fullscreen": ("Tam ekranda ilgili monitörü duraklat", "Pause monitor on fullscreen"),
    "wallpaper_monitor_options": ("Monitöre Özel Duvar Kağıdı Ayarları…", "Per-Monitor Wallpaper Settings…"),
    "wallpaper_monitor_enabled": ("Bu monitörde canlı duvar kağıdı etkin", "Enable live wallpaper on this monitor"),
    "wallpaper_monitor_fit": ("Bu monitör için yerleşim", "Fit mode for this monitor"),
    "wallpaper_monitor_note": (
        "Genel yerleşim 'Genişlet' seçiliyse etkin monitörler tek tuvalde birleşir. "
        "Tam ekran uygulama yalnızca bulunduğu monitörü duraklatır.",
        "When global fit is 'Span', enabled monitors share one continuous canvas. "
        "A fullscreen app pauses only the monitor it occupies.",
    ),
    "wallpaper_monitor_reset": ("Monitörü Sıfırla", "Reset Monitor"),
    "choose_wallpaper": ("Duvar kağıdı seç (Resim, GIF, Video, Wallpaper Engine)",
                         "Choose wallpaper (Image, GIF, Video, Wallpaper Engine)"),
    "wallpaper_status_live": ("Canlı duvar kağıdı · {fps} · {audio}", "Live wallpaper · {fps} · {audio}"),
    "wallpaper_status_we": ("Wallpaper Engine üzerinden çalışıyor", "Running via Wallpaper Engine"),
    "wallpaper_status_we_missing": ("Bu sahne/web paketi için Wallpaper Engine kurulu olmalı.",
                                    "Wallpaper Engine must be installed for this scene/web package."),
    "wallpaper_status_converting": ("Video uyumlu formata dönüştürülüyor…", "Converting video to compatible format…"),
    "wallpaper_status_error": ("Medya oynatılamadı veya desteklenmiyor.", "Media could not be played or is unsupported."),
    "wallpaper_audio_on": ("Ses açık", "Audio on"),
    "wallpaper_audio_off": ("Sessiz", "Muted"),
    "theme_enabled": ("Windows tema dosyası kullan (.theme)", "Use Windows theme files (.theme)"),
    "theme_light": ("Açık tema", "Light theme"),
    "theme_dark": ("Koyu tema", "Dark theme"),
    "windows_mode": ("Windows modu (Başlat, görev çubuğu)", "Windows mode (Start, taskbar)"),
    "app_mode": ("Uygulama modu", "App mode"),
    "title_accent": ("Başlık ve pencere kenarlığı vurgu rengi", "Accent on title bars and borders"),
    "taskbar_accent": ("Görev çubuğu vurgu rengi", "Taskbar accent color"),
    "touch_theme": ("Dokunmatik klavye ve giriş teması", "Touch keyboard and input theme"),
    "color_filter": ("Koyu modda renk filtresi", "Color filter in dark mode"),
    "system_tip": ("Renk filtresi Windows'ta seçili filtreyi kullanır.", "Color filter uses the selected Windows filter."),
    "game_guard": ("Yüksek GPU kullanımında geçiş yapma", "Pause switches during high GPU use"),
    "gpu_threshold": ("GPU eşiği", "GPU threshold"),
    "gpu_interval": ("Örnekleme", "Sampling"),
    "gpu_idle": ("GPU izleme kapalı", "GPU monitoring off"),
    "gpu_wait": ("GPU ölçümü bekleniyor", "Waiting for GPU reading"),
    "gpu_unavailable": ("GPU sayacı kullanılamıyor", "GPU counter unavailable"),
    "apps_guard": ("Seçili uygulamalar açıkken geçiş yapma", "Pause while selected apps are running"),
    "apps_hint": ("game.exe, obs64.exe", "game.exe, obs64.exe"),
    "add_app": ("Uygulama Ekle", "Add App"),
    "idle_guard": ("Kullanıcı aktifken geçiş yapma", "Pause while user is active"),
    "idle_minutes": ("Boşta kalma süresi", "Idle time"),
    "startup": ("Windows ile başlat", "Start with Windows"),
    "notify": ("Tema geçişinde bildirim göster", "Notify on theme change"),
    "hide_tray": ("Sistem tepsisi simgesini gizle", "Hide system tray icon"),
    "tray_tip": ("Kapatınca arka planda çalışır. Gizliyken yeniden açmak için programı çalıştır.",
                 "Closing keeps it running. Launch the app again to show its window."),
    "quit": ("Tamamen Çık", "Exit Completely"),
    "ready": ("Hazır", "Ready"),
    "saved": ("Ayarlar kaydedildi", "Settings saved"),
    "applied": ("{mode} mod uygulandı", "{mode} mode applied"),
    "paused": ("Geçiş bekletildi: {reason}", "Switch postponed: {reason}"),
    "blocked_gpu": ("GPU %{value} (eşik %{threshold})", "GPU {value}% (threshold {threshold}%)"),
    "blocked_app": ("Açık: {apps}", "Running: {apps}"),
    "blocked_idle": ("Kullanıcı aktif", "User active"),
    "city_found": ("Şehir seçildi: {city}", "City selected: {city}"),
    "city_not_found": ("Şehir bulunamadı", "City not found"),
    "city_failed": ("Şehir aranamadı", "Could not search city"),
    "invalid_file": ("Seçilen dosya bulunamadı", "Selected file not found"),
    "apply_failed": ("Tema uygulanamadı", "Could not apply theme"),
    "windows_only": ("Windows 10/11 gerekli", "Requires Windows 10/11"),
    "tray_dark": ("Koyu Mod", "Dark Mode"),
    "tray_light": ("Açık Mod", "Light Mode"),
    "choose_image": ("Görsel Seç", "Choose Image"),
    "choose_theme": ("Windows Teması Seç", "Choose Windows Theme"),
    "choose_exe": ("Uygulama Seç", "Choose Application"),
    "no_file": ("Dosya seçilmedi", "No file selected"),
    "kbd_heading": ("Klavye Arka Işığı", "Keyboard Backlight"),
    "kbd_on_btn": ("☀  Işığı Aç", "☀  Turn On"),
    "kbd_off_btn": ("☾  Işığı Kapat", "☾  Turn Off"),
    "kbd_power": ("Işık gücü", "Backlight power"),
    "kbd_schedule_label": ("Otomatik kontrol", "Automatic control"),
    "kbd_sched_manual": ("Manuel (Yalnızca elle aç / kapat)", "Manual (Toggle manually only)"),
    "kbd_sched_theme": ("Temayı izle (Koyu temada aç, açıkta kapat)", "Follow theme (On in dark mode, off in light)"),
    "kbd_sched_automation": ("Otomasyon zamanlamasını takip et", "Follow the Automation schedule"),
    "kbd_sched_time": ("Belirli saat aralığında aç / kapat", "Turn on / off in time range"),
    "kbd_on_time": ("Açılış saati", "Turn on at"),
    "kbd_off_time": ("Kapanış saati", "Turn off at"),
    "kbd_detecting": ("Klavye arka ışığı kontrol ediliyor…", "Checking keyboard backlight…"),
    "kbd_none": ("Uyumlu klavye arka ışığı algılanmadı (Kayıtlı güç: %{power})",
                 "No compatible keyboard backlight detected (Saved power: {power}%)"),
    "kbd_status_on": ("{device} · Açık · Güç %{power}", "{device} · On · Power {power}%"),
    "kbd_status_off": ("{device} · Kapalı · Kayıtlı güç %{power}", "{device} · Off · Saved power {power}%"),
    "kbd_status_sleep": ("{device} · Klavye uykuda, tuşa basıldığında uygulanacak (%{power})",
                         "{device} · Keyboard asleep, will apply on activity ({power}%)"),
    "kbd_tip": ("Açıldığında son kaydedilen güç ayarıyla çalışır.",
                "Turns on using the last saved power setting."),
    "kbd_note_manual": ("Yalnızca yukarıdaki düğmelerle açılıp kapanır.",
                        "Only toggled with the buttons above."),
    "kbd_note_theme": ("Windows koyu temaya geçince %{power} güçle açılır, açık temada kapanır (elle geçişler dahil).",
                       "Turns on at {power}% when Windows goes dark, off in light mode (manual switches included)."),
    "kbd_note_auto_time": ("Otomasyon: {dark} – {light} arası açık · Güç %{power}",
                           "Automation: on between {dark} – {light} · Power {power}%"),
    "kbd_note_auto_sun": ("Otomasyon: gün batımı {set} – gün doğumu {rise} arası açık · Güç %{power}",
                          "Automation: on from sunset {set} to sunrise {rise} · Power {power}%"),
    "kbd_note_auto_sun_missing": ("Otomasyon gün doğumu/batımı kullanıyor ama şehir seçilmemiş. Otomasyon sekmesinden şehir arayın.",
                                  "Automation uses sunrise/sunset but no city is set. Search a city in the Automation tab."),
    "kbd_note_auto_off": ("Otomasyon zamanlaması kapalı (Manuel). Otomasyon sekmesinden saat veya güneş zamanlaması seçin.",
                          "Automation schedule is off (Manual). Pick a time or sun schedule in the Automation tab."),
    "auto_kbd_linked": ("⌨  Klavye ışığı bu zamanlamayı takip ediyor  →",
                        "⌨  Keyboard backlight follows this schedule  →"),
    "auto_kbd_unlinked": ("⌨  Klavye ışığını bu zamanlamaya bağla  →",
                          "⌨  Link keyboard backlight to this schedule  →"),
    "kbd_go_automation": ("Otomasyona git  →", "Open Automation  →"),
    "tray_kbd_toggle": ("Klavye Işığı Aç / Kapat", "Toggle Keyboard Backlight"),
}


def registry_get(key: str, name: str, default=None):
    if not WINDOWS:
        return default
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return default


def registry_set(key: str, values: dict):
    if not WINDOWS or not values:
        return
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
        for name, value in values.items():
            typ = winreg.REG_DWORD if isinstance(value, (bool, int)) else winreg.REG_SZ
            winreg.SetValueEx(handle, name, 0, typ, int(value) if typ == winreg.REG_DWORD else str(value))


def load_settings():
    data = DEFAULTS.copy()
    for key, original in DEFAULTS.items():
        value = registry_get(SETTINGS_KEY, key, original)
        try:
            if isinstance(original, bool):
                data[key] = bool(int(value))
            elif isinstance(original, int):
                data[key] = int(value)
            elif isinstance(original, float):
                data[key] = float(value)
            else:
                data[key] = str(value)
        except (ValueError, TypeError):
            pass
    # Map settings written by previous versions; keep a single stable state.
    data["schedule_kind"] = {
        "Manuel": "manual", "Saat aralığı": "time",
        "Gün doğumu / gün batımı": "sun",
    }.get(data["schedule_kind"], data["schedule_kind"])
    if data["schedule_kind"] not in ("manual", "time", "sun"):
        data["schedule_kind"] = "manual"
    for key, low, high in (("screen_day_kelvin", 4500, 7500),
                           ("screen_night_kelvin", 2700, 5500),
                           ("screen_manual_kelvin", 2700, 7500),
                           ("screen_night_dim", 0, 30),
                           ("screen_transition", 15, 180),
                           ("kbd_power", 1, 100),
                           ("wallpaper_fps", 0, 120)):
        data[key] = max(low, min(high, data[key]))
    if data["wallpaper_fit"] not in ("fill", "fit", "stretch", "tile", "span", "center"):
        data["wallpaper_fit"] = "fill"
    if data["kbd_schedule"] not in ("manual", "theme", "automation", "time"):
        data["kbd_schedule"] = "manual"
    if data["ui_theme"] not in ("auto", "light", "dark"):
        data["ui_theme"] = "auto"
    if data["language"] not in ("system", "tr", "en"):
        data["language"] = "system"
    if data["city"].strip() == "İstanbul (örnek)":
        data["city"], data["city_confirmed"] = "", False
    return data


def norm_city(city):
    city = city.split(",", 1)[0].strip().casefold().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", city)
                   if not unicodedata.combining(c))


def windows_dark():
    try:
        return int(registry_get(PERSONALIZE, "AppsUseLightTheme", 1)) == 0
    except (ValueError, TypeError):
        return False


def notify_windows():
    if not WINDOWS:
        return
    result = ctypes.c_size_t()
    for setting in ("ImmersiveColorSet", "WindowsThemeElement", "ColorFiltering"):
        ctypes.windll.user32.SendMessageTimeoutW(
            0xFFFF, 0x001A, 0, ctypes.c_wchar_p(setting), 0x0002, 350,
            ctypes.byref(result))
    notify_taskbars()


def notify_taskbars():
    """Tell every taskbar (primary and each secondary monitor) to repaint.

    Explorer often refreshes only the primary taskbar (Shell_TrayWnd) after a
    broadcast, leaving secondary taskbars with the previous accent/mode.
    """
    if not WINDOWS:
        return
    user32 = ctypes.WinDLL("user32")  # private instance: argtypes stay local
    user32.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                     ctypes.c_wchar_p, ctypes.c_wchar_p]
    user32.FindWindowExW.restype = ctypes.c_void_p
    user32.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t,
                                           ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                                           ctypes.POINTER(ctypes.c_size_t)]
    user32.SendMessageTimeoutW.restype = ctypes.c_size_t
    result = ctypes.c_size_t()
    for cls in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        hwnd = None
        while True:
            hwnd = user32.FindWindowExW(None, hwnd, cls, None)
            if not hwnd:
                break
            for setting in ("ImmersiveColorSet", "TraySettings", "WindowsThemeElement"):
                buf = ctypes.create_unicode_buffer(setting)
                user32.SendMessageTimeoutW(hwnd, 0x001A, 0, ctypes.cast(buf, ctypes.c_void_p),
                                           0x0002, 350, ctypes.byref(result))
            user32.SendMessageTimeoutW(hwnd, 0x031A, 0, None, 0x0002, 350,
                                       ctypes.byref(result))  # WM_THEMECHANGED
            user32.SendMessageTimeoutW(hwnd, 0x0320, 0, None, 0x0002, 350,
                                       ctypes.byref(result))  # WM_DWMCOLORIZATIONCOLORCHANGED


def set_wallpaper_all_monitors(path):
    """Windows 10/11: assign one wallpaper to *every* connected monitor.

    SPI_SETDESKWALLPAPER is legacy and can leave secondary wallpapers unchanged
    if Windows is using per-monitor wallpapers. IDesktopWallpaper explicitly
    targets every monitor when its monitorID parameter is NULL.
    """
    if not WINDOWS:
        return False

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                    ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]

    def make_guid(value):
        return GUID.from_buffer_copy(uuid.UUID(value).bytes_le)

    ole32 = ctypes.WinDLL("ole32")
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoCreateInstance.argtypes = [ctypes.POINTER(GUID), ctypes.c_void_p,
                                      ctypes.c_uint, ctypes.POINTER(GUID),
                                      ctypes.POINTER(ctypes.c_void_p)]
    ole32.CoCreateInstance.restype = ctypes.c_long
    ole32.CoUninitialize.argtypes = []
    ole32.CoUninitialize.restype = None

    initialized = ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
    # RPC_E_CHANGED_MODE means another library already initialized COM as MTA.
    if initialized not in (0, 1, -2147417850):
        return False
    instance = ctypes.c_void_p()
    try:
        clsid = make_guid("C2CF3110-460E-4FC1-B9D0-8A1C0C9CC4BD")
        iid = make_guid("B92B56A9-8B55-4E14-9A89-0199BBB6F93B")
        hr = ole32.CoCreateInstance(ctypes.byref(clsid), None,
                                    4,  # CLSCTX_LOCAL_SERVER
                                    ctypes.byref(iid), ctypes.byref(instance))
        if hr != 0 or not instance.value:
            return False
        vtable = ctypes.cast(instance, ctypes.POINTER(
            ctypes.POINTER(ctypes.c_void_p))).contents
        set_wallpaper = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p)(vtable[3])
        return set_wallpaper(instance, None, str(Path(path).resolve())) == 0
    finally:
        if instance.value:
            vtable = ctypes.cast(instance, ctypes.POINTER(
                ctypes.POINTER(ctypes.c_void_p))).contents
            release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])
            release(instance)
        if initialized in (0, 1):
            ole32.CoUninitialize()


STATIC_WALLPAPER_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".jfif", ".tif", ".tiff"}
GIF_WALLPAPER_EXTS = {".gif"}
VIDEO_WALLPAPER_EXTS = {".mp4", ".mkv", ".avi", ".webm", ".mov", ".m4v"}


def _lz4_decompress(src: bytes, expected_size: int) -> bytes:
    """Pure-Python LZ4 raw block decompressor for Wallpaper Engine .tex mipmaps."""
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]
        i += 1
        lit_len = token >> 4
        if lit_len == 15:
            while i < n:
                b = src[i]
                i += 1
                lit_len += b
                if b != 255:
                    break
        if lit_len:
            out.extend(src[i:i + lit_len])
            i += lit_len
        if i >= n:
            break
        if i + 2 > n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        if offset <= 0 or offset > len(out):
            break
        match_len = (token & 0x0F) + 4
        if (token & 0x0F) == 15:
            while i < n:
                b = src[i]
                i += 1
                match_len += b
                if b != 255:
                    break
        start = len(out) - offset
        if offset >= match_len:
            out.extend(out[start:start + match_len])
        else:
            for k in range(match_len):
                out.append(out[start + k])
        if expected_size > 0 and len(out) >= expected_size:
            break
    return bytes(out[:expected_size]) if expected_size > 0 else bytes(out)


def _detect_media_magic(data: bytes):
    """Identify standard video/image container from raw bytes; return (kind, ext) or None."""
    if len(data) < 12:
        return None
    if data[:4] == b"\x89PNG":
        return ("static", ".png")
    if data[:3] == b"\xff\xd8\xff":
        return ("static", ".jpg")
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ("gif", ".gif")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("static", ".webp")
    if data[:2] == b"BM":
        return ("static", ".bmp")
    if data[4:8] == b"ftyp":
        return ("video", ".mp4")
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return ("video", ".webm")
    if data[:4] == b"RIFF" and data[8:12] == b"AVI ":
        return ("video", ".avi")
    return None


def _build_dds_bytes(raw: bytes, width: int, height: int, fourcc: bytes) -> bytes:
    """Wrap raw DXT1/DXT3/DXT5 blocks in a minimal 128-byte DDS header for Pillow."""
    # DDS_HEADER: size=124, flags=CAPS|HEIGHT|WIDTH|PIXELFORMAT|LINEARSIZE (0x81007)
    header = struct.pack(
        "<4s7I44s8I5I",
        b"DDS ",
        124,
        0x00081007,
        height,
        width,
        len(raw),
        0,
        1,
        b"\x00" * 44,
        32,         # ddspf.size
        0x00000004, # DDPF_FOURCC
        int.from_bytes(fourcc, "little"),
        0, 0, 0, 0, 0,
        0x00001000, # DDSCAPS_TEXTURE
        0, 0, 0, 0,
    )
    return header + raw


def _decode_tex_payload(data: bytes):
    """Parse Wallpaper Engine .tex binary and return (kind, ext, out_bytes, width, height) or None."""
    try:
        if len(data) < 48 or not data.startswith(b"TEXV"):
            return None
        pos = data.find(b"\x00")
        if pos < 0:
            return None
        pos += 1
        if not data[pos:].startswith(b"TEXI"):
            return None
        pos = data.find(b"\x00", pos)
        if pos < 0:
            return None
        pos += 1
        if pos + 28 > len(data):
            return None
        tex_fmt, _flags, tex_w, tex_h, img_w, img_h, _unk = struct.unpack_from("<6iI", data, pos)
        pos += 28
        if not data[pos:].startswith(b"TEXB"):
            return None
        texb_end = data.find(b"\x00", pos)
        if texb_end < 0:
            return None
        texb_ver = data[pos:texb_end].decode("ascii", errors="ignore")
        pos = texb_end + 1
        if pos + 4 > len(data):
            return None
        (img_count,) = struct.unpack_from("<i", data, pos)
        pos += 4
        is_video_mp4 = 0
        if texb_ver == "TEXB0003":
            pos += 4  # free_image_format
        elif texb_ver == "TEXB0004":
            if pos + 8 > len(data):
                return None
            _fif, is_video_mp4 = struct.unpack_from("<2i", data, pos)
            pos += 8
        if img_count <= 0 or pos + 4 > len(data):
            return None
        (mip_count,) = struct.unpack_from("<i", data, pos)
        pos += 4
        if mip_count <= 0:
            return None
        # Read first (highest-res) mipmap
        if texb_ver in ("TEXB0002", "TEXB0003", "TEXB0004"):
            if pos + 20 > len(data):
                return None
            mw, mh, is_lz4, decomp_size, byte_count = struct.unpack_from("<5i", data, pos)
            pos += 20
        else:
            if pos + 12 > len(data):
                return None
            mw, mh, byte_count = struct.unpack_from("<3i", data, pos)
            is_lz4, decomp_size = 0, 0
            pos += 12
        if byte_count <= 0 or pos + byte_count > len(data):
            return None
        payload = data[pos:pos + byte_count]
        if is_lz4:
            payload = _lz4_decompress(payload, decomp_size)

        if is_video_mp4 == 1 or (len(payload) >= 12 and payload[4:8] == b"ftyp"):
            return ("video", ".mp4", payload, mw or img_w, mh or img_h)

        magic = _detect_media_magic(payload)
        if magic is not None:
            return (magic[0], magic[1], payload, mw or img_w, mh or img_h)

        w = mw or tex_w or img_w
        h = mh or tex_h or img_h
        crop_w = img_w if 0 < img_w <= w else w
        crop_h = img_h if 0 < img_h <= h else h
        if w <= 0 or h <= 0:
            return None

        # Raw RGBA8888 (format 0)
        if tex_fmt == 0 and len(payload) >= w * h * 4:
            from PySide6.QtCore import QBuffer, QIODevice
            qimg = QImage(payload, w, h, w * 4, QImage.Format_RGBA8888).copy(0, 0, crop_w, crop_h)
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            if qimg.save(buf, "PNG"):
                return ("static", ".png", bytes(buf.data()), crop_w, crop_h)

        # DXT5 (4), DXT3 (6), DXT1 (7) via Pillow DDS decoder
        fourcc_map = {4: b"DXT5", 6: b"DXT3", 7: b"DXT1"}
        if tex_fmt in fourcc_map:
            try:
                import io
                from PIL import Image
                dds_bytes = _build_dds_bytes(payload, w, h, fourcc_map[tex_fmt])
                with Image.open(io.BytesIO(dds_bytes)) as im:
                    if crop_w != w or crop_h != h:
                        im = im.crop((0, 0, crop_w, crop_h))
                    out_buf = io.BytesIO()
                    im.save(out_buf, format="PNG")
                    return ("static", ".png", out_buf.getvalue(), crop_w, crop_h)
            except (ImportError, OSError, ValueError):
                return None
    except (struct.error, ValueError, OSError):
        return None
    return None


def _pkg_entry_score(entry_path: str, kind: str, size: int, width: int = 0, height: int = 0):
    """Score candidate media inside a .pkg so main background beats particles/masks."""
    low = entry_path.replace("\\", "/").lower()
    kind_rank = {"video": 3, "gif": 2, "static": 1}.get(kind, 0)
    bad_tokens = (
        "mask", "normal", "bump", "noise", "particle", "lut", "alpha",
        "opacity", "glow", "spark", "dust", "smoke", "rain", "snow",
        "cursor", "icon", "thumb", "preview", "effect", "shader", "cloud",
    )
    good_tokens = ("background", "wallpaper", "backdrop", "scene", "main", "/bg", "bg.")
    penalty = -1 if any(tok in low for tok in bad_tokens) else 0
    bonus = 1 if any(tok in low for tok in good_tokens) else 0
    pixels = width * height
    return (kind_rank, penalty, bonus, pixels, size)


def extract_pkg_media(pkg_path: Path):
    """Extract best playable video/GIF/image directly from a Wallpaper Engine .pkg file."""
    try:
        st = pkg_path.stat()
    except OSError:
        return None
    sig = f"pkg|{pkg_path.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode("utf-8", errors="ignore")
    digest = hashlib.sha256(sig).hexdigest()[:20]
    cache_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / APP / "cache" / f"pkg_{digest}"
    manifest_file = cache_dir / "manifest.json"
    if manifest_file.is_file():
        try:
            saved = json.loads(manifest_file.read_text(encoding="utf-8"))
            if isinstance(saved, dict) and saved.get("path") and Path(saved["path"]).is_file():
                return saved
        except (OSError, ValueError):
            pass

    entries = []
    try:
        with pkg_path.open("rb") as fh:
            raw_len = fh.read(4)
            if len(raw_len) < 4:
                return None
            (magic_len,) = struct.unpack("<I", raw_len)
            if magic_len <= 0 or magic_len > 32:
                return None
            magic = fh.read(magic_len)
            if not magic.startswith(b"PKGV"):
                return None
            raw_cnt = fh.read(4)
            if len(raw_cnt) < 4:
                return None
            (entry_count,) = struct.unpack("<I", raw_cnt)
            if entry_count <= 0 or entry_count > 100000:
                return None
            for _ in range(entry_count):
                plen_raw = fh.read(4)
                if len(plen_raw) < 4:
                    return None
                (plen,) = struct.unpack("<I", plen_raw)
                if plen <= 0 or plen > 4096:
                    return None
                epath = fh.read(plen).decode("utf-8", errors="replace")
                meta = fh.read(8)
                if len(meta) < 8:
                    return None
                offset, length = struct.unpack("<II", meta)
                entries.append((epath, offset, length))
            data_start = fh.tell()

            best = None  # (score, kind, ext, payload_bytes, safe_stem)
            # First pass: direct video / gif / image files
            for epath, offset, length in entries:
                if length <= 0:
                    continue
                suf = Path(epath).suffix.lower()
                if suf in VIDEO_WALLPAPER_EXTS:
                    kind = "video"
                elif suf in GIF_WALLPAPER_EXTS:
                    kind = "gif"
                elif suf in STATIC_WALLPAPER_EXTS:
                    kind = "static"
                else:
                    continue
                score = _pkg_entry_score(epath, kind, length)
                if best is None or score > best[0]:
                    fh.seek(data_start + offset)
                    payload = fh.read(length)
                    if payload:
                        best = (score, kind, suf, payload, Path(epath).stem)

            # Second pass: .tex files (can contain embedded MP4, PNG/JPG/GIF, RGBA, or DXT)
            if best is None or best[1] == "static":
                tex_candidates = [
                    (epath, offset, length)
                    for epath, offset, length in entries
                    if Path(epath).suffix.lower() == ".tex" and 48 < length <= 150 * 1024 * 1024
                ]
                # Inspect largest .tex files first (limit to top 24 for speed)
                tex_candidates.sort(key=lambda item: item[2], reverse=True)
                for epath, offset, length in tex_candidates[:24]:
                    fh.seek(data_start + offset)
                    raw_tex = fh.read(length)
                    decoded = _decode_tex_payload(raw_tex)
                    if decoded is None:
                        continue
                    dkind, dext, dbytes, dw, dh = decoded
                    score = _pkg_entry_score(epath, dkind, len(dbytes), dw, dh)
                    if best is None or score > best[0]:
                        best = (score, dkind, dext, dbytes, Path(epath).stem)
                        if dkind == "video":
                            break

            if best is not None:
                _, kind, ext, payload, stem = best
                cache_dir.mkdir(parents=True, exist_ok=True)
                safe_stem = re.sub(r"[^\w.-]+", "_", stem).strip("._") or "media"
                out_file = cache_dir / f"{safe_stem}{ext}"
                out_file.write_bytes(payload)
                result = {"kind": kind, "path": str(out_file.resolve()), "from_pkg": str(pkg_path.resolve())}
                manifest_file.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
                return result
    except (OSError, struct.error, ValueError):
        return None

    # Fallback: sibling preview media in the same folder
    for preview_name in ("preview.mp4", "preview.webm", "preview.gif", "preview.jpg", "preview.png"):
        cand = pkg_path.with_name(preview_name)
        if cand.is_file():
            suf = cand.suffix.lower()
            kind = "video" if suf in VIDEO_WALLPAPER_EXTS else ("gif" if suf in GIF_WALLPAPER_EXTS else "static")
            return {"kind": kind, "path": str(cand.resolve()), "from_pkg": str(pkg_path.resolve())}
    return None


def resolve_wallpaper_source(path_str: str):
    """Classify a wallpaper path into static, gif, video, or Wallpaper Engine external."""
    if not path_str:
        return None
    p = Path(path_str)
    if not p.is_file():
        return None
    suffix = p.suffix.lower()
    name_low = p.name.lower()

    if suffix == ".pkg":
        extracted = extract_pkg_media(p)
        if extracted is not None:
            return extracted
        proj_path = p.with_name("project.json")
        return {"kind": "we_external", "path": str((proj_path if proj_path.is_file() else p).resolve()), "we_type": "scene"}

    if name_low == "project.json":
        try:
            meta = json.loads(p.read_text(encoding="utf-8-sig", errors="replace"))
        except (OSError, ValueError, TypeError):
            meta = {}
        we_type = str(meta.get("type", "")).strip().casefold() if isinstance(meta, dict) else ""
        rel_file = str(meta.get("file", "")).strip() if isinstance(meta, dict) else ""
        proj_dir = p.parent
        if rel_file:
            target = proj_dir / rel_file
            if target.is_file():
                tsuf = target.suffix.lower()
                if tsuf in VIDEO_WALLPAPER_EXTS:
                    return {"kind": "video", "path": str(target.resolve()), "we_project": str(p.resolve())}
                if tsuf in GIF_WALLPAPER_EXTS:
                    return {"kind": "gif", "path": str(target.resolve()), "we_project": str(p.resolve())}
                if tsuf in STATIC_WALLPAPER_EXTS:
                    return {"kind": "static", "path": str(target.resolve()), "we_project": str(p.resolve())}
        if we_type == "video":
            for candidate in sorted(proj_dir.iterdir()):
                if candidate.is_file() and candidate.suffix.lower() in VIDEO_WALLPAPER_EXTS:
                    return {"kind": "video", "path": str(candidate.resolve()), "we_project": str(p.resolve())}
        # Try extracting directly from sibling scene.pkg / *.pkg so Wallpaper Engine is not required
        pkg_candidates = [proj_dir / "scene.pkg"] + [c for c in sorted(proj_dir.glob("*.pkg")) if c.name.lower() != "scene.pkg"]
        for pkg_file in pkg_candidates:
            if pkg_file.is_file():
                extracted = extract_pkg_media(pkg_file)
                if extracted is not None:
                    return extracted
        return {"kind": "we_external", "path": str(p.resolve()), "we_type": we_type or "scene"}

    if suffix in VIDEO_WALLPAPER_EXTS:
        return {"kind": "video", "path": str(p.resolve())}
    if suffix in GIF_WALLPAPER_EXTS:
        return {"kind": "gif", "path": str(p.resolve())}
    if suffix in STATIC_WALLPAPER_EXTS:
        return {"kind": "static", "path": str(p.resolve())}
    return None


def find_wallpaper_engine_exe():
    """Locate wallpaper64.exe or wallpaper32.exe across Steam libraries."""
    if not WINDOWS:
        return None
    candidates = []
    steam_path = registry_get(r"Software\Valve\Steam", "SteamPath", "")
    roots = []
    if steam_path:
        roots.append(Path(str(steam_path)))
    for default_root in (Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")):
        if default_root not in roots:
            roots.append(default_root)
    extra_libs = []
    for root in list(roots):
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            try:
                text = vdf.read_text(encoding="utf-8", errors="ignore")
                for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                    lib = Path(match.group(1).replace("\\\\", "\\"))
                    if lib not in extra_libs:
                        extra_libs.append(lib)
            except OSError:
                pass
    for base in roots + extra_libs:
        we_dir = base / "steamapps" / "common" / "wallpaper_engine"
        candidates.append(we_dir / "wallpaper64.exe")
        candidates.append(we_dir / "wallpaper32.exe")
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return None


def find_ffmpeg_exe():
    """Find an ffmpeg binary via imageio-ffmpeg or system PATH for codec fallback (e.g. WEBM)."""
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).is_file():
            return exe
    except (ImportError, OSError, RuntimeError):
        pass
    found = shutil.which("ffmpeg")
    if found:
        return found
    return None


def wallpaper_cache_path(src_path: str) -> Path:
    p = Path(src_path)
    st = p.stat()
    sig = f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode("utf-8", errors="ignore")
    digest = hashlib.sha256(sig).hexdigest()[:20]
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / APP / "cache"
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{digest}.mp4"


class _TranscodeWorker(QThread):
    finished_path = Signal(str, str)  # (original_path, converted_mp4_path_or_empty)

    def __init__(self, src_path: str, parent=None):
        super().__init__(parent)
        self.src_path = src_path

    def run(self):
        try:
            target = wallpaper_cache_path(self.src_path)
            if target.is_file() and target.stat().st_size > 0:
                self.finished_path.emit(self.src_path, str(target))
                return
            ffmpeg = find_ffmpeg_exe()
            if not ffmpeg:
                self.finished_path.emit(self.src_path, "")
                return
            tmp_out = target.with_suffix(".tmp.mp4")
            proc = subprocess.run(
                [
                    ffmpeg, "-y", "-i", self.src_path,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "192k",
                    str(tmp_out),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                timeout=180,
            )
            if proc.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 0:
                tmp_out.replace(target)
                self.finished_path.emit(self.src_path, str(target))
                return
            if tmp_out.exists():
                tmp_out.unlink(missing_ok=True)
        except (OSError, subprocess.SubprocessError):
            pass
        self.finished_path.emit(self.src_path, "")


def run_wallpaper_engine_control(args):
    exe = find_wallpaper_engine_exe()
    if not exe:
        return False
    try:
        subprocess.Popen(
            [exe, "-control", *args],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return True
    except OSError:
        return False


def enumerate_desktop_monitors():
    """Enumerate connected Windows displays in physical desktop pixel coordinates."""
    if not WINDOWS:
        return []
    from ctypes import wintypes

    class _MonitorInfoEx(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", wintypes.WCHAR * 32),
        ]

    class _DisplayDevice(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("DeviceName", wintypes.WCHAR * 32),
            ("DeviceString", wintypes.WCHAR * 128),
            ("StateFlags", wintypes.DWORD),
            ("DeviceID", wintypes.WCHAR * 128),
            ("DeviceKey", wintypes.WCHAR * 128),
        ]

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    cb_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                                 ctypes.POINTER(wintypes.RECT), ctypes.c_ssize_t)
    user32.EnumDisplayMonitors.argtypes = [ctypes.c_void_p, ctypes.c_void_p, cb_type, ctypes.c_ssize_t]
    user32.EnumDisplayMonitors.restype = ctypes.c_int
    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.GetMonitorInfoW.restype = ctypes.c_int
    user32.EnumDisplayDevicesW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.POINTER(_DisplayDevice), ctypes.c_uint]
    user32.EnumDisplayDevicesW.restype = ctypes.c_int

    result = []

    def receive(monitor, _hdc, _rect, _ctx):
        info = _MonitorInfoEx()
        info.cbSize = ctypes.sizeof(info)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            dev_name = info.szDevice
            rc = info.rcMonitor
            w = rc.right - rc.left
            h = rc.bottom - rc.top
            primary = bool(info.dwFlags & 1)
            friendly = dev_name.replace("\\\\.\\", "")
            dd = _DisplayDevice()
            dd.cb = ctypes.sizeof(dd)
            if user32.EnumDisplayDevicesW(dev_name, 0, ctypes.byref(dd), 0) and dd.DeviceString.strip():
                friendly = f"{dd.DeviceString.strip()} ({friendly})"
            if primary:
                friendly = f"{friendly} ★"
            result.append({
                "id": dev_name,
                "label": f"{friendly} · {w}×{h}",
                "rect": (int(rc.left), int(rc.top), int(w), int(h)),
                "primary": primary,
            })
        return 1

    user32.EnumDisplayMonitors(None, None, cb_type(receive), 0)
    result.sort(key=lambda m: (not m["primary"], m["rect"][0], m["rect"][1]))
    return result


def get_desktop_wallpaper_host():
    """Return (parent_hwnd, insert_after_hwnd) behind desktop icons on Win10 & Win11 24H2+/26H2."""
    if not WINDOWS:
        return (0, 0)
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    progman = user32.FindWindowW("Progman", None)
    if not progman:
        return (0, 0)
    res = ctypes.c_ulong()
    user32.SendMessageTimeoutW(progman, 0x052C, 0xD, 0x1, 0, 1000, ctypes.byref(res))
    user32.SendMessageTimeoutW(progman, 0x052C, 0, 0, 0, 1000, ctypes.byref(res))

    # Win10 / Win11 <=23H2: SHELLDLL_DefView is inside a top-level WorkerW,
    # and our target is the sibling WorkerW right after it.
    sibling_workerw = [0]
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def enum_cb(hwnd, _lp):
        if hwnd != progman:
            sv = user32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None)
            if sv:
                ww = user32.FindWindowExW(None, hwnd, "WorkerW", None)
                if ww:
                    sibling_workerw[0] = int(ww)
                    return False
        return True

    user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    if sibling_workerw[0]:
        return (sibling_workerw[0], 0)

    # Win11 24H2 / 25H2 / 26H2 raised desktop: Progman directly hosts both
    # SHELLDLL_DefView (icons) and WorkerW (wallpaper). Parenting to Progman and
    # placing immediately after SHELLDLL_DefView puts us cleanly behind icons.
    defview = user32.FindWindowExW(progman, None, "SHELLDLL_DefView", None)
    if defview:
        return (int(progman), int(defview))
    return (int(progman), 0)


def refresh_desktop_surface():
    """Force Windows desktop (Progman/WorkerW) to repaint after detaching live wallpaper."""
    if not WINDOWS:
        return
    user32 = ctypes.windll.user32
    progman = user32.FindWindowW("Progman", None)
    if progman:
        user32.InvalidateRect(progman, None, True)
        user32.UpdateWindow(progman)
        ww = user32.FindWindowExW(progman, None, "WorkerW", None)
        if ww:
            user32.InvalidateRect(ww, None, True)
            user32.UpdateWindow(ww)


def detect_fullscreen_monitors(monitors, ignore_hwnds):
    """Return set of monitor IDs currently covered by a fullscreen window (or all if locked)."""
    if not WINDOWS or not monitors:
        return set()
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    try:
        dwmapi = ctypes.windll.dwmapi
    except OSError:
        dwmapi = None

    # Workstation lock / UAC desktop check
    hdesk = user32.OpenInputDesktop(0, False, 0x0001)
    if not hdesk:
        return {m["id"] for m in monitors}
    user32.CloseDesktop(hdesk)

    fullscreen = set()
    ignore_classes = {
        "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
        "DV2ControlHost", "Windows.UI.Core.CoreWindow", "EdgeUiInputTopWndClass",
        "ApplicationManager_ImmersiveShellWindow",
    }
    own_pid = os.getpid()
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _lp):
        ihwnd = int(hwnd)
        if ihwnd in ignore_hwnds:
            return True
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == own_pid:
            return True
        ex_style = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
        if ex_style & 0x00000080:  # WS_EX_TOOLWINDOW
            return True
        if dwmapi is not None:
            cloaked = ctypes.c_int(0)
            if dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0:
                if cloaked.value != 0:
                    return True
        cls_buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls_buf, 128)
        if cls_buf.value in ignore_classes:
            return True
        rect = wintypes.RECT()
        got_rect = False
        if dwmapi is not None:
            if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)) == 0:
                got_rect = True
        if not got_rect:
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return True
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 200 or h < 200:
            return True
        for mon in monitors:
            if mon["id"] in fullscreen:
                continue
            ml, mt, mw, mh = mon["rect"]
            mr, mb = ml + mw, mt + mh
            # Covers full monitor area (including borderless fullscreen & maximized-without-taskbar)
            if (rect.left <= ml + 4 and rect.top <= mt + 4
                    and rect.right >= mr - 4 and rect.bottom >= mb - 4):
                fullscreen.add(mon["id"])
        return len(fullscreen) < len(monitors)

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return fullscreen


class WallpaperCanvas(QWidget):
    """Frameless desktop-embedded surface that renders live wallpaper frames on one monitor (or span)."""

    def __init__(self, monitor_ids, phys_rect, fit_mode="fill"):
        super().__init__(None)
        self.monitor_ids = list(monitor_ids)
        self.phys_rect = phys_rect
        self.fit_mode = fit_mode
        self.paused = False
        self._image = None
        self._attached = False
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

    def attach(self):
        if not WINDOWS:
            return False
        from ctypes import wintypes

        host, insert_after = get_desktop_wallpaper_host()
        if not host:
            return False
        self.show()
        dpr = self.devicePixelRatioF() or 1.0
        log_w = max(1, int(round(self.phys_rect[2] / dpr)))
        log_h = max(1, int(round(self.phys_rect[3] / dpr)))
        self.resize(log_w, log_h)
        hwnd = int(self.winId())
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        user32.SetWindowLongW.restype = ctypes.c_long
        user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
        user32.SetParent.restype = wintypes.HWND
        user32.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        user32.ScreenToClient.restype = wintypes.BOOL
        user32.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        user32.SetWindowPos.restype = wintypes.BOOL

        GWL_STYLE = -16
        GWL_EXSTYLE = -20
        WS_CHILD = 0x40000000
        WS_VISIBLE = 0x10000000
        WS_CLIPSIBLINGS = 0x04000000
        WS_CLIPCHILDREN = 0x02000000
        WS_POPUP = 0x80000000
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_BORDER = 0x00800000
        WS_EX_NOACTIVATE = 0x08000000
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_TRANSPARENT = 0x00000020

        style = user32.GetWindowLongW(hwnd, GWL_STYLE) & 0xFFFFFFFF
        style = (style & ~(WS_POPUP | WS_CAPTION | WS_THICKFRAME | WS_BORDER)) | WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS | WS_CLIPCHILDREN
        user32.SetWindowLongW(hwnd, GWL_STYLE, ctypes.c_long(style & 0xFFFFFFFF).value)
        ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & 0xFFFFFFFF
        ex_style = ex_style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ctypes.c_long(ex_style & 0xFFFFFFFF).value)
        user32.SetParent(hwnd, host)

        pt = wintypes.POINT(self.phys_rect[0], self.phys_rect[1])
        user32.ScreenToClient(host, ctypes.byref(pt))
        SWP_NOACTIVATE = 0x0010
        SWP_SHOWWINDOW = 0x0040
        user32.SetWindowPos(
            hwnd, insert_after,
            int(pt.x), int(pt.y), int(self.phys_rect[2]), int(self.phys_rect[3]),
            SWP_NOACTIVATE | SWP_SHOWWINDOW,
        )
        self.resize(log_w, log_h)
        self._attached = True
        return True

    def set_frame(self, image: QImage):
        if self.paused or image is None or image.isNull():
            return
        self._image = image
        self.update()

    def set_fit_mode(self, fit_mode: str):
        if self.fit_mode != fit_mode:
            self.fit_mode = fit_mode
            self.update()

    def set_paused(self, paused: bool):
        self.paused = bool(paused)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        rect = self.rect()
        if self._image is None or self._image.isNull():
            p.fillRect(rect, Qt.black)
            p.end()
            return
        img = self._image
        iw, ih = img.width(), img.height()
        rw, rh = rect.width(), rect.height()
        if iw <= 0 or ih <= 0 or rw <= 0 or rh <= 0:
            p.end()
            return
        mode = self.fit_mode
        if mode == "stretch":
            p.drawImage(rect, img)
        elif mode == "tile":
            p.drawTiledPixmap(rect, QPixmap.fromImage(img))
        elif mode == "center":
            p.fillRect(rect, Qt.black)
            x = (rw - iw) // 2
            y = (rh - ih) // 2
            p.drawImage(x, y, img)
        elif mode == "fit":
            p.fillRect(rect, Qt.black)
            scale = min(rw / iw, rh / ih)
            tw, th = int(round(iw * scale)), int(round(ih * scale))
            x = (rw - tw) // 2
            y = (rh - th) // 2
            p.drawImage(QRect(x, y, tw, th), img)
        else:  # "fill" or "span"
            scale = max(rw / iw, rh / ih)
            src_w = min(iw, int(round(rw / scale)))
            src_h = min(ih, int(round(rh / scale)))
            src_x = max(0, (iw - src_w) // 2)
            src_y = max(0, (ih - src_h) // 2)
            p.drawImage(rect, img, QRect(src_x, src_y, src_w, src_h))
        p.end()

    def detach(self):
        if WINDOWS and self._attached:
            try:
                hwnd = int(self.winId())
                ctypes.windll.user32.SetParent(hwnd, 0)
            except (OSError, RuntimeError):
                pass
        self._attached = False
        self._image = None
        self.hide()
        self.close()
        self.deleteLater()


class LiveWallpaperManager(QObject):
    """Coordinates animated GIF/video desktop playback and hybrid Wallpaper Engine delegation."""

    status_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvases = []
        self.monitors = []
        self.player = None
        self.audio_out = None
        self.video_sink = None
        self.movie = None
        self.active_kind = "off"
        self.active_path = ""
        self.we_started = False
        self.fps = 30
        self.audio_enabled = False
        self.fit_mode = "fill"
        self.pause_fullscreen = True
        self.monitor_overrides = {}
        self._last_frame_ts = 0.0
        self._decoder_paused = False
        self._transcode_worker = None
        self._transcode_tried = False
        self._fs_timer = QTimer(self)
        self._fs_timer.setInterval(750)
        self._fs_timer.timeout.connect(self._check_fullscreen)

    def _clear_playback(self):
        self._fs_timer.stop()
        self._decoder_paused = False
        if self.player is not None:
            try:
                self.player.stop()
                self.player.setSource(QUrl())
            except RuntimeError:
                pass
            self.player.deleteLater()
            self.player = None
        if self.audio_out is not None:
            self.audio_out.deleteLater()
            self.audio_out = None
        if self.video_sink is not None:
            self.video_sink.deleteLater()
            self.video_sink = None
        if self.movie is not None:
            try:
                self.movie.stop()
            except RuntimeError:
                pass
            self.movie.deleteLater()
            self.movie = None
        had_canvases = bool(self.canvases)
        for canvas in self.canvases:
            canvas.detach()
        self.canvases = []
        if had_canvases:
            refresh_desktop_surface()

    def _stop_we_if_needed(self):
        if self.we_started:
            run_wallpaper_engine_control(["stop"])
            self.we_started = False

    def stop(self):
        self._clear_playback()
        self._stop_we_if_needed()
        self.active_kind = "off"
        self.active_path = ""

    def _build_canvases(self):
        for canvas in self.canvases:
            canvas.detach()
        self.canvases = []
        self.monitors = enumerate_desktop_monitors()
        enabled_monitors = []
        for mon in self.monitors:
            cfg = self.monitor_overrides.get(mon["id"], {})
            if cfg.get("enabled", True):
                enabled_monitors.append(mon)
        if not enabled_monitors:
            return
        if self.fit_mode == "span":
            min_x = min(m["rect"][0] for m in enabled_monitors)
            min_y = min(m["rect"][1] for m in enabled_monitors)
            max_x = max(m["rect"][0] + m["rect"][2] for m in enabled_monitors)
            max_y = max(m["rect"][1] + m["rect"][3] for m in enabled_monitors)
            canvas = WallpaperCanvas(
                [m["id"] for m in enabled_monitors],
                (min_x, min_y, max_x - min_x, max_y - min_y),
                "span",
            )
            if canvas.attach():
                self.canvases.append(canvas)
        else:
            for mon in enabled_monitors:
                cfg = self.monitor_overrides.get(mon["id"], {})
                mon_fit = cfg.get("fit", "default")
                effective_fit = self.fit_mode if mon_fit in ("default", "", None) else mon_fit
                canvas = WallpaperCanvas([mon["id"]], mon["rect"], effective_fit)
                if canvas.attach():
                    self.canvases.append(canvas)

    def apply(self, path_str, fps=30, audio=False, fit_mode="fill",
              pause_fullscreen=True, monitor_overrides=None):
        self.fps = max(0, int(fps))
        self.audio_enabled = bool(audio)
        self.fit_mode = fit_mode if fit_mode in ("fill", "fit", "stretch", "tile", "span", "center") else "fill"
        self.pause_fullscreen = bool(pause_fullscreen)
        self.monitor_overrides = dict(monitor_overrides or {})

        source = resolve_wallpaper_source(path_str)
        if source is None:
            self.stop()
            return "invalid"

        kind = source["kind"]
        resolved = source["path"]

        if kind == "static":
            self._clear_playback()
            self._stop_we_if_needed()
            self.active_kind = "static"
            self.active_path = resolved
            return "static" if set_wallpaper_all_monitors(resolved) else "invalid"

        if kind == "we_external":
            self._clear_playback()
            if run_wallpaper_engine_control(["openWallpaper", "-file", resolved]):
                self.we_started = True
                self.active_kind = "we_external"
                self.active_path = resolved
                return "we"
            self.active_kind = "off"
            self.active_path = ""
            return "we_missing"

        # Live video or GIF played natively
        self._stop_we_if_needed()
        self._clear_playback()
        self._build_canvases()
        self._last_frame_ts = 0.0

        if kind == "gif":
            movie = QMovie(resolved)
            if not movie.isValid():
                self._clear_playback()
                return "error"
            movie.setCacheMode(QMovie.CacheNone)
            movie.frameChanged.connect(self._on_gif_frame)
            movie.finished.connect(movie.start)
            self.movie = movie
            self.active_kind = "gif"
            self.active_path = resolved
            movie.start()
            if self.pause_fullscreen:
                self._fs_timer.start()
            return "live"

        if kind == "video":
            if not QT_MULTIMEDIA_OK:
                self._clear_playback()
                return "error"
            self._transcode_tried = False
            self.active_kind = "video"
            self.active_path = resolved
            self._start_video_player(resolved)
            return "live"

        return "invalid"

    def _start_video_player(self, media_path: str):
        if self.player is not None:
            try:
                self.player.stop()
                self.player.setSource(QUrl())
            except RuntimeError:
                pass
            self.player.deleteLater()
        if self.audio_out is not None:
            self.audio_out.deleteLater()
        if self.video_sink is not None:
            self.video_sink.deleteLater()
        self.player = QMediaPlayer(self)
        self.audio_out = QAudioOutput(self)
        self.audio_out.setMuted(not self.audio_enabled)
        self.audio_out.setVolume(1.0)
        self.video_sink = QVideoSink(self)
        self.video_sink.videoFrameChanged.connect(self._on_video_frame)
        self.player.setAudioOutput(self.audio_out)
        self.player.setVideoSink(self.video_sink)
        self.player.setLoops(QMediaPlayer.Infinite)
        self.player.errorOccurred.connect(self._on_media_error)
        self.player.setSource(QUrl.fromLocalFile(media_path))
        self.player.play()
        if self.pause_fullscreen:
            self._fs_timer.start()

    def update_options(self, fps, audio, fit_mode, pause_fullscreen, monitor_overrides):
        new_fps = max(0, int(fps))
        new_audio = bool(audio)
        new_fit = fit_mode if fit_mode in ("fill", "fit", "stretch", "tile", "span", "center") else "fill"
        new_pause = bool(pause_fullscreen)
        new_overrides = dict(monitor_overrides or {})

        layout_changed = (
            new_fit != self.fit_mode
            or new_overrides != self.monitor_overrides
        )
        self.fps = new_fps
        self.audio_enabled = new_audio
        self.fit_mode = new_fit
        self.pause_fullscreen = new_pause
        self.monitor_overrides = new_overrides

        if self.active_kind not in ("video", "gif"):
            return
        if self.audio_out is not None:
            self.audio_out.setMuted(not self.audio_enabled)
        if layout_changed:
            self._build_canvases()
        if self.pause_fullscreen:
            if not self._fs_timer.isActive():
                self._fs_timer.start()
            self._check_fullscreen()
        else:
            self._fs_timer.stop()
            for canvas in self.canvases:
                canvas.set_paused(False)
            self._set_decoder_paused(False)

    def rebuild_surfaces(self):
        if self.active_kind in ("video", "gif"):
            self._build_canvases()

    def _on_media_error(self, _error, _msg=""):
        if not self._transcode_tried and self.active_kind == "video" and self.active_path:
            self._transcode_tried = True
            self.status_changed.emit("converting")
            worker = _TranscodeWorker(self.active_path, self)
            worker.finished_path.connect(self._on_transcode_done)
            self._transcode_worker = worker
            worker.start()
            return
        self.status_changed.emit("error")

    def _on_transcode_done(self, original_path: str, converted_path: str):
        if original_path != self.active_path or self.active_kind != "video":
            return
        if converted_path and Path(converted_path).is_file():
            self._start_video_player(converted_path)
            self.status_changed.emit("live")
        else:
            self.status_changed.emit("error")

    def _should_emit_frame(self):
        if self.fps <= 0:
            return True
        now = time.perf_counter()
        min_dt = (1.0 / self.fps) * 0.92
        if now - self._last_frame_ts < min_dt:
            return False
        self._last_frame_ts = now
        return True

    def _push_image(self, image: QImage):
        if image is None or image.isNull():
            return
        for canvas in self.canvases:
            if not canvas.paused:
                canvas.set_frame(image)

    def _on_video_frame(self, frame):
        if not self.canvases or all(c.paused for c in self.canvases):
            return
        if not self._should_emit_frame():
            return
        if frame is not None and frame.isValid():
            self._push_image(frame.toImage())

    def _on_gif_frame(self, _frame_no):
        if not self.canvases or self.movie is None or all(c.paused for c in self.canvases):
            return
        if not self._should_emit_frame():
            return
        self._push_image(self.movie.currentImage())

    def _set_decoder_paused(self, paused: bool):
        if self._decoder_paused == paused:
            return
        self._decoder_paused = paused
        if self.player is not None:
            if paused:
                self.player.pause()
            else:
                self.player.play()
        if self.movie is not None:
            self.movie.setPaused(paused)

    def _check_fullscreen(self):
        if self.active_kind not in ("video", "gif") or not self.canvases:
            return
        ignore = {int(c.winId()) for c in self.canvases}
        fs_monitors = detect_fullscreen_monitors(self.monitors, ignore)
        for canvas in self.canvases:
            if self.fit_mode == "span":
                # In span mode, pause if all spanned monitors are fullscreen
                canvas.set_paused(all(mid in fs_monitors for mid in canvas.monitor_ids))
            else:
                canvas.set_paused(any(mid in fs_monitors for mid in canvas.monitor_ids))
        all_paused = all(c.paused for c in self.canvases)
        self._set_decoder_paused(all_paused)
        if self.audio_out is not None:
            # Mute audio whenever user muted it OR any monitor has a fullscreen app
            self.audio_out.setMuted((not self.audio_enabled) or bool(fs_monitors))


def set_color_filter(enabled):
    # Windows does not reliably activate color filters with a registry write alone.
    old = registry_get(COLOR_FILTER, "Active", 0)
    if not WINDOWS or bool(old) == enabled:
        return
    previous_hotkey = registry_get(COLOR_FILTER, "HotkeyEnabled", 0)
    try:
        registry_set(COLOR_FILTER, {"HotkeyEnabled": 1})
        user32 = ctypes.windll.user32
        for code in (0x5B, 0x11, 0x43):  # Windows + Ctrl + C
            user32.keybd_event(code, 0, 0, 0)
        for code in (0x43, 0x11, 0x5B):
            user32.keybd_event(code, 0, 2, 0)
        time.sleep(0.12)
        if bool(registry_get(COLOR_FILTER, "Active", 0)) != enabled:
            registry_set(COLOR_FILTER, {"Active": int(enabled)})
    finally:
        registry_set(COLOR_FILTER, {"HotkeyEnabled": int(previous_hotkey)})


def idle_seconds():
    if not WINDOWS:
        return 0

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

    info = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


def running_blocked_apps(raw):
    names = {Path(x.strip().strip('"')).name.casefold()
             for x in re.split(r"[,;\n]+", raw) if x.strip()}
    if not names:
        return []
    matches = set()
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info.get("name") or "").casefold()
            if name in names:
                matches.add(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(matches)


def gpu_usage():
    if not WINDOWS:
        return None
    cmd = (
        "$ErrorActionPreference='Stop';"
        "Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
        "| Select-Object Name,UtilizationPercentage | ConvertTo-Json -Compress"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
            text=True, encoding="utf-8", errors="replace", capture_output=True,
            timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or not result.stdout.strip():
            return None
        values = json.loads(result.stdout)
        if isinstance(values, dict):
            values = [values]
        engines = {}
        for item in values:
            name = str(item.get("Name", ""))
            match = re.search(r"(luid_[^_]+_[^_]+_phys_\d+_eng_\d+)_engtype_", name, re.I)
            if not match:
                continue
            try:
                utilization = max(0.0, float(item["UtilizationPercentage"]))
            except (KeyError, ValueError, TypeError):
                continue
            key = match.group(1)
            engines[key] = engines.get(key, 0.0) + utilization
        return round(min(100.0, max(engines.values())), 1) if engines else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


class GPUWorker(QThread):
    measurement = Signal(object)

    def __init__(self):
        super().__init__()
        self.enabled = False
        self.interval = 6

    def run(self):
        while not self.isInterruptionRequested():
            if self.enabled:
                self.measurement.emit(gpu_usage())
            duration = self.interval if self.enabled else 1
            for _ in range(duration * 10):
                if self.isInterruptionRequested():
                    return
                self.msleep(100)


class KeyboardBacklight:
    """Hardware keyboard backlight controller for Windows 10/11.

    Supports:
    - Logitech HID++ 2.0 wireless/BLE/wired keyboards (0x1982 BACKLIGHT2,
      0x1983 BACKLIGHT3, 0x1981 BACKLIGHT; e.g. MX Keys, MX Keys Mini,
      MX Keys S, MX Mechanical, Craft, Signature, Ergo).
    - ASUS ATK WMI laptop keyboard backlights (AsAtkWmi_WMNB).
    - HID LampArray keyboards (UsagePage 0x0059, LampArrayKind == 1).
    """

    LIGHTING_KEY = r"Software\Microsoft\Lighting"

    def __init__(self):
        self.device = None
        if not WINDOWS:
            return
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                        ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]

        class DevInterfaceData(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("InterfaceClassGuid", GUID),
                        ("Flags", wintypes.DWORD), ("Reserved", ctypes.c_size_t)]

        class HiddAttributes(ctypes.Structure):
            _fields_ = [("Size", ctypes.c_ulong), ("VendorID", ctypes.c_ushort),
                        ("ProductID", ctypes.c_ushort), ("VersionNumber", ctypes.c_ushort)]

        class HidpCaps(ctypes.Structure):
            _fields_ = [
                ("Usage", ctypes.c_ushort), ("UsagePage", ctypes.c_ushort),
                ("InputReportByteLength", ctypes.c_ushort),
                ("OutputReportByteLength", ctypes.c_ushort),
                ("FeatureReportByteLength", ctypes.c_ushort),
                ("Reserved", ctypes.c_ushort * 17),
                ("NumberLinkCollectionNodes", ctypes.c_ushort),
                ("NumberInputButtonCaps", ctypes.c_ushort),
                ("NumberInputValueCaps", ctypes.c_ushort),
                ("NumberInputDataIndices", ctypes.c_ushort),
                ("NumberOutputButtonCaps", ctypes.c_ushort),
                ("NumberOutputValueCaps", ctypes.c_ushort),
                ("NumberOutputDataIndices", ctypes.c_ushort),
                ("NumberFeatureButtonCaps", ctypes.c_ushort),
                ("NumberFeatureValueCaps", ctypes.c_ushort),
                ("NumberFeatureDataIndices", ctypes.c_ushort),
            ]

        class Overlapped(ctypes.Structure):
            _fields_ = [
                ("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t),
                ("Offset", wintypes.DWORD), ("OffsetHigh", wintypes.DWORD),
                ("hEvent", ctypes.c_void_p),
            ]

        self.wintypes = wintypes
        self.guid_type = GUID
        self.dev_iface_type = DevInterfaceData
        self.hidd_attr_type = HiddAttributes
        self.hidp_caps_type = HidpCaps
        self.overlapped_type = Overlapped
        self.hid = ctypes.WinDLL("hid", use_last_error=True)
        self.setupapi = ctypes.WinDLL("setupapi", use_last_error=True)
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)

        self.hid.HidD_GetHidGuid.argtypes = [ctypes.POINTER(GUID)]
        self.hid.HidD_GetAttributes.argtypes = [ctypes.c_void_p, ctypes.POINTER(HiddAttributes)]
        self.hid.HidD_GetAttributes.restype = ctypes.c_ubyte
        self.hid.HidD_GetPreparsedData.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        self.hid.HidD_GetPreparsedData.restype = ctypes.c_ubyte
        self.hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
        self.hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HidpCaps)]
        self.hid.HidP_GetCaps.restype = ctypes.c_long
        self.hid.HidD_GetProductString.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        self.hid.HidD_GetProductString.restype = ctypes.c_ubyte
        self.hid.HidD_GetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        self.hid.HidD_GetFeature.restype = ctypes.c_ubyte

        self.setupapi.SetupDiGetClassDevsW.argtypes = [
            ctypes.POINTER(GUID), ctypes.c_wchar_p, ctypes.c_void_p, wintypes.DWORD]
        self.setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
        self.setupapi.SetupDiEnumDeviceInterfaces.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(GUID),
            wintypes.DWORD, ctypes.POINTER(DevInterfaceData)]
        self.setupapi.SetupDiEnumDeviceInterfaces.restype = wintypes.BOOL
        self.setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(DevInterfaceData), ctypes.c_void_p,
            wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.setupapi.SetupDiGetDeviceInterfaceDetailW.restype = wintypes.BOOL
        self.setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]

        self.kernel.CreateFileW.argtypes = [
            ctypes.c_wchar_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
            wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        self.kernel.CreateFileW.restype = ctypes.c_void_p
        self.kernel.DeviceIoControl.argtypes = [
            ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.kernel.DeviceIoControl.restype = wintypes.BOOL
        self.kernel.CreateEventW.argtypes = [
            ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, ctypes.c_wchar_p]
        self.kernel.CreateEventW.restype = ctypes.c_void_p
        self.kernel.ResetEvent.argtypes = [ctypes.c_void_p]
        self.kernel.WriteFile.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.kernel.WriteFile.restype = wintypes.BOOL
        self.kernel.ReadFile.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self.kernel.ReadFile.restype = wintypes.BOOL
        self.kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        self.kernel.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel.CancelIo.argtypes = [ctypes.c_void_p]
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]

    @staticmethod
    def _valid_handle(handle):
        return bool(handle) and handle != ctypes.c_void_p(-1).value

    def _enum_hid_interfaces(self):
        if not WINDOWS:
            return []
        guid = self.guid_type()
        self.hid.HidD_GetHidGuid(ctypes.byref(guid))
        info_set = self.setupapi.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)
        if not self._valid_handle(info_set):
            return []
        entries = []
        detail_cb = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
        try:
            index = 0
            while True:
                iface = self.dev_iface_type(cbSize=ctypes.sizeof(self.dev_iface_type))
                if not self.setupapi.SetupDiEnumDeviceInterfaces(
                        info_set, None, ctypes.byref(guid), index, ctypes.byref(iface)):
                    break
                index += 1
                required = self.wintypes.DWORD(0)
                self.setupapi.SetupDiGetDeviceInterfaceDetailW(
                    info_set, ctypes.byref(iface), None, 0, ctypes.byref(required), None)
                if not required.value:
                    continue
                buf = ctypes.create_string_buffer(required.value)
                ctypes.cast(buf, ctypes.POINTER(self.wintypes.DWORD))[0] = detail_cb
                if not self.setupapi.SetupDiGetDeviceInterfaceDetailW(
                        info_set, ctypes.byref(iface), buf, required.value, None, None):
                    continue
                path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
                handle = self.kernel.CreateFileW(path, 0, 3, None, 3, 0, None)
                if not self._valid_handle(handle):
                    continue
                try:
                    attr = self.hidd_attr_type(Size=ctypes.sizeof(self.hidd_attr_type))
                    if not self.hid.HidD_GetAttributes(handle, ctypes.byref(attr)):
                        continue
                    ppd = ctypes.c_void_p()
                    if not self.hid.HidD_GetPreparsedData(handle, ctypes.byref(ppd)):
                        continue
                    caps = self.hidp_caps_type()
                    ok = self.hid.HidP_GetCaps(ppd, ctypes.byref(caps)) == 0x00110000
                    self.hid.HidD_FreePreparsedData(ppd)
                    if not ok:
                        continue
                    pbuf = ctypes.create_unicode_buffer(128)
                    product = pbuf.value.strip() if self.hid.HidD_GetProductString(
                        handle, pbuf, 256) else ""
                    entries.append({
                        "path": path, "vid": attr.VendorID, "pid": attr.ProductID,
                        "usage_page": caps.UsagePage, "usage": caps.Usage,
                        "in_len": caps.InputReportByteLength,
                        "out_len": caps.OutputReportByteLength,
                        "feat_len": caps.FeatureReportByteLength,
                        "product": product,
                    })
                finally:
                    self.kernel.CloseHandle(handle)
        finally:
            self.setupapi.SetupDiDestroyDeviceInfoList(info_set)
        return entries

    def _hidpp_tx(self, handle, event, dev_idx, feat_idx, func_id, params=b"",
                  wait_ms=900, retries=2):
        sw_id = 0x0A
        for _attempt in range(retries):
            packet = bytearray(20)
            packet[0] = 0x11
            packet[1] = dev_idx
            packet[2] = feat_idx
            packet[3] = ((func_id & 0x0F) << 4) | sw_id
            packet[4:4 + len(params)] = params[:16]
            self.kernel.ResetEvent(event)
            ov_w = self.overlapped_type(hEvent=event)
            written = self.wintypes.DWORD(0)
            out_buf = (ctypes.c_ubyte * 20).from_buffer(packet)
            ok = self.kernel.WriteFile(handle, out_buf, 20, ctypes.byref(written), ctypes.byref(ov_w))
            if not ok:
                if ctypes.get_last_error() != 997:
                    return None
                if self.kernel.WaitForSingleObject(event, wait_ms) != 0:
                    self.kernel.CancelIo(handle)
                    continue
            deadline = time.monotonic() + (wait_ms / 1000.0)
            while time.monotonic() < deadline:
                self.kernel.ResetEvent(event)
                ov_r = self.overlapped_type(hEvent=event)
                in_buf = (ctypes.c_ubyte * 20)()
                read_n = self.wintypes.DWORD(0)
                r_ok = self.kernel.ReadFile(handle, in_buf, 20, ctypes.byref(read_n), ctypes.byref(ov_r))
                if not r_ok:
                    if ctypes.get_last_error() != 997:
                        break
                    remain = max(80, int((deadline - time.monotonic()) * 1000))
                    if self.kernel.WaitForSingleObject(event, remain) != 0:
                        self.kernel.CancelIo(handle)
                        break
                raw = bytes(in_buf)
                if raw[0] not in (0x10, 0x11) or raw[1] != dev_idx:
                    continue
                if raw[2] in (0xFF, 0x8F):
                    return b"ERR"
                if raw[2] == feat_idx and (raw[3] & 0x0F) == sw_id:
                    return raw
        return None

    def _open_overlapped(self, path):
        handle = self.kernel.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000000, None)
        if not self._valid_handle(handle):
            return None, None
        event = self.kernel.CreateEventW(None, True, False, None)
        if not event:
            self.kernel.CloseHandle(handle)
            return None, None
        return handle, event

    def _probe_logitech(self, interfaces):
        candidates = [x for x in interfaces
                      if x["vid"] == 0x046D and x["usage_page"] in (0xFF43, 0xFF00)
                      and x["out_len"] == 20]
        # Prefer direct BLE/wired keyboard HID++ interfaces over multi-device receivers.
        candidates.sort(key=lambda x: 0 if x["usage_page"] == 0xFF43 else 1)
        for item in candidates:
            handle, event = self._open_overlapped(item["path"])
            if not handle:
                continue
            try:
                slots = (0x00, 0x01, 0xFF) if item["usage_page"] == 0xFF43 else (1, 2, 3, 4, 5, 6, 0xFF)
                wait_ms = 1100 if item["usage_page"] == 0xFF43 else 320
                for dev_idx in slots:
                    ver = self._hidpp_tx(handle, event, dev_idx, 0x00, 1, b"\x00\x00\xAA",
                                         wait_ms=wait_ms, retries=2 if dev_idx in (0x00, 1, 0xFF) else 1)
                    if not ver or ver == b"ERR":
                        continue
                    for feat_id in (0x1982, 0x1983, 0x1981):
                        res = self._hidpp_tx(handle, event, dev_idx, 0x00, 0,
                                             bytes([feat_id >> 8, feat_id & 0xFF]),
                                             wait_ms=wait_ms, retries=1)
                        if not res or res == b"ERR" or res[4] == 0:
                            continue
                        feat_idx = res[4]
                        name = item["product"] or "Logitech Keyboard"
                        nm_res = self._hidpp_tx(handle, event, dev_idx, 0x00, 0,
                                                b"\x00\x05", wait_ms=wait_ms, retries=1)
                        if nm_res and nm_res != b"ERR" and nm_res[4] != 0:
                            n_idx = nm_res[4]
                            ln_res = self._hidpp_tx(handle, event, dev_idx, n_idx, 0,
                                                    wait_ms=wait_ms, retries=1)
                            if ln_res and ln_res != b"ERR" and ln_res[4] > 0:
                                total_len = min(48, ln_res[4])
                                raw_name = bytearray()
                                while len(raw_name) < total_len:
                                    part = self._hidpp_tx(handle, event, dev_idx, n_idx, 1,
                                                          bytes([len(raw_name)]),
                                                          wait_ms=wait_ms, retries=1)
                                    if not part or part == b"ERR":
                                        break
                                    raw_name.extend(part[4:])
                                decoded = bytes(raw_name[:total_len]).decode("utf-8", "ignore").strip("\x00 ")
                                if decoded:
                                    name = decoded
                        info = {
                            "backend": f"logitech_{feat_id:04x}",
                            "path": item["path"], "dev_idx": dev_idx,
                            "feat_idx": feat_idx, "name": name,
                            "ble": item["usage_page"] == 0xFF43,
                            "max_level": 7, "options": 0x0D, "supported": 0x3D,
                            "dho": 3, "dhi": 6, "dpow": 60,
                        }
                        state = self._read_logitech_open(handle, event, info)
                        return info, state
            finally:
                self.kernel.CloseHandle(event)
                self.kernel.CloseHandle(handle)
        return None, None

    def _read_logitech_open(self, handle, event, info):
        wait_ms = 1200 if info["ble"] else 400
        if info["backend"] == "logitech_1982":
            rng = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 2,
                                 wait_ms=wait_ms, retries=2)
            if rng and rng != b"ERR" and rng[4] > 1:
                info["max_level"] = max(1, rng[4] - 1)
            cfg = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 0,
                                 wait_ms=wait_ms, retries=2)
            if not cfg or cfg == b"ERR":
                return None
            enabled, options, supported, _eff, level, dho, dhi, dpow = struct.unpack(
                "<BBBHBHHH", cfg[4:16])
            info["options"] = options
            info["supported"] = supported
            info["dho"] = dho or info["dho"] or 3
            info["dhi"] = dhi or info["dhi"] or 6
            info["dpow"] = dpow or info["dpow"] or 60
            power = round(level * 100 / info["max_level"]) if (
                info["max_level"] > 0 and level > 0) else None
            return {"ok": True, "available": True, "name": info["name"],
                    "enabled": bool(enabled), "power": power}
        if info["backend"] == "logitech_1983":
            cur = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 1,
                                 wait_ms=wait_ms, retries=2)
            if not cur or cur == b"ERR":
                return None
            dur = (cur[4] << 8) | cur[5]
            return {"ok": True, "available": True, "name": info["name"],
                    "enabled": dur > 0, "power": None}
        cur = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 0,
                             wait_ms=wait_ms, retries=2)
        if not cur or cur == b"ERR":
            return None
        return {"ok": True, "available": True, "name": info["name"],
                "enabled": cur[4] > 0, "power": None}

    def _write_logitech(self, info, enabled, power):
        handle, event = self._open_overlapped(info["path"])
        if not handle:
            return False
        wait_ms = 1400 if info["ble"] else 450
        try:
            if info["backend"] == "logitech_1982":
                cfg = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 0,
                                     wait_ms=wait_ms, retries=2)
                if cfg and cfg != b"ERR":
                    _en, options, supported, _eff, _lvl, dho, dhi, dpow = struct.unpack(
                        "<BBBHBHHH", cfg[4:16])
                    info["options"] = options
                    info["supported"] = supported
                    if dho:
                        info["dho"] = dho
                    if dhi:
                        info["dhi"] = dhi
                    if dpow:
                        info["dpow"] = dpow
                dho = info["dho"] or 3
                dhi = info["dhi"] or 6
                dpow = info["dpow"] or 60
                perm_ok = bool(info["supported"] & 0x20) and info["max_level"] >= 1
                if enabled:
                    if perm_ok:
                        pct = max(1, min(100, int(power)))
                        hw_level = max(1, min(info["max_level"],
                                              round(1 + (pct - 1) * (info["max_level"] - 1) / 99)))
                        opts = (info["options"] & 0x07) | (0x03 << 3)
                    else:
                        hw_level = 0
                        mode = ((info["options"] >> 3) & 0x03) or (
                            0x01 if (info["supported"] & 0x08) else 0x00)
                        opts = (info["options"] & 0x07) | (mode << 3)
                    payload = struct.pack("<BBBBHHH", 1, opts, 0xFF, hw_level, dho, dhi, dpow)
                else:
                    mode = ((info["options"] >> 3) & 0x03) or (
                        0x01 if (info["supported"] & 0x08) else 0x00)
                    opts = (info["options"] & 0x07) | (mode << 3)
                    payload = struct.pack("<BBBBHHH", 0, opts, 0xFF, 0, dho, dhi, dpow)
                res = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 1,
                                     payload, wait_ms=wait_ms, retries=2)
                return bool(res and res != b"ERR")
            if info["backend"] == "logitech_1983":
                seconds = round(15 + max(1, min(100, int(power))) * 2.85) if enabled else 0
                payload = bytes([(seconds >> 8) & 0xFF, seconds & 0xFF, 0x09])
                res = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 2,
                                     payload, wait_ms=wait_ms, retries=2)
                return bool(res and res != b"ERR")
            val = 20 if enabled else 0
            res = self._hidpp_tx(handle, event, info["dev_idx"], info["feat_idx"], 1,
                                 bytes([val]), wait_ms=wait_ms, retries=2)
            return bool(res and res != b"ERR")
        finally:
            self.kernel.CloseHandle(event)
            self.kernel.CloseHandle(handle)

    def _probe_asus_wmi(self):
        cmd = (
            "$ErrorActionPreference='Stop';"
            "$c=Get-CimInstance -Namespace root\\wmi -ClassName AsAtkWmi_WMNB -ErrorAction Stop;"
            "if($c){'OK'}"
        )
        try:
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                text=True, capture_output=True, timeout=4,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if res.returncode == 0 and "OK" in res.stdout:
                info = {"backend": "asus_wmi", "name": "ASUS Keyboard Backlight", "max_level": 3}
                return info, {"ok": True, "available": True, "name": info["name"],
                              "enabled": None, "power": None}
        except (OSError, subprocess.TimeoutExpired):
            pass
        return None, None

    @staticmethod
    def _write_asus_wmi(enabled, power):
        hw_level = 0 if not enabled else max(1, min(3, math.ceil(max(1, min(100, int(power))) * 3 / 100)))
        arg = 0x80 | hw_level
        cmd = (
            "$ErrorActionPreference='Stop';"
            f"Invoke-CimMethod -Namespace root\\wmi -ClassName AsAtkWmi_WMNB "
            f"-MethodName DEVS -Arguments @{{dev_id=0x00050021;ctrl_param={arg}}} | Out-Null;'OK'"
        )
        try:
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                text=True, capture_output=True, timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return res.returncode == 0 and "OK" in res.stdout
        except (OSError, subprocess.TimeoutExpired):
            return False

    # Direct ASUS ATKACPI driver access (fallback when the AsAtkWmi_WMNB WMI
    # provider is broken: class listed but "Invalid class" on query).
    ATK_IOCTL = 0x0022240C
    ATK_DSTS = 0x53545344
    ATK_DEVS = 0x53564544
    ATK_KBD_BRIGHTNESS = 0x00050021

    def _atk_call(self, method, device_id, value=0):
        handle = self.kernel.CreateFileW("\\\\.\\ATKACPI", 0xC0000000, 3, None, 3, 0x80, None)
        if not self._valid_handle(handle):
            return None
        try:
            inbuf = struct.pack("<IIII", method, 8, device_id, value)
            in_arr = (ctypes.c_ubyte * len(inbuf)).from_buffer_copy(inbuf)
            out_arr = (ctypes.c_ubyte * 16)()
            returned = self.wintypes.DWORD(0)
            ok = self.kernel.DeviceIoControl(handle, self.ATK_IOCTL, in_arr, len(inbuf),
                                             out_arr, 16, ctypes.byref(returned), None)
            if not ok:
                return None
            return struct.unpack_from("<i", bytes(out_arr), 0)[0]
        finally:
            self.kernel.CloseHandle(handle)

    def _probe_asus_atk(self):
        try:
            status = self._atk_call(self.ATK_DSTS, self.ATK_KBD_BRIGHTNESS)
        except (OSError, AttributeError, ctypes.ArgumentError):
            status = None
        # DSTS bit 0x00010000 = device present.
        if status is None or status in (-1, -2) or not (status & 0x00010000):
            return None, None
        info = {"backend": "asus_atk", "name": "ASUS Keyboard Backlight", "max_level": 3}
        level = status & 0x7F
        return info, {"ok": True, "available": True, "name": info["name"],
                      "enabled": level > 0, "power": round(level * 100 / 3) if level else None}

    def _write_asus_atk(self, enabled, power):
        hw_level = 0 if not enabled else max(1, min(3, math.ceil(max(1, min(100, int(power))) * 3 / 100)))
        try:
            res = self._atk_call(self.ATK_DEVS, self.ATK_KBD_BRIGHTNESS, 0x80 | hw_level)
        except (OSError, AttributeError, ctypes.ArgumentError):
            return False
        return res is not None and res != 0xFFFFFFFE and res not in (-1, -2)

    def _probe_lamparray_keyboard(self, interfaces):
        for item in interfaces:
            if item["usage_page"] != 0x0059 or item["usage"] != 0x0001:
                continue
            handle = self.kernel.CreateFileW(item["path"], 0, 3, None, 3, 0, None)
            if not self._valid_handle(handle):
                continue
            try:
                # LampArrayAttributesReport (Report ID 1): LampCount(2), BoundingBox(12), LampArrayKind(4)
                feat_len = max(24, item["feat_len"] or 24)
                for rep_id in (1, 2):
                    buf = (ctypes.c_ubyte * feat_len)()
                    buf[0] = rep_id
                    if self.hid.HidD_GetFeature(handle, buf, feat_len):
                        kind = int.from_bytes(bytes(buf[15:19]), "little")
                        if kind == 1:  # LampArrayKindKeyboard
                            name = item["product"] or "Dynamic Lighting Keyboard"
                            bright = int(registry_get(self.LIGHTING_KEY, "Brightness", 75) or 0)
                            amb = bool(registry_get(self.LIGHTING_KEY, "AmbientLightingEnabled", 1))
                            info = {"backend": "lamparray", "name": name}
                            return info, {"ok": True, "available": True, "name": name,
                                          "enabled": amb and bright > 0,
                                          "power": bright if bright > 0 else None}
            finally:
                self.kernel.CloseHandle(handle)
        return None, None

    def _write_lamparray(self, enabled, power):
        try:
            pct = max(1, min(100, int(power))) if enabled else 0
            registry_set(self.LIGHTING_KEY, {"AmbientLightingEnabled": 1, "Brightness": pct})
            notify_windows()
            return True
        except OSError:
            return False

    def probe(self):
        if not WINDOWS:
            return {"ok": False, "available": False, "name": "", "enabled": None, "power": None}
        interfaces = self._enum_hid_interfaces()
        info, state = self._probe_logitech(interfaces)
        if not info:
            info, state = self._probe_lamparray_keyboard(interfaces)
        if not info:
            info, state = self._probe_asus_wmi()
        if not info:
            info, state = self._probe_asus_atk()
        self.device = info
        if info and state:
            return state
        return {"ok": False, "available": False, "name": "", "enabled": None, "power": None}

    def apply(self, enabled, power):
        if not WINDOWS:
            return {"ok": False, "available": False, "name": "", "enabled": enabled, "power": power}
        if self.device is None:
            self.probe()
        if self.device is None:
            return {"ok": False, "available": False, "name": "", "enabled": enabled, "power": power}
        backend = self.device["backend"]
        ok = False
        if backend.startswith("logitech_"):
            ok = self._write_logitech(self.device, enabled, power)
            if not ok:
                # Re-enumerate once in case the wireless interface path changed.
                self.probe()
                if self.device and self.device["backend"].startswith("logitech_"):
                    ok = self._write_logitech(self.device, enabled, power)
        elif backend == "asus_wmi":
            ok = self._write_asus_wmi(enabled, power)
            if not ok:
                ok = self._write_asus_atk(enabled, power)
                if ok:
                    self.device = dict(self.device, backend="asus_atk")
        elif backend == "asus_atk":
            ok = self._write_asus_atk(enabled, power)
        elif backend == "lamparray":
            ok = self._write_lamparray(enabled, power)
        return {
            "ok": ok, "available": self.device is not None,
            "name": self.device["name"] if self.device else "",
            "enabled": enabled, "power": power,
        }


class KeyboardWorker(QThread):
    """Executes keyboard HID/WMI operations off the GUI thread, coalescing rapid updates."""

    state_ready = Signal(object)

    def __init__(self):
        super().__init__()
        self.controller = KeyboardBacklight()
        self._lock = threading.Lock()
        self._event = threading.Event()
        self._probe_pending = False
        self._apply_target = None  # (enabled, power)

    def request_probe(self):
        with self._lock:
            self._probe_pending = True
            self._event.set()

    def request_apply(self, enabled, power):
        with self._lock:
            self._apply_target = (bool(enabled), int(power))
            self._event.set()

    def stop(self):
        self.requestInterruption()
        self._event.set()

    def run(self):
        while not self.isInterruptionRequested():
            self._event.wait(0.5)
            if self.isInterruptionRequested():
                return
            with self._lock:
                do_probe = self._probe_pending
                target = self._apply_target
                self._probe_pending = False
                self._apply_target = None
                self._event.clear()
            if target is not None:
                result = self.controller.apply(target[0], target[1])
                result["action"] = "apply"
                self.state_ready.emit(result)
            elif do_probe:
                result = self.controller.probe()
                result["action"] = "probe"
                self.state_ready.emit(result)


def _draw_moon_mark(size, margin):
    """Draw the Byte Auto Theme circular moon mark on a transparent square pixmap."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    scale = (64.0 - 2.0 * margin) / 50.0
    painter.scale(size / 64.0, size / 64.0)
    painter.translate(margin - 7.0 * scale, margin - 7.0 * scale)
    painter.scale(scale, scale)
    painter.setPen(Qt.NoPen)
    # All shapes stay inside the 64×64 virtual canvas, including their edges.
    painter.setBrush(QColor("#17202c"))
    painter.drawEllipse(QRectF(7, 7, 50, 50))
    painter.setBrush(QColor("#edaa54"))
    painter.drawEllipse(QRectF(9, 9, 46, 46))
    painter.setBrush(QColor("#17202c"))
    painter.drawEllipse(QRectF(21, 9, 34, 36))
    painter.setBrush(QColor("#f6d599"))
    painter.drawEllipse(QRectF(14, 17, 4, 4))
    painter.end()
    return pixmap


def app_icon():
    """Draw a complete, inset moon mark at every Windows icon size."""
    icon = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        icon.addPixmap(_draw_moon_mark(size, 7.0))
    return icon


def tray_icon():
    """Draw the same moon mark filling the tray tile so taskbars (Smooth) never invert it.

    Smooth's `for_dark` keeps dark-backed colored icons intact when opaque pixels cover >70%
    of the square (`tile`) and >5% are bright/colored (`seen`). Using a 0.5/64 margin fills
    ~74-76% of the square at every tray size (16-64 px) with ~40% amber crescent, so neither
    `for_dark` nor `for_light` alters its colors.
    """
    icon = QIcon()
    icon.setIsMask(False)
    for size in (16, 20, 24, 32, 40, 48, 64):
        icon.addPixmap(_draw_moon_mark(size, 0.5))
    return icon


THEME = {}


class FunButton(QPushButton):
    """QPushButton with an eased hover glow, press dim and a click ripple."""

    def __init__(self, *args):
        super().__init__(*args)
        self.setCursor(Qt.PointingHandCursor)
        self._hover = 0.0
        self._press = 0.0
        self._ripples = []
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(160)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._set_hover)
        self._press_anim = QVariantAnimation(self)
        self._press_anim.setDuration(110)
        self._press_anim.valueChanged.connect(self._set_press)

    def _set_hover(self, value):
        self._hover = float(value)
        self.update()

    def _set_press(self, value):
        self._press = float(value)
        self.update()

    @staticmethod
    def _animate(animation, current, target):
        animation.stop()
        animation.setStartValue(current)
        animation.setEndValue(target)
        animation.start()

    def enterEvent(self, event):
        self._animate(self._hover_anim, self._hover, 1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate(self._hover_anim, self._hover, 0.0)
        self._animate(self._press_anim, self._press, 0.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.isEnabled():
            self._animate(self._press_anim, self._press, 1.0)
            ripple = {"pos": event.position(), "t": 0.0}
            animation = QVariantAnimation(self)
            animation.setDuration(520)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            animation.setEasingCurve(QEasingCurve.OutQuad)

            def step(value, r=ripple):
                r["t"] = float(value)
                self.update()

            def finish(r=ripple, a=animation):
                if r in self._ripples:
                    self._ripples.remove(r)
                a.deleteLater()
                self.update()

            animation.valueChanged.connect(step)
            animation.finished.connect(finish)
            self._ripples.append(ripple)
            animation.start()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._animate(self._press_anim, self._press, 0.0)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if (not (self._hover or self._press or self._ripples) or not self.isEnabled()
                or self.objectName() == "link"):
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 7, 7)
        painter.setClipPath(clip)
        painter.setPen(Qt.NoPen)
        is_primary = self.objectName() == "primary"
        if THEME.get("dark", True) or is_primary:
            hover = QColor(255, 255, 255, int(26 * self._hover))
        else:
            hover = QColor(THEME.get("primary", "#138d9c"))
            hover.setAlpha(int(24 * self._hover))
        painter.setBrush(hover)
        painter.drawRect(rect)
        if self._press:
            painter.setBrush(QColor(0, 0, 0, int(38 * self._press)))
            painter.drawRect(rect)
        radius_max = math.hypot(rect.width(), rect.height())
        for ripple in self._ripples:
            t = ripple["t"]
            color = QColor(255, 255, 255) if is_primary else QColor(THEME.get("primary", "#39b8bc"))
            color.setAlpha(int(100 * (1.0 - t)))
            painter.setBrush(color)
            r = radius_max * (0.12 + 0.88 * t)
            painter.drawEllipse(ripple["pos"], r, r)
        painter.end()


class ToggleSwitch(QCheckBox):
    """A checkbox drawn as an animated pill switch; text stays to the right."""

    TRACK_W, TRACK_H = 32, 18

    def __init__(self, *args):
        super().__init__(*args)
        self.setCursor(Qt.PointingHandCursor)
        self._pos = 1.0 if self.isChecked() else 0.0
        self._hover = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.OutBack)
        self._anim.valueChanged.connect(self._set_pos)
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(140)
        self._hover_anim.valueChanged.connect(self._set_hover)
        self.toggled.connect(self._toggled)

    def _set_pos(self, value):
        self._pos = float(value)
        self.update()

    def _set_hover(self, value):
        self._hover = float(value)
        self.update()

    def _toggled(self, checked):
        target = 1.0 if checked else 0.0
        self._anim.stop()
        if not self.isVisible():
            self._set_pos(target)
            return
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(target)
        self._anim.start()

    def _fade_hover(self, target):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def enterEvent(self, event):
        self._fade_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._fade_hover(0.0)
        super().leaveEvent(event)

    def sizeHint(self):
        metrics = self.fontMetrics()
        text_width = metrics.horizontalAdvance(self.text()) if self.text() else 0
        width = self.TRACK_W + 6 + (9 + text_width if text_width else 0) + 2
        return QSize(width, max(self.TRACK_H + 10, metrics.height() + 10))

    def minimumSizeHint(self):
        return QSize(self.TRACK_W + 6, self.sizeHint().height())

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(0.45)
        primary = QColor(THEME.get("primary", "#39b8bc"))
        off = QColor(THEME.get("switch_off", "#3a4a5e"))
        t = max(0.0, min(1.0, self._pos))
        track = QColor(
            round(off.red() + (primary.red() - off.red()) * t),
            round(off.green() + (primary.green() - off.green()) * t),
            round(off.blue() + (primary.blue() - off.blue()) * t))
        top = (self.height() - self.TRACK_H) / 2
        track_rect = QRectF(3, top, self.TRACK_W, self.TRACK_H)
        painter.setPen(Qt.NoPen)
        if self._hover:
            glow = QColor(primary)
            glow.setAlpha(int(60 * self._hover))
            painter.setBrush(glow)
            halo = track_rect.adjusted(-3, -3, 3, 3)
            painter.drawRoundedRect(halo, halo.height() / 2, halo.height() / 2)
        painter.setBrush(track)
        painter.drawRoundedRect(track_rect, self.TRACK_H / 2, self.TRACK_H / 2)
        base_knob = self.TRACK_H - 6
        knob = base_knob + 2 * self._hover
        travel = self.TRACK_W - 6 - base_knob
        x = track_rect.left() + 3 + self._pos * travel - self._hover
        painter.setBrush(QColor(0, 0, 0, 40))
        painter.drawEllipse(QRectF(x, top + (self.TRACK_H - knob) / 2 + 1, knob, knob))
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(x, top + (self.TRACK_H - knob) / 2, knob, knob))
        if self.text():
            painter.setOpacity(painter.opacity())
            painter.setPen(QColor(THEME.get("text", "#e8f0fb")))
            painter.setFont(self.font())
            text_rect = self.rect().adjusted(int(track_rect.right()) + 9, 0, 0, 0)
            painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft,
                             self.fontMetrics().elidedText(self.text(), Qt.ElideRight, text_rect.width()))
        if self.hasFocus() and self.focusReason_visible():
            painter.setPen(QPen(primary, 1.2))
            painter.setBrush(Qt.NoBrush)
            ring = track_rect.adjusted(-2, -2, 2, 2)
            painter.drawRoundedRect(ring, ring.height() / 2, ring.height() / 2)
        painter.end()

    def focusReason_visible(self):
        return QApplication.focusWidget() is self and getattr(self, "_keyboard_focus", False)

    def focusInEvent(self, event):
        self._keyboard_focus = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason)
        super().focusInEvent(event)


def arrow_images(color, hover_color):
    """Render tiny chevron PNGs once per color; QSS can only reference files."""
    folder = Path(os.environ.get("TEMP") or Path.home()) / APP / "ui"
    paths = {}
    for name, up, tint in (("up", True, color), ("down", False, color),
                           ("up_hover", True, hover_color), ("down_hover", False, hover_color)):
        path = folder / f"{name}_{tint.lstrip('#')}.png"
        if not path.is_file():
            try:
                folder.mkdir(parents=True, exist_ok=True)
                pixmap = QPixmap(18, 12)
                pixmap.fill(Qt.transparent)
                painter = QPainter(pixmap)
                painter.setRenderHint(QPainter.Antialiasing)
                pen = QPen(QColor(tint), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                painter.setPen(pen)
                if up:
                    painter.drawPolyline([QPointF(3, 9), QPointF(9, 3), QPointF(15, 9)])
                else:
                    painter.drawPolyline([QPointF(3, 3), QPointF(9, 9), QPointF(15, 3)])
                painter.end()
                pixmap.save(str(path), "PNG")
            except OSError:
                pass
        paths[name] = path.as_posix()
    return paths


def stylesheet(dark):
    palette = ({
        "bg": "#0d1119", "card": "#161e2a", "text": "#e8f0fb", "muted": "#a2b4c8",
        "edge": "#324052", "input": "#212d3c", "hover": "#2b3a4c",
        "primary": "#39b8bc", "primary_text": "#07171c", "tab": "#1b2634",
        "selected": "#324b5c", "positive": "#e6a257", "switch_off": "#3b4a5d",
        "pressed": "#24364a",
    } if dark else {
        "bg": "#f4f7fb", "card": "#ffffff", "text": "#233548", "muted": "#64788d",
        "edge": "#c8d5e3", "input": "#f9fbff", "hover": "#e2edf7",
        "primary": "#138d9c", "primary_text": "#ffffff", "tab": "#e8eff6",
        "selected": "#c8e8ed", "positive": "#b46a22", "switch_off": "#b9c8d8",
        "pressed": "#d3e3f0",
    })
    c = palette
    THEME.clear()
    THEME.update(palette, dark=dark)
    arrows = arrow_images(c["muted"], c["primary"])
    return f"""
        QWidget {{ background: {c['bg']}; color: {c['text']}; font: 9pt 'Segoe UI'; }}
        QMainWindow {{ background: {c['bg']}; }}
        QFrame#panel {{ background: {c['card']}; border: 1px solid {c['edge']}; border-radius: 9px; }}
        QLabel, QCheckBox {{ background: transparent; }}
        QLabel#title {{ font-size: 15pt; font-weight: 750; }}
        QLabel#hint {{ color: {c['muted']}; font-size: 8.5pt; }}
        QLabel#status {{ color: {c['muted']}; font-size: 8.5pt; }}
        QCheckBox {{ spacing: 8px; padding: 4px 1px; }}
        QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px;
                             background: {c['input']}; border: 1px solid {c['edge']}; }}
        QCheckBox::indicator:checked {{ background: {c['primary']}; border: 1px solid {c['primary']}; }}
        QLabel#hint[warn="true"] {{ color: {c['positive']}; }}
        QLabel#hint[flash="true"] {{ color: {c['primary']}; font-weight: 700; }}
        QWidget#plain {{ background: transparent; }}
        QLabel#heading {{ font-weight: 700; }}
        QLineEdit, QTimeEdit, QSpinBox, QComboBox {{
            background: {c['input']}; border: 1px solid {c['edge']}; border-radius: 6px;
            padding: 6px 8px; min-height: 19px;
        }}
        QLineEdit:hover, QTimeEdit:hover, QSpinBox:hover, QComboBox:hover {{ border-color: {c['primary']}; }}
        QLineEdit:focus, QTimeEdit:focus, QSpinBox:focus, QComboBox:focus {{
            border: 1px solid {c['primary']}; background: {c['card']}; }}
        QTimeEdit, QSpinBox {{ padding-left: 8px; padding-right: 22px; }}
        QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
            subcontrol-origin: border; width: 20px; border: none; background: transparent; }}
        QAbstractSpinBox::up-button {{ subcontrol-position: top right; border-top-right-radius: 6px; }}
        QAbstractSpinBox::down-button {{ subcontrol-position: bottom right; border-bottom-right-radius: 6px; }}
        QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: {c['hover']}; }}
        QAbstractSpinBox::up-arrow {{ image: url({arrows['up']}); width: 9px; height: 6px; }}
        QAbstractSpinBox::down-arrow {{ image: url({arrows['down']}); width: 9px; height: 6px; }}
        QAbstractSpinBox::up-arrow:hover {{ image: url({arrows['up_hover']}); }}
        QAbstractSpinBox::down-arrow:hover {{ image: url({arrows['down_hover']}); }}
        QComboBox::down-arrow {{ image: url({arrows['down']}); width: 9px; height: 6px; }}
        QComboBox::down-arrow:hover {{ image: url({arrows['down_hover']}); }}
        QComboBox[flash="true"] {{ border: 2px solid {c['primary']}; background: {c['selected']}; }}
        QComboBox::drop-down {{ border: none; width: 22px; }}
        QComboBox QAbstractItemView {{ background: {c['card']};
                                      selection-background-color: {c['selected']}; }}
        QPushButton {{ background: {c['tab']}; border: 1px solid {c['edge']};
                       border-radius: 7px; padding: 7px 10px; font-weight: 600; }}
        QPushButton:hover {{ border-color: {c['primary']}; }}
        QPushButton:pressed {{ background: {c['pressed']}; padding-top: 8px; padding-bottom: 6px; }}
        QPushButton:checked {{ background: {c['selected']}; border-color: {c['primary']}; }}
        QPushButton:disabled {{ color: {c['muted']}; border-color: {c['edge']}; }}
        QPushButton#nav {{ border-radius: 7px; padding: 8px 3px; }}
        QPushButton#nav:checked {{ background: {c['primary']}; color: {c['primary_text']};
                                   border-color: {c['primary']}; }}
        QPushButton#primary {{ background: {c['primary']}; color: {c['primary_text']}; border-color: {c['primary']}; }}
        QPushButton#primary:pressed {{ background: {c['primary']}; }}
        QPushButton#link {{ background: transparent; border: none; color: {c['primary']};
                            padding: 2px 2px; text-align: left; }}
        QPushButton#link:hover {{ text-decoration: underline; }}
        QPushButton#danger {{ color: {c['positive']}; }}
        QPushButton#danger:hover {{ border-color: {c['positive']}; }}
        QPushButton#mini {{ padding: 5px 7px; min-width: 21px; }}
        QProgressBar {{ background: {c['input']}; border: 1px solid {c['edge']};
                        border-radius: 4px; min-height: 9px; max-height: 9px; text-align: center; }}
        QProgressBar::chunk {{ background: {c['primary']}; border-radius: 4px; }}
        QSlider::groove:horizontal {{ background: {c['edge']}; height: 6px; border-radius: 3px; }}
        QSlider::sub-page:horizontal {{ background: {c['primary']}; border-radius: 3px; }}
        QSlider::handle:horizontal {{ background: {c['primary']}; width: 13px;
                                      margin: -5px 0; border-radius: 6px; }}
        QSlider::handle:horizontal:hover {{ background: {c['text']}; width: 15px; margin: -6px 0;
                                            border-radius: 7px; }}
        QScrollArea {{ background: transparent; border: none; }}
        QScrollBar:vertical {{ background: transparent; width: 7px; margin: 2px 0; }}
        QScrollBar::handle:vertical {{ background: {c['edge']}; min-height: 28px; border-radius: 3px; }}
        QScrollBar::handle:vertical:hover {{ background: {c['primary']}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        QToolTip {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['edge']}; }}
    """


class TrayMenu(QMenu):
    """Windows 11 style tray menu; same colors and spacing as Byte Notes."""

    COLORS = {
        False: {"back": "#f9f9f9", "text": "#1a1a1c", "hover": "#e8e8ea",
                "line": "#dedee2", "border": "#d6d6da"},
        True: {"back": "#272729", "text": "#f0f0f2", "hover": "#3a3a3e",
               "line": "#3e3e42", "border": "#3a3a3e"},
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        # Windows draws the shadow together with the rounded corners.
        self.setWindowFlag(Qt.NoDropShadowWindowHint, True)
        self.setMinimumWidth(120)

    def set_dark(self, dark):
        c = self.COLORS[bool(dark)]
        self.setStyleSheet(f"""
            QMenu {{ background: {c['back']}; color: {c['text']}; border: none;
                     padding: 5px 0px; font: 9.75pt 'Segoe UI'; }}
            QMenu::item {{ background: transparent; border-radius: 5px;
                           margin: 2px 5px; padding: 6px 11px 7px 11px; }}
            QMenu::item:selected {{ background: {c['hover']}; }}
            QMenu::separator {{ background: {c['line']}; height: 1px; margin: 5px 9px; }}
        """)
        if not WINDOWS:
            return
        try:
            dwm = ctypes.WinDLL("dwmapi")
            handle = ctypes.c_void_p(int(self.winId()))
            border = QColor(c["border"])
            color_ref = border.red() | border.green() << 8 | border.blue() << 16
            # 33: rounded corners, 34: border color. Windows 10 ignores both.
            for attribute, number in ((33, 2), (34, color_ref)):
                value = ctypes.c_int(number)
                dwm.DwmSetWindowAttribute(handle, attribute,
                                          ctypes.byref(value), ctypes.sizeof(value))
        except (OSError, AttributeError):
            pass


def kelvin_rgb(kelvin):
    """Approximate RGB proportions for a black-body white point."""
    t = max(1900.0, min(7500.0, float(kelvin))) / 100.0
    r = 255.0 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = (99.4708025861 * math.log(t) - 161.1195681661) if t <= 66 else (288.1221695283 * (t - 60) ** -0.0755148492)
    b = (0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307) if t <= 66 else 255.0
    return tuple(max(0.0, min(1.0, c / 255.0)) for c in (r, g, b))


def daylight_weight(hour, sunrise, sunset, transition_minutes):
    """0 at night, 1 at noon; smooths both boundaries over N minutes."""
    width = max(15, transition_minutes) / 60.0

    def smoothstep(value):
        v = max(0.0, min(1.0, value))
        return v * v * (3 - 2 * v)

    morning = smoothstep((hour - sunrise) / width + 0.5)
    evening = 1.0 - smoothstep((hour - sunset) / width + 0.5)
    return max(0.0, min(1.0, morning * evening))


class DisplayGamma:
    """Apply/restore a gamma LUT independently for every active Windows display.

    Windows can reset gamma ramps when a theme, driver, HDR mode or monitor
    topology changes. The active display list and current ramps are checked on
    each update instead of relying on one cached, potentially stale DC.

    Windows/GDI drivers can refuse or silently ignore gamma changes, notably
    with HDR. Read-back is best-effort verification, not a hardware guarantee.
    """

    # Tolerance for display-driver quantization of 16-bit LUT entries.
    READBACK_TOLERANCE = 1024

    def __init__(self):
        self.displays = {}       # logical display name -> {dc, original}
        self.targets = {}        # logical display name -> {rect, id, label}
        self.profile_for_monitor = {}
        self.applied_names = []
        self.failed_names = []
        self._topology = None
        self._reopen = False
        self._held_failures = set()  # drivers that reject independent gamma LUTs
        if not WINDOWS:
            return

        from ctypes import wintypes

        class MonitorInfoEx(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
                ("szDevice", wintypes.WCHAR * 32),
            ]

        class DisplayDevice(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
                ("DeviceString", wintypes.WCHAR * 128),
                ("StateFlags", wintypes.DWORD),
                ("DeviceID", wintypes.WCHAR * 128),
                ("DeviceKey", wintypes.WCHAR * 128),
            ]

        self.device_type = DisplayDevice
        self.monitor_info_type = MonitorInfoEx
        self.monitor_callback_type = ctypes.WINFUNCTYPE(
            ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.POINTER(wintypes.RECT), ctypes.c_ssize_t)
        self.gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.EnumDisplayMonitors.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, self.monitor_callback_type,
            ctypes.c_ssize_t,
        ]
        self.user32.EnumDisplayMonitors.restype = ctypes.c_int
        self.user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.user32.GetMonitorInfoW.restype = ctypes.c_int
        self.user32.EnumDisplayDevicesW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_uint, ctypes.POINTER(DisplayDevice), ctypes.c_uint]
        self.user32.EnumDisplayDevicesW.restype = ctypes.c_int
        self.gdi.CreateDCW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p,
                                        ctypes.c_wchar_p, ctypes.c_void_p]
        self.gdi.CreateDCW.restype = ctypes.c_void_p
        self.gdi.GetDeviceGammaRamp.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.gdi.GetDeviceGammaRamp.restype = ctypes.c_int
        self.gdi.SetDeviceGammaRamp.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.gdi.SetDeviceGammaRamp.restype = ctypes.c_int
        self.gdi.DeleteDC.argtypes = [ctypes.c_void_p]
        self.gdi.DeleteDC.restype = ctypes.c_int

    def mark_display_change(self):
        """Invalidate monitor DCs after Windows has changed the display layout."""
        self._reopen = True

    def _enumerate_monitors(self):
        """Identify each active desktop target by Windows PnP monitor identity."""
        monitors = {}

        def receive(monitor, _hdc, _rect, _context):
            info = self.monitor_info_type()
            info.cbSize = ctypes.sizeof(info)
            if self.user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                name = info.szDevice
                rect = info.rcMonitor
                device = self.device_type()
                device.cb = ctypes.sizeof(device)
                # EnumDisplayDevices(display-name, 0) resolves monitor name/ID.
                valid = bool(self.user32.EnumDisplayDevicesW(name, 0,
                                                              ctypes.byref(device), 0))
                # DeviceID is normally the monitor's PnP instance identifier.
                identity = (device.DeviceID.strip() if valid else "") or name
                description = (device.DeviceString.strip() if valid else "")
                label = name.rsplit(chr(92), 1)[-1]
                if description and not description.lower().startswith('generic pnp'):
                    label += " · " + description
                label += f" ({rect.right - rect.left}×{rect.bottom - rect.top})"
                if info.dwFlags & 1:
                    label += " ★"
                monitors[name] = {
                    "rect": (rect.left, rect.top, rect.right, rect.bottom),
                    "id": identity.casefold(), "label": label,
                }
            return 1

        callback = self.monitor_callback_type(receive)
        self.user32.EnumDisplayMonitors(None, None, callback, 0)
        # Two identical monitors can share a reported model ID. Avoid mixing
        # their profiles by including the logical output in that case.
        identities = [info["id"] for info in monitors.values()]
        for name, info in monitors.items():
            if identities.count(info["id"]) > 1:
                info["id"] += "|" + name.casefold()
        return monitors

    def list_monitors(self):
        self._refresh_displays()
        return [(name, info["id"], info["label"])
                for name, info in sorted(self.targets.items())]

    def _read_ramp(self, dc):
        ramp = (ctypes.c_ushort * 768)()
        if self.gdi.GetDeviceGammaRamp(dc, ctypes.byref(ramp)):
            return ramp
        return None

    def _open_display(self, name, old_state=None):
        # The GDI device name (e.g. r"\.\DISPLAY2") targets a particular
        # monitor; a plain desktop DC would usually target the primary screen.
        dc = self.gdi.CreateDCW("DISPLAY", name, None, None)
        if not dc:
            return None
        original = self._read_ramp(dc)
        if original is None:
            self.gdi.DeleteDC(dc)
            return None
        # Preserve the pre-adjustment calibration across mode/layout changes.
        # Never use an already color-adjusted ramp as a new baseline.
        if old_state is not None:
            original = old_state["original"]
        return {"dc": dc, "original": original}

    def _refresh_displays(self):
        if not WINDOWS:
            self.targets = {}
            return
        targets = self._enumerate_monitors()
        topology = tuple(sorted((name, v["rect"], v["id"])
                                for name, v in targets.items()))
        if topology == self._topology and not self._reopen and len(self.displays) == len(targets):
            self.targets = targets
            return

        previous = self.displays
        current = {}
        for name in targets:
            old = previous.get(name)
            if old and topology == self._topology and not self._reopen:
                current[name] = old
                continue
            # A different monitor on the same DISPLAY output must not inherit
            # the old monitor's calibration table.
            old_identity = getattr(self, "_previous_ids", {}).get(name)
            replacement = self._open_display(
                name, old if old_identity == targets[name]["id"] else None)
            if replacement is not None:
                current[name] = replacement

        # When the monitor configuration changes, the old contexts can be
        # invalid; don't attempt restoration through those stale handles.
        for state in previous.values():
            if state not in current.values():
                self.gdi.DeleteDC(state["dc"])

        self.displays = current
        self.targets = targets
        self._previous_ids = {name: v["id"] for name, v in targets.items()}
        if topology != self._topology:
            self._held_failures.clear()
        self._topology = topology
        self._reopen = False

    @staticmethod
    def _ramp_for(original, scales):
        ramp = (ctypes.c_ushort * 768)()
        for channel in range(3):
            offset = 256 * channel
            scale = scales[channel]
            for i in range(256):
                ramp[offset + i] = min(65535, round(original[offset + i] * scale))
        return ramp

    @classmethod
    def _approximately_equal(cls, current, wanted):
        if current is None:
            return False
        # Sampling is sufficient to detect the usual Windows gamma resets.
        return all(abs(int(current[channel * 256 + index]) -
                       int(wanted[channel * 256 + index])) <= cls.READBACK_TOLERANCE
                   for channel in range(3)
                   for index in (0, 32, 64, 128, 192, 255))

    @staticmethod
    def safe_profile(raw):
        if not isinstance(raw, dict):
            raw = {}
        def bound(key, default, lo, hi):
            try:
                return max(lo, min(hi, int(raw.get(key, default))))
            except (ValueError, TypeError):
                return default
        return {
            "enabled": bool(raw.get("enabled", True)),
            "offset": bound("offset", 0, -2000, 2000),
            "dim": bound("dim", 0, 0, 20),
            "red": bound("red", 100, 65, 100),
            "green": bound("green", 100, 65, 100),
            "blue": bound("blue", 100, 65, 100),
        }

    def apply(self, kelvin, dim_percent, force=False, profiles=None):
        self.applied_names = []
        self.failed_names = []
        self._refresh_displays()
        if not self.targets:
            return False
        profiles = profiles or {}
        reference = kelvin_rgb(6500)
        wanted_for = {}
        # Each logical desktop monitor gets an independent gamma LUT.
        for name, info in self.targets.items():
            state = self.displays.get(name)
            if state is None:
                self.failed_names.append(name)
                continue
            correction = self.safe_profile(profiles.get(info["id"]))
            if not correction["enabled"]:
                wanted = state["original"]
            else:
                temp = max(2700, min(7500, kelvin + correction["offset"]))
                brightness = 1.0 - max(0, min(40, dim_percent + correction["dim"])) / 100.0
                rgb = kelvin_rgb(temp)
                scales = [max(.54, min(1.0, rgb[i] /
                          max(.001, reference[i]) * brightness *
                          (correction[("red", "green", "blue")[i]] / 100.0)))
                          for i in range(3)]
                wanted = self._ramp_for(state["original"], scales)
            wanted_for[name] = wanted
            present = self._read_ramp(state["dc"])
            if (force or name not in self._held_failures) and (
                    force or not self._approximately_equal(present, wanted)):
                if self.gdi.SetDeviceGammaRamp(state["dc"], ctypes.byref(wanted)):
                    state["was_modified"] = bool(correction["enabled"])
        # Verify AFTER all writes. Some GPU drivers use one gamma LUT for
        # multiple outputs, so a later write may overwrite the first.
        for name, wanted in wanted_for.items():
            current = self._read_ramp(self.displays[name]["dc"])
            if self._approximately_equal(current, wanted):
                self.applied_names.append(name)
            else:
                self.failed_names.append(name)
        # Avoid repeatedly flickering a shared hardware gamma LUT every 10s.
        # A forced update (user edit/theme change) retries the affected output.
        self._held_failures = set(self.failed_names)
        return bool(self.applied_names) and not self.failed_names

    def restore(self):
        if not WINDOWS:
            return
        self._refresh_displays()
        for state in self.displays.values():
            self.gdi.SetDeviceGammaRamp(state["dc"],
                                         ctypes.byref(state["original"]))
            self.gdi.DeleteDC(state["dc"])
        self.displays.clear()
        self.targets.clear()
        self.applied_names.clear()
        self.failed_names.clear()
        self._topology = None
        self._reopen = False
        self._held_failures.clear()


class MonitorSettingsDialog(QDialog):
    """Edits persisted per-monitor gamma corrections without touching other monitors."""

    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle(owner.t("monitor_options"))
        self.setMinimumSize(470, 490)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        body = QVBoxLayout(self)
        body.setSpacing(10)
        body.addWidget(QLabel(owner.t("monitor_choose")))
        self.monitor_select = QComboBox()
        self.monitor_select.currentIndexChanged.connect(self.select_monitor)
        body.addWidget(self.monitor_select)
        self.enabled = ToggleSwitch(owner.t("monitor_enabled"))
        self.enabled.toggled.connect(self.save)
        body.addWidget(self.enabled)
        self.sliders = {}
        self.value_labels = {}
        for key, text_key, lo, hi, step, suffix in (
            ("offset", "monitor_offset", -2000, 2000, 50, " K"),
            ("dim", "monitor_dim", 0, 20, 1, "%"),
            ("red", "monitor_red", 65, 100, 1, "%"),
            ("green", "monitor_green", 65, 100, 1, "%"),
            ("blue", "monitor_blue", 65, 100, 1, "%"),
        ):
            line = QHBoxLayout()
            title = QLabel(owner.t(text_key))
            title.setMinimumWidth(140)
            line.addWidget(title)
            slider = QSlider(Qt.Horizontal)
            slider.setRange(lo, hi)
            slider.setSingleStep(step)
            slider.setPageStep(step)
            line.addWidget(slider, 1)
            amount = QLabel()
            amount.setMinimumWidth(66)
            amount.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            line.addWidget(amount)
            body.addLayout(line)
            self.sliders[key] = slider
            self.value_labels[key] = amount
            slider.valueChanged.connect(lambda _value, k=key, a=amount, su=suffix:
                                        self.slider_changed(k, a, su))
        self.status = QLabel()
        self.status.setObjectName("hint")
        self.status.setWordWrap(True)
        body.addWidget(self.status)
        note = QLabel(owner.t("monitor_note"))
        note.setObjectName("hint")
        note.setWordWrap(True)
        body.addWidget(note)
        buttons = QHBoxLayout()
        choose_tint = FunButton(owner.t("monitor_pick"))
        choose_tint.clicked.connect(self.choose_tint)
        buttons.addWidget(choose_tint)
        reset = FunButton(owner.t("monitor_reset"))
        reset.clicked.connect(self.reset_selected)
        buttons.addWidget(reset)
        close = FunButton(owner.t("monitor_close"))
        close.clicked.connect(self.close)
        buttons.addWidget(close)
        body.addLayout(buttons)
        self.loading = False
        self.refresh_monitors()

    def refresh_monitors(self):
        old = self.monitor_select.currentData()
        entries = self.owner.gamma.list_monitors()
        self.monitor_select.blockSignals(True)
        self.monitor_select.clear()
        for _device_name, identity, label in entries:
            self.monitor_select.addItem(label, identity)
        if old:
            idx = self.monitor_select.findData(old)
            if idx >= 0:
                self.monitor_select.setCurrentIndex(idx)
        self.monitor_select.blockSignals(False)
        self.select_monitor()

    def select_monitor(self, *_args):
        self.loading = True
        identity = self.monitor_select.currentData()
        if identity is None:
            self.enabled.setChecked(False)
            self.status.setText(self.owner.t("monitor_empty"))
            profile = DisplayGamma.safe_profile({"enabled": False})
        else:
            profile = DisplayGamma.safe_profile(
                self.owner.monitor_profiles.get(identity))
            self.status.setText(self.monitor_select.currentText())
        self.enabled.setChecked(profile["enabled"])
        self.enabled.setEnabled(identity is not None)
        for key, slider in self.sliders.items():
            slider.setValue(profile[key])
            slider.setEnabled(bool(identity is not None and profile["enabled"]))
        for key, slider in self.sliders.items():
            self.slider_changed(key, self.value_labels[key],
                                " K" if key == "offset" else "%", save=False)
        self.loading = False

    def slider_changed(self, key, label, suffix, save=True):
        if label is not None:
            value = self.sliders[key].value()
            label.setText((f"{value:+d}" if key == "offset" else str(value)) + suffix)
        if save:
            self.save()

    def save(self, *_args):
        if self.loading:
            return
        identity = self.monitor_select.currentData()
        if identity is None:
            return
        for slider in self.sliders.values():
            slider.setEnabled(self.enabled.isChecked())
        self.owner.monitor_profiles[identity] = {
            "enabled": self.enabled.isChecked(),
            **{key: widget.value() for key, widget in self.sliders.items()},
        }
        self.owner.store_monitor_profiles()
        self.owner.update_screen(force=True)

    def choose_tint(self):
        if self.monitor_select.currentData() is None:
            return
        current = QColor(*[round(self.sliders[channel].value() * 255 / 100)
                            for channel in ("red", "green", "blue")])
        selected = QColorDialog.getColor(current, self, self.owner.t("monitor_pick"))
        if not selected.isValid():
            return
        # Convert a chosen hue to conservative, legible hardware RGB gains.
        # A color tint is not a fullscreen solid-color overlay.
        rgb = [selected.red(), selected.green(), selected.blue()]
        peak = max(1, *rgb)
        self.loading = True
        for channel, intensity in zip(("red", "green", "blue"), rgb):
            self.sliders[channel].setValue(max(65, round(intensity / peak * 100)))
        self.loading = False
        self.save()

    def reset_selected(self):
        identity = self.monitor_select.currentData()
        if identity is None:
            return
        self.owner.monitor_profiles.pop(identity, None)
        self.owner.store_monitor_profiles()
        self.select_monitor()
        self.owner.update_screen(force=True)


class WallpaperMonitorDialog(QDialog):
    """Per-monitor enable/disable and fit mode overrides for live wallpapers."""

    FIT_CHOICES = ("default", "fill", "fit", "stretch", "tile", "center")

    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle(owner.t("wallpaper_monitor_options"))
        self.setMinimumSize(430, 290)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        body = QVBoxLayout(self)
        body.setSpacing(10)
        body.addWidget(QLabel(owner.t("monitor_choose")))
        self.monitor_select = QComboBox()
        self.monitor_select.currentIndexChanged.connect(self.select_monitor)
        body.addWidget(self.monitor_select)

        self.enabled = ToggleSwitch(owner.t("wallpaper_monitor_enabled"))
        self.enabled.toggled.connect(self.save)
        body.addWidget(self.enabled)

        fit_row = QHBoxLayout()
        fit_row.setSpacing(8)
        fit_label = QLabel(owner.t("wallpaper_monitor_fit"))
        fit_label.setMinimumWidth(145)
        fit_row.addWidget(fit_label)
        self.fit_combo = QComboBox()
        for key in self.FIT_CHOICES:
            self.fit_combo.addItem(owner.t("fit_" + key), key)
        self.fit_combo.currentIndexChanged.connect(self.save)
        fit_row.addWidget(self.fit_combo, 1)
        body.addLayout(fit_row)

        note = QLabel(owner.t("wallpaper_monitor_note"))
        note.setObjectName("hint")
        note.setWordWrap(True)
        body.addWidget(note)
        body.addStretch(1)

        buttons = QHBoxLayout()
        reset = FunButton(owner.t("wallpaper_monitor_reset"))
        reset.clicked.connect(self.reset_selected)
        buttons.addWidget(reset)
        close = FunButton(owner.t("monitor_close"))
        close.clicked.connect(self.close)
        buttons.addWidget(close)
        body.addLayout(buttons)
        self.loading = False
        self.refresh_monitors()

    def refresh_monitors(self):
        current_id = self.monitor_select.currentData()
        self.loading = True
        self.monitor_select.clear()
        for mon in enumerate_desktop_monitors():
            self.monitor_select.addItem(mon["label"], mon["id"])
        if current_id is not None:
            idx = self.monitor_select.findData(current_id)
            if idx >= 0:
                self.monitor_select.setCurrentIndex(idx)
        self.loading = False
        self.select_monitor()

    def select_monitor(self):
        if self.loading:
            return
        mon_id = self.monitor_select.currentData()
        self.loading = True
        cfg = self.owner.wallpaper_monitors.get(mon_id, {}) if mon_id else {}
        enabled = bool(cfg.get("enabled", True))
        fit = cfg.get("fit", "default")
        self.enabled.setEnabled(mon_id is not None)
        self.enabled.setChecked(enabled)
        idx = self.fit_combo.findData(fit)
        self.fit_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.fit_combo.setEnabled(mon_id is not None and enabled)
        self.loading = False

    def save(self, *_args):
        if self.loading:
            return
        mon_id = self.monitor_select.currentData()
        if not mon_id:
            return
        enabled = self.enabled.isChecked()
        fit = self.fit_combo.currentData() or "default"
        self.fit_combo.setEnabled(enabled)
        self.owner.wallpaper_monitors[mon_id] = {"enabled": enabled, "fit": fit}
        self.owner.store_wallpaper_monitors()
        self.owner.live_wallpaper.update_options(
            self.owner.data["wallpaper_fps"],
            self.owner.data["wallpaper_audio"],
            self.owner.data["wallpaper_fit"],
            self.owner.data["wallpaper_pause_fullscreen"],
            self.owner.wallpaper_monitors,
        )

    def reset_selected(self):
        mon_id = self.monitor_select.currentData()
        if not mon_id:
            return
        self.owner.wallpaper_monitors.pop(mon_id, None)
        self.owner.store_wallpaper_monitors()
        self.select_monitor()
        self.owner.live_wallpaper.update_options(
            self.owner.data["wallpaper_fps"],
            self.owner.data["wallpaper_audio"],
            self.owner.data["wallpaper_fit"],
            self.owner.data["wallpaper_pause_fullscreen"],
            self.owner.wallpaper_monitors,
        )


class TemperatureGraph(QWidget):
    """Small 24h graph in the Screen tab; no separate dialog or scroll area."""

    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setFixedHeight(106)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        dark = self.owner.ui_is_dark
        subtle = QColor("#34465a" if dark else "#d8e2ec")
        text_color = QColor("#a2b4c8" if dark else "#64788d")
        top, bottom = 9, self.height() - 25
        left, right = 10, self.width() - 10
        p.setPen(QPen(subtle, 1))
        p.drawLine(left, bottom, right, bottom)
        p.drawLine(left, top, right, top)
        p.setPen(text_color)
        for hour in (0, 6, 12, 18, 24):
            x = left + (right - left) * hour / 24
            p.drawText(int(x - 12), self.height() - 4, f"{hour:02d}")
        bounds = self.owner.screen_day_bounds()
        temps = [self.owner.screen_profile(hour / 5, bounds)[0] for hour in range(121)]
        low = min(temps) - 250
        high = max(temps) + 250
        span = max(500, high - low)
        path = QPainterPath()
        for i, kelvin in enumerate(temps):
            x = left + (right - left) * i / 120
            y = bottom - (bottom - top) * (kelvin - low) / span
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        p.setPen(QPen(QColor("#26aab3" if dark else "#138d9c"), 2.4))
        p.drawPath(path)
        now = datetime.datetime.now().hour + datetime.datetime.now().minute / 60
        temp, _ = self.owner.screen_profile(now, bounds)
        x = left + (right - left) * now / 24
        y = bottom - (bottom - top) * (temp - low) / span
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#eea14d"))
        p.drawEllipse(int(x - 4), int(y - 4), 8, 8)
        p.end()


class ByteAutoTheme(QMainWindow):
    TABS = ("quick", "automation", "conditions", "personalization", "screen", "general")

    def __init__(self):
        super().__init__()
        self.data = load_settings()
        self.language = self.system_language() if self.data["language"] == "system" else self.data["language"]
        self.localized = []
        self.controls = {}
        self.last_mode = None
        self.manual_hold = None
        self.last_block = ""
        self.is_applying = False
        self.quit_requested = False
        self.ui_is_dark = None
        self.gpu_value = None
        self.gpu_sampled = False
        self.kbd_detecting = True
        self.kbd_available = False
        self.kbd_device_name = ""
        self.kbd_last_ok = True
        self.kbd_manual_hold = None
        self.last_kbd_scheduled = None
        self.last_seen_dark = None
        self.kbd_retry_after = 0.0
        self.gamma = DisplayGamma()
        try:
            loaded_profiles = json.loads(self.data.get("monitor_profiles", "{}"))
            self.monitor_profiles = loaded_profiles if isinstance(loaded_profiles, dict) else {}
        except (TypeError, ValueError):
            self.monitor_profiles = {}
        self.monitor_dialog = None
        try:
            loaded_wp_mons = json.loads(self.data.get("wallpaper_monitors", "{}"))
            self.wallpaper_monitors = loaded_wp_mons if isinstance(loaded_wp_mons, dict) else {}
        except (TypeError, ValueError):
            self.wallpaper_monitors = {}
        self.wallpaper_monitor_dialog = None
        self.live_wallpaper = LiveWallpaperManager(self)
        self.live_wallpaper.status_changed.connect(self.on_live_wallpaper_error)
        self.wallpaper_last_state = "off"
        self.last_screen_profile = None
        self.network = QNetworkAccessManager(self)
        self.setWindowTitle(APP)
        self.setWindowIcon(app_icon())
        self.build_ui()
        # One compact, fixed window size for every tab. The user cannot resize it.
        self.setFixedSize(428, 520)
        self.set_ui_theme(force=True)
        self.build_tray()
        self.connect_controls()
        # Qt notifies us immediately when an external monitor is attached,
        # unplugged or becomes the primary display.
        app = QApplication.instance()
        app.screenAdded.connect(self.display_configuration_changed)
        app.screenRemoved.connect(self.display_configuration_changed)
        app.primaryScreenChanged.connect(self.display_configuration_changed)

        # Persist all defaults once, then only write modified preferences.
        registry_set(SETTINGS_KEY, self.data)
        self.gpu_worker = GPUWorker()
        self.gpu_worker.enabled = self.data["game_guard"]
        self.gpu_worker.interval = self.data["gpu_interval"]
        self.gpu_worker.measurement.connect(self.receive_gpu)
        self.gpu_worker.start()

        self.kbd_worker = KeyboardWorker()
        self.kbd_worker.state_ready.connect(self.receive_kbd_state)
        self.kbd_worker.start()
        self.kbd_resume_timer = QTimer(self)
        self.kbd_resume_timer.setSingleShot(True)
        self.kbd_resume_timer.timeout.connect(self.handle_kbd_device_event)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(10000)
        QTimer.singleShot(700, self.tick)
        self.update_solar_label()
        self.update_appearance_label()
        self.update_tray()
        self.update_screen()
        self.update_kbd_panels()
        self.update_kbd_status()
        self.update_wallpaper_buttons()
        self.update_wallpaper_status()
        self.update_wallpaper_status()
        if self.data["wallpaper_enabled"]:
            QTimer.singleShot(450, self.apply_current_wallpaper)
        self.kbd_worker.request_probe()
        if self.data["startup"]:
            self.update_startup()

    @staticmethod
    def system_language():
        if WINDOWS:
            try:
                return "tr" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x1F else "en"
            except (OSError, AttributeError):
                pass
        return "tr" if QLocale.system().language() == QLocale.Turkish else "en"

    def t(self, key, **values):
        original = TEXT.get(key, (key, key))
        translated = original[0 if self.language == "tr" else 1]
        return translated.format(**values) if values else translated

    def localized_control(self, widget, key, setter="setText"):
        self.localized.append((widget, setter, key))
        getattr(widget, setter)(self.t(key))
        return widget

    def label(self, key, muted=False):
        widget = self.localized_control(QLabel(), key)
        if muted:
            widget.setObjectName("hint")
            widget.setWordWrap(True)
        return widget

    def button(self, key, primary=False):
        widget = self.localized_control(FunButton(), key)
        if primary:
            widget.setObjectName("primary")
        return widget

    def checkbox(self, key, text_key=None):
        widget = self.localized_control(ToggleSwitch(), text_key or key)
        widget.setChecked(self.data[key])
        self.controls[key] = widget
        return widget

    def heading(self, key):
        widget = self.label(key)
        widget.setObjectName("heading")
        return widget

    def panel(self):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        return frame, layout

    @staticmethod
    def horizontal(*widgets):
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        both_buttons = all(isinstance(widget, QPushButton) for widget in widgets)
        for widget in widgets:
            line.addWidget(widget, 1 if both_buttons or isinstance(widget, QLineEdit) else 0)
        return line

    def path_field(self, key, caption, file_type):
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(6)
        name = self.label(caption, True)
        name.setMinimumWidth(88)
        line.addWidget(name)
        edit = QLineEdit(self.data[key])
        self.localized_control(edit, "no_file", "setPlaceholderText")
        self.controls[key] = edit
        line.addWidget(edit, 1)
        browse = FunButton("…")
        browse.setObjectName("mini")
        browse.setFixedWidth(30)
        browse.clicked.connect(lambda: self.browse_file(edit, file_type))
        line.addWidget(browse)
        return line

    def build_ui(self):
        center = QWidget()
        self.setCentralWidget(center)
        layout = QVBoxLayout(center)
        layout.setContentsMargins(12, 9, 12, 10)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)
        icon = QLabel()
        icon.setFixedSize(32, 32)
        icon.setAlignment(Qt.AlignCenter)
        icon.setPixmap(app_icon().pixmap(28, 28))
        header.addWidget(icon, 0, Qt.AlignVCenter)
        title = QLabel(APP)
        title.setObjectName("title")
        header.addWidget(title, 0, Qt.AlignVCenter)
        header.addStretch()
        self.theme_button = FunButton()
        self.theme_button.setObjectName("mini")
        self.theme_button.setFixedWidth(32)
        self.theme_button.clicked.connect(self.cycle_ui_theme)
        header.addWidget(self.theme_button)
        self.update_theme_button()
        self.language_button = FunButton(self.language.upper())
        self.language_button.setObjectName("mini")
        self.language_button.setFixedWidth(39)
        self.language_button.clicked.connect(self.toggle_language)
        header.addWidget(self.language_button)
        layout.addLayout(header)

        # Altı sekme, iki satırlı kompakt gezinme.
        self.pages = QStackedWidget()
        self.tab_buttons = {}
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        navigation = QGridLayout()
        navigation.setContentsMargins(0, 0, 0, 0)
        navigation.setSpacing(5)
        for index, name in enumerate(self.TABS):
            button = self.localized_control(FunButton(), name)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setChecked(index == 0)
            self.nav_group.addButton(button)
            self.tab_buttons[name] = button
            navigation.addWidget(button, index // 3, index % 3)
            button.clicked.connect(lambda checked=False, n=index: self.pages.setCurrentIndex(n))
        layout.addLayout(navigation)

        # Tek sekme sırası: butonlar ve içerikler aynı TABS dizisini kullanır.
        page_builders = {
            "quick": self.make_quick,
            "automation": self.make_automation,
            "conditions": self.make_conditions,
            "personalization": self.make_personalization,
            "screen": self.make_screen,
            "general": self.make_general,
        }
        for name in self.TABS:
            page = QWidget()
            contents = QVBoxLayout(page)
            contents.setContentsMargins(0, 1, 0, 0)
            contents.setSpacing(0)
            frame, body = self.panel()
            page_builders[name](body)
            if name in ("screen", "personalization"):
                # Extra monitor and personalization controls remain accessible within the fixed window.
                scroll = QScrollArea(page)
                setattr(self, name + "_scroll", scroll)
                scroll.setWidgetResizable(True)
                scroll.setFrameShape(QFrame.NoFrame)
                scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                wrapper = QWidget()
                inner = QVBoxLayout(wrapper)
                inner.setContentsMargins(0, 0, 3, 0)
                inner.addWidget(frame)
                inner.addStretch(1)
                scroll.setWidget(wrapper)
                contents.addWidget(scroll, 1)
            else:
                contents.addWidget(frame, 0)
                contents.addStretch(1)
            self.pages.addWidget(page)
        # İlk açılışta Hızlı Ayarlar gösterilir; görünür sekme ile düğme eşleşir.
        self.pages.currentChanged.connect(self.tab_changed)
        self.pages.setCurrentIndex(0)
        self.tab_buttons["quick"].setChecked(True)
        layout.addWidget(self.pages, 1)

        self.status = QLabel(self.t("ready"))
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(25)
        layout.addWidget(self.status)

    def tab_changed(self, index):
        if 0 <= index < len(self.TABS):
            self.tab_buttons[self.TABS[index]].setChecked(True)
            if self.TABS[index] == "personalization":
                self.update_kbd_panels()
        page = self.pages.widget(index)
        if page is None or not self.isVisible():
            return
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        fade = QVariantAnimation(page)
        fade.setDuration(170)
        fade.setStartValue(0.25)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.OutCubic)
        fade.valueChanged.connect(lambda value, e=effect: e.setOpacity(float(value)))
        fade.finished.connect(lambda p=page: p.setGraphicsEffect(None))
        fade.start(QVariantAnimation.DeleteWhenStopped)

    def make_quick(self, body):
        self.current_label = QLabel()
        self.current_label.setObjectName("hint")
        body.addWidget(self.current_label)
        dark = self.button("dark", True)
        light = self.button("light", True)
        dark.clicked.connect(lambda: self.apply_theme("dark", manual=True))
        light.clicked.connect(lambda: self.apply_theme("light", manual=True))
        body.addLayout(self.horizontal(dark, light))
        open_settings = self.button("open_windows")
        open_settings.clicked.connect(self.open_personalization)
        body.addWidget(open_settings)

    def make_automation(self, body):
        body.addWidget(self.label("schedule", True))
        self.schedule = QComboBox()
        for kind in ("manual", "time", "sun"):
            self.schedule.addItem(self.t(kind), kind)
        self.schedule.setCurrentIndex(max(0, self.schedule.findData(self.data["schedule_kind"])))
        self.controls["schedule_kind"] = self.schedule
        body.addWidget(self.schedule)

        self.time_panel = QWidget()
        self.time_panel.setObjectName("plain")
        times = QGridLayout(self.time_panel)
        times.setContentsMargins(0, 0, 0, 0)
        times.setSpacing(8)
        times.addWidget(self.label("light_start", True), 0, 0)
        times.addWidget(self.label("dark_start", True), 0, 1)
        for column, key in enumerate(("light_time", "dark_time")):
            control = QTimeEdit(QTime.fromString(self.data[key], "HH:mm"))
            control.setDisplayFormat("HH:mm")
            times.addWidget(control, 1, column)
            self.controls[key] = control
        body.addWidget(self.time_panel)

        self.sun_panel = QWidget()
        self.sun_panel.setObjectName("plain")
        sun_layout = QVBoxLayout(self.sun_panel)
        sun_layout.setContentsMargins(0, 0, 0, 0)
        sun_layout.setSpacing(8)
        self.city_edit = QLineEdit(self.data["city"])
        self.city_edit.setClearButtonEnabled(True)
        self.localized_control(self.city_edit, "city_search", "setPlaceholderText")
        self.controls["city"] = self.city_edit
        search = self.button("search")
        search.clicked.connect(self.search_city)
        self.city_edit.returnPressed.connect(self.search_city)
        sun_layout.addLayout(self.horizontal(self.city_edit, search))
        self.solar_label = QLabel()
        self.solar_label.setObjectName("hint")
        sun_layout.addWidget(self.solar_label)
        body.addWidget(self.sun_panel)

        body.addSpacing(2)
        self.auto_kbd_link = FunButton()
        self.auto_kbd_link.setObjectName("link")
        self.auto_kbd_link.clicked.connect(self.reveal_kbd_schedule)
        body.addWidget(self.auto_kbd_link, 0, Qt.AlignLeft)
        self.update_schedule_panel()

    def make_personalization(self, body):
        body.setSpacing(7)
        body.addWidget(self.heading("wallpaper_heading"))
        body.addWidget(self.checkbox("wallpaper_enabled"))
        body.addWidget(self.checkbox("wallpaper_same"))

        self.wall_split_row = QWidget()
        self.wall_split_row.setObjectName("plain")
        self.wall_light_btn = FunButton()
        self.wall_dark_btn = FunButton()
        self.wall_light_btn.clicked.connect(lambda: self.pick_wallpaper("light"))
        self.wall_dark_btn.clicked.connect(lambda: self.pick_wallpaper("dark"))
        split_layout = self.horizontal(self.wall_light_btn, self.wall_dark_btn)
        self.wall_split_row.setLayout(split_layout)
        body.addWidget(self.wall_split_row)

        self.wall_both_btn = FunButton()
        self.wall_both_btn.clicked.connect(lambda: self.pick_wallpaper("both"))
        body.addWidget(self.wall_both_btn)
        self.update_wallpaper_buttons()

        fps_audio_row = QHBoxLayout()
        fps_audio_row.setContentsMargins(0, 0, 0, 0)
        fps_audio_row.setSpacing(8)
        fps_caption = self.label("wallpaper_fps", True)
        fps_caption.setMinimumWidth(88)
        fps_audio_row.addWidget(fps_caption)
        self.wallpaper_fps = QComboBox()
        for fps_val in (0, 15, 24, 30, 45, 60):
            label = self.t("wallpaper_fps_orig") if fps_val == 0 else f"{fps_val} FPS"
            self.wallpaper_fps.addItem(label, fps_val)
        fps_idx = self.wallpaper_fps.findData(self.data["wallpaper_fps"])
        self.wallpaper_fps.setCurrentIndex(fps_idx if fps_idx >= 0 else 3)
        self.controls["wallpaper_fps"] = self.wallpaper_fps
        fps_audio_row.addWidget(self.wallpaper_fps, 1)
        fps_audio_row.addWidget(self.checkbox("wallpaper_audio"))
        body.addLayout(fps_audio_row)

        fit_row = QHBoxLayout()
        fit_row.setContentsMargins(0, 0, 0, 0)
        fit_row.setSpacing(8)
        fit_caption = self.label("wallpaper_fit", True)
        fit_caption.setMinimumWidth(88)
        fit_row.addWidget(fit_caption)
        self.wallpaper_fit = QComboBox()
        for fit_key in ("fill", "fit", "stretch", "tile", "span", "center"):
            self.wallpaper_fit.addItem(self.t("fit_" + fit_key), fit_key)
        fit_idx = self.wallpaper_fit.findData(self.data["wallpaper_fit"])
        self.wallpaper_fit.setCurrentIndex(fit_idx if fit_idx >= 0 else 0)
        self.controls["wallpaper_fit"] = self.wallpaper_fit
        fit_row.addWidget(self.wallpaper_fit, 1)
        body.addLayout(fit_row)

        body.addWidget(self.checkbox("wallpaper_pause_fullscreen"))
        wp_mon_btn = self.button("wallpaper_monitor_options")
        wp_mon_btn.clicked.connect(self.open_wallpaper_monitor_settings)
        body.addWidget(wp_mon_btn)
        self.wallpaper_status = QLabel()
        self.wallpaper_status.setObjectName("hint")
        self.wallpaper_status.setWordWrap(True)
        body.addWidget(self.wallpaper_status)

        body.addSpacing(6)
        body.addWidget(self.heading("theme_heading"))
        body.addWidget(self.checkbox("theme_enabled"))
        body.addLayout(self.path_field("theme_light", "theme_light", "theme"))
        body.addLayout(self.path_field("theme_dark", "theme_dark", "theme"))
        body.addSpacing(5)
        body.addWidget(self.heading("system_heading"))
        systems = QGridLayout()
        systems.setContentsMargins(0, 0, 0, 0)
        systems.setHorizontalSpacing(8)
        systems.setVerticalSpacing(2)
        for index, key in enumerate(("windows_mode", "app_mode", "title_accent",
                                     "taskbar_accent", "touch_theme", "color_filter")):
            control = self.checkbox(key, "short_" + key)
            self.localized_control(control, key, "setToolTip")
            systems.addWidget(control, index // 2, index % 2)
        body.addLayout(systems)
        body.addWidget(self.label("system_tip", True))

        body.addSpacing(6)
        body.addWidget(self.heading("kbd_heading"))
        self.kbd_status = QLabel()
        self.kbd_status.setObjectName("hint")
        self.kbd_status.setWordWrap(True)
        body.addWidget(self.kbd_status)

        self.kbd_on_btn = self.button("kbd_on_btn")
        self.kbd_off_btn = self.button("kbd_off_btn")
        self.kbd_on_btn.setCheckable(True)
        self.kbd_off_btn.setCheckable(True)
        self.kbd_btn_group = QButtonGroup(self)
        self.kbd_btn_group.setExclusive(True)
        self.kbd_btn_group.addButton(self.kbd_on_btn)
        self.kbd_btn_group.addButton(self.kbd_off_btn)
        self.kbd_on_btn.clicked.connect(lambda: self.apply_keyboard(True, manual=True))
        self.kbd_off_btn.clicked.connect(lambda: self.apply_keyboard(False, manual=True))
        body.addLayout(self.horizontal(self.kbd_on_btn, self.kbd_off_btn))

        power_row = QHBoxLayout()
        power_row.setSpacing(9)
        power_caption = self.label("kbd_power", True)
        power_caption.setMinimumWidth(104)
        power_row.addWidget(power_caption)
        self.kbd_power_slider = QSlider(Qt.Horizontal)
        self.kbd_power_slider.setRange(1, 100)
        self.kbd_power_slider.setSingleStep(5)
        self.kbd_power_slider.setPageStep(10)
        self.kbd_power_slider.setTracking(False)
        self.kbd_power_slider.setValue(self.data["kbd_power"])
        self.controls["kbd_power"] = self.kbd_power_slider
        power_row.addWidget(self.kbd_power_slider, 1)
        self.kbd_power_value = QLabel(f"{self.data['kbd_power']} %")
        self.kbd_power_value.setMinimumWidth(52)
        self.kbd_power_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        power_row.addWidget(self.kbd_power_value)
        self.kbd_power_slider.sliderMoved.connect(
            lambda val: self.kbd_power_value.setText(f"{val} %"))
        self.kbd_power_slider.valueChanged.connect(
            lambda val: self.kbd_power_value.setText(f"{val} %"))
        body.addLayout(power_row)

        self.kbd_schedule_caption = self.label("kbd_schedule_label", True)
        body.addWidget(self.kbd_schedule_caption)
        self.kbd_schedule = QComboBox()
        for kind in ("manual", "automation", "theme", "time"):
            self.kbd_schedule.addItem(self.t("kbd_sched_" + kind), kind)
        self.kbd_schedule.setCurrentIndex(
            max(0, self.kbd_schedule.findData(self.data["kbd_schedule"])))
        self.controls["kbd_schedule"] = self.kbd_schedule
        body.addWidget(self.kbd_schedule)

        self.kbd_note = QLabel()
        self.kbd_note.setObjectName("hint")
        self.kbd_note.setWordWrap(True)
        body.addWidget(self.kbd_note)
        self.kbd_go_automation = self.button("kbd_go_automation")
        self.kbd_go_automation.setObjectName("link")
        self.kbd_go_automation.clicked.connect(lambda: self.go_to_tab("automation"))
        body.addWidget(self.kbd_go_automation, 0, Qt.AlignLeft)

        self.kbd_time_panel = QWidget()
        self.kbd_time_panel.setObjectName("plain")
        kbd_times = QGridLayout(self.kbd_time_panel)
        kbd_times.setContentsMargins(0, 0, 0, 0)
        kbd_times.setSpacing(8)
        kbd_times.addWidget(self.label("kbd_on_time", True), 0, 0)
        kbd_times.addWidget(self.label("kbd_off_time", True), 0, 1)
        for column, key in enumerate(("kbd_on_time", "kbd_off_time")):
            control = QTimeEdit(QTime.fromString(self.data[key], "HH:mm"))
            control.setDisplayFormat("HH:mm")
            kbd_times.addWidget(control, 1, column)
            self.controls[key] = control
        body.addWidget(self.kbd_time_panel)
        body.addWidget(self.label("kbd_tip", True))

    def screen_slider(self, body, key, low, high, step, suffix):
        row = QHBoxLayout()
        row.setSpacing(6)
        caption = self.label(key, True)
        caption.setMinimumWidth(116)
        row.addWidget(caption)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low, high)
        slider.setSingleStep(step)
        slider.setPageStep(step)
        slider.setTracking(False)
        slider.setValue(self.data[key])
        self.controls[key] = slider
        row.addWidget(slider, 1)
        value = QLabel()
        value.setMinimumWidth(52)
        value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(value)
        def update_value():
            unit = (" dk" if self.language == "tr" else " min") if key == "screen_transition" else suffix
            value.setText(f"{slider.value()}{unit}")
        slider.valueChanged.connect(update_value)
        update_value()
        body.addLayout(row)
        return caption, slider, value

    def make_screen(self, body):
        body.addWidget(self.checkbox("screen_enabled"))
        body.addWidget(self.checkbox("screen_auto"))
        body.addWidget(self.checkbox("screen_follow_theme"))
        options = self.button("monitor_options")
        options.clicked.connect(self.open_monitor_settings)
        body.addWidget(options)
        self.screen_graph = TemperatureGraph(self)
        body.addWidget(self.screen_graph)
        self.screen_day_row = self.screen_slider(body, "screen_day_kelvin", 4500, 7500, 100, " K")
        self.screen_night_row = self.screen_slider(body, "screen_night_kelvin", 2700, 5500, 100, " K")
        self.screen_manual_row = self.screen_slider(body, "screen_manual_kelvin", 2700, 7500, 100, " K")
        self.screen_dim_row = self.screen_slider(body, "screen_night_dim", 0, 30, 1, " %")
        self.screen_transition_row = self.screen_slider(body, "screen_transition", 15, 180, 15, " dk")
        self.screen_status = QLabel()
        self.screen_status.setObjectName("hint")
        self.screen_status.setWordWrap(True)
        body.addWidget(self.screen_status)
        body.addWidget(self.label("screen_note", True))
        self.update_screen_panels()

    def update_screen_panels(self):
        automatic = self.controls["screen_auto"].isChecked()
        for group in (self.screen_day_row, self.screen_night_row, self.screen_transition_row):
            for widget in group:
                widget.setVisible(automatic)
        for widget in self.screen_manual_row:
            widget.setVisible(not automatic)
        for key in ("screen_day_kelvin", "screen_night_kelvin", "screen_manual_kelvin",
                    "screen_night_dim", "screen_transition", "screen_auto"):
            self.controls[key].setEnabled(self.controls["screen_enabled"].isChecked())
        self.controls["screen_follow_theme"].setEnabled(
            self.controls["screen_enabled"].isChecked() and automatic)
        self.screen_transition_row[2].setText(
            f"{self.controls['screen_transition'].value()} {'dk' if self.language == 'tr' else 'min'}")
        self.screen_graph.update()

    def make_conditions(self, body):
        body.addWidget(self.checkbox("game_guard"))
        gpu_row = QHBoxLayout()
        gpu_row.addWidget(self.label("gpu_threshold", True), 1)
        self.gpu_threshold = QSpinBox()
        self.gpu_threshold.setRange(1, 100)
        self.gpu_threshold.setSuffix(" %")
        self.gpu_threshold.setValue(self.data["gpu_threshold"])
        self.controls["gpu_threshold"] = self.gpu_threshold
        gpu_row.addWidget(self.gpu_threshold)
        gpu_row.addWidget(self.label("gpu_interval", True))
        self.gpu_interval = QComboBox()
        for seconds in (6, 12, 24):
            self.gpu_interval.addItem(f"{seconds} {'sn' if self.language == 'tr' else 's'}", seconds)
        self.gpu_interval.setCurrentIndex(max(0, self.gpu_interval.findData(self.data["gpu_interval"])))
        self.controls["gpu_interval"] = self.gpu_interval
        gpu_row.addWidget(self.gpu_interval)
        body.addLayout(gpu_row)
        self.gpu_bar = QProgressBar()
        self.gpu_bar.setRange(0, 100)
        self.gpu_bar.setTextVisible(False)
        body.addWidget(self.gpu_bar)
        self.gpu_label = self.label("gpu_wait", True)
        body.addWidget(self.gpu_label)
        body.addSpacing(9)

        body.addWidget(self.checkbox("apps_guard"))
        self.apps_edit = QLineEdit(self.data["blocked_apps"])
        self.localized_control(self.apps_edit, "apps_hint", "setPlaceholderText")
        self.controls["blocked_apps"] = self.apps_edit
        add = self.button("add_app")
        add.clicked.connect(self.add_process)
        body.addLayout(self.horizontal(self.apps_edit, add))
        body.addSpacing(9)

        body.addWidget(self.checkbox("idle_guard"))
        idle_row = QHBoxLayout()
        idle_row.addWidget(self.label("idle_minutes", True), 1)
        self.idle_minutes = QSpinBox()
        self.idle_minutes.setRange(1, 120)
        self.idle_minutes.setValue(self.data["idle_minutes"])
        self.controls["idle_minutes"] = self.idle_minutes
        idle_row.addWidget(self.idle_minutes)
        body.addLayout(idle_row)
        self.update_gpu_label()

    def make_general(self, body):
        body.addWidget(self.checkbox("startup"))
        body.addWidget(self.checkbox("notify"))
        body.addWidget(self.checkbox("hide_tray"))
        body.addWidget(self.label("tray_tip", True))
        body.addSpacing(10)
        exit_button = self.button("quit")
        exit_button.setObjectName("danger")
        exit_button.clicked.connect(self.quit_app)
        body.addWidget(exit_button)

    def connect_controls(self):
        for key, widget in self.controls.items():
            if isinstance(widget, QCheckBox):
                widget.toggled.connect(self.changed)
            elif isinstance(widget, QComboBox):
                widget.currentIndexChanged.connect(self.changed)
            elif isinstance(widget, (QSpinBox, QSlider)):
                widget.valueChanged.connect(self.changed)
            elif isinstance(widget, QTimeEdit):
                widget.timeChanged.connect(self.changed)
            else:
                widget.editingFinished.connect(self.changed)
        self.city_edit.textEdited.connect(self.city_edited)

    def control_value(self, widget):
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        if isinstance(widget, QComboBox):
            return widget.currentData()
        if isinstance(widget, (QSpinBox, QSlider)):
            return widget.value()
        if isinstance(widget, QTimeEdit):
            return widget.time().toString("HH:mm")
        return widget.text().strip()

    def changed(self):
        updates = {key: value for key, widget in self.controls.items()
                   if (value := self.control_value(widget)) != self.data[key]}
        if not updates:
            return
        self.data.update(updates)
        registry_set(SETTINGS_KEY, updates)
        if "schedule_kind" in updates:
            self.last_mode = None
            self.manual_hold = None
            self.update_schedule_panel()
        if "startup" in updates:
            self.update_startup()
        if "hide_tray" in updates:
            self.update_tray()
        if "game_guard" in updates:
            self.gpu_worker.enabled = updates["game_guard"]
            self.gpu_value = None
            self.gpu_sampled = False
            self.update_gpu_label()
        if "gpu_interval" in updates:
            self.gpu_worker.interval = updates["gpu_interval"]
        if "city" in updates and self.data["city_confirmed"]:
            self.data["city_confirmed"] = False
            registry_set(SETTINGS_KEY, {"city_confirmed": False})
            self.update_solar_label()
        if any(key.startswith("screen_") for key in updates):
            self.update_screen_panels()
            self.update_screen(force=True)
        elif any(key in updates for key in ("latitude", "longitude", "light_time", "dark_time", "city")):
            self.update_screen(force=True)
        if "kbd_power" in updates:
            self.update_kbd_panels()
            self.update_kbd_status()
            if self.data["kbd_on"]:
                self.apply_keyboard(True, manual=False)
        if any(key in updates for key in ("kbd_schedule", "kbd_on_time", "kbd_off_time")):
            self.kbd_manual_hold = None
            self.last_kbd_scheduled = None
            self.kbd_retry_after = 0.0
            self.update_kbd_panels()
            self.sync_keyboard_schedule(force=True)
        if any(key in updates for key in ("schedule_kind", "light_time", "dark_time", "city")):
            self.update_kbd_panels()
            if self.data["kbd_schedule"] == "automation":
                self.kbd_manual_hold = None
                self.sync_keyboard_schedule(force=True)
        if any(key in updates for key in ("schedule_kind", "light_time", "dark_time")):
            self.tick()
        if "wallpaper_same" in updates:
            if self.data["wallpaper_same"]:
                mode = self.last_mode or ("dark" if windows_dark() else "light")
                chosen = (self.data["wallpaper_" + mode]
                          or self.data["wallpaper_light"]
                          or self.data["wallpaper_dark"])
                if chosen:
                    self.data["wallpaper_light"] = chosen
                    self.data["wallpaper_dark"] = chosen
                    registry_set(SETTINGS_KEY, {"wallpaper_light": chosen, "wallpaper_dark": chosen})
            self.update_wallpaper_buttons()
            self.apply_current_wallpaper()
        elif any(key in updates for key in ("wallpaper_enabled", "wallpaper_light", "wallpaper_dark")):
            self.update_wallpaper_buttons()
            self.apply_current_wallpaper()
        elif any(key in updates for key in ("wallpaper_fps", "wallpaper_audio", "wallpaper_fit", "wallpaper_pause_fullscreen")):
            self.live_wallpaper.update_options(
                self.data["wallpaper_fps"],
                self.data["wallpaper_audio"],
                self.data["wallpaper_fit"],
                self.data["wallpaper_pause_fullscreen"],
                self.wallpaper_monitors,
            )
            self.update_wallpaper_status()

    def city_edited(self):
        if self.data["city_confirmed"]:
            self.data["city_confirmed"] = False
            registry_set(SETTINGS_KEY, {"city_confirmed": False})
            self.update_solar_label()

    UI_THEMES = (("auto", "◐", "system_ui"), ("light", "☀", "light_ui"), ("dark", "☾", "dark_ui"))

    def select_ui_theme(self, mode):
        self.data["ui_theme"] = mode
        registry_set(SETTINGS_KEY, {"ui_theme": mode})
        self.set_ui_theme(force=True)
        self.update_theme_button()

    def cycle_ui_theme(self):
        modes = [mode for mode, _symbol, _key in self.UI_THEMES]
        current = self.data["ui_theme"] if self.data["ui_theme"] in modes else "auto"
        self.select_ui_theme(modes[(modes.index(current) + 1) % len(modes)])

    def update_theme_button(self):
        modes = [mode for mode, _symbol, _key in self.UI_THEMES]
        index = modes.index(self.data["ui_theme"]) if self.data["ui_theme"] in modes else 0
        _mode, symbol, key = self.UI_THEMES[index]
        next_key = self.UI_THEMES[(index + 1) % len(self.UI_THEMES)][2]
        self.theme_button.setText(symbol)
        self.theme_button.setToolTip(self.t("ui_theme_tip", now=self.t(key), next=self.t(next_key)))

    def set_ui_theme(self, force=False):
        dark = windows_dark() if self.data["ui_theme"] == "auto" else self.data["ui_theme"] == "dark"
        if not force and dark == self.ui_is_dark:
            return
        self.ui_is_dark = dark
        self.setStyleSheet(stylesheet(dark))
        if WINDOWS:
            try:
                dark_value = ctypes.c_int(int(dark))
                dwm = ctypes.WinDLL("dwmapi")
                for attribute in (20, 19):
                    if dwm.DwmSetWindowAttribute(
                        ctypes.c_void_p(int(self.winId())), attribute,
                        ctypes.byref(dark_value), ctypes.sizeof(dark_value)) == 0:
                        break
            except (OSError, AttributeError):
                pass

    def toggle_language(self):
        self.language = "en" if self.language == "tr" else "tr"
        self.data["language"] = self.language
        registry_set(SETTINGS_KEY, {"language": self.language})
        for widget, setter, key in self.localized:
            getattr(widget, setter)(self.t(key))
        if self.monitor_dialog is not None:
            self.monitor_dialog.close()
            self.monitor_dialog = None  # rebuild localized monitor labels on next opening
        if self.wallpaper_monitor_dialog is not None:
            self.wallpaper_monitor_dialog.close()
            self.wallpaper_monitor_dialog = None
        for index in range(self.wallpaper_fps.count()):
            fps_val = self.wallpaper_fps.itemData(index)
            self.wallpaper_fps.setItemText(
                index, self.t("wallpaper_fps_orig") if fps_val == 0 else f"{fps_val} FPS")
        for index in range(self.wallpaper_fit.count()):
            fit_key = self.wallpaper_fit.itemData(index)
            self.wallpaper_fit.setItemText(index, self.t("fit_" + fit_key))
        for index in range(self.schedule.count()):
            self.schedule.setItemText(index, self.t(self.schedule.itemData(index)))
        for index in range(self.kbd_schedule.count()):
            kind = self.kbd_schedule.itemData(index)
            self.kbd_schedule.setItemText(index, self.t("kbd_sched_" + kind))
        for index in range(self.gpu_interval.count()):
            seconds = self.gpu_interval.itemData(index)
            self.gpu_interval.setItemText(index, f"{seconds} {'sn' if self.language == 'tr' else 's'}")
        self.language_button.setText(self.language.upper())
        self.update_theme_button()
        self.update_solar_label()
        self.update_gpu_label()
        self.update_appearance_label()
        self.update_screen_panels()
        self.update_screen(force=True)
        self.update_kbd_panels()
        self.update_kbd_status()
        self.update_wallpaper_buttons()
        self.update_wallpaper_status()
        self.tray_dark.setText(self.t("tray_dark"))
        self.tray_light.setText(self.t("tray_light"))
        self.tray_kbd.setText(self.t("tray_kbd_toggle"))
        self.tray_exit.setText(self.t("quit"))
        self.set_status("ready")

    def set_status(self, key, **values):
        self.status.setText(self.t(key, **values))

    def update_appearance_label(self):
        mode = self.t("dark_word" if windows_dark() else "light_word")
        self.current_label.setText(self.t("current", mode=mode))

    def update_schedule_panel(self):
        schedule = self.schedule.currentData()
        self.time_panel.setVisible(schedule == "time")
        self.sun_panel.setVisible(schedule == "sun")

    def sun_times(self):
        if not self.data["city_confirmed"] or not self.data["city"]:
            return None
        try:
            tz = ZoneInfo(self.data["timezone"])
            now = datetime.datetime.now(tz)
            location = LocationInfo(self.data["city"], "", self.data["timezone"],
                                    float(self.data["latitude"]), float(self.data["longitude"]))
            values = sun(location.observer, date=now.date(), tzinfo=tz)
            return now, values["sunrise"], values["sunset"]
        except (ValueError, KeyError, OSError, OverflowError):
            return None

    def update_solar_label(self):
        if not self.data["city_confirmed"]:
            self.solar_label.setText(self.t("solar_empty"))
            return
        values = self.sun_times()
        if not values:
            self.solar_label.setText(self.t("solar_failed"))
            return
        _, sunrise, sunset = values
        self.solar_label.setText(self.t("solar_result", rise=sunrise.strftime("%H:%M"),
                                        set=sunset.strftime("%H:%M")))

    def search_city(self):
        name = self.city_edit.text().strip()
        if not name:
            return
        local = TR_CITIES.get(norm_city(name))
        if local:
            self.accept_city(local[0], local[1], local[2], "Europe/Istanbul")
            return
        # Uses the existing app network manager; no second geocoding path.
        url = QUrl("https://geocoding-api.open-meteo.com/v1/search?name="
                   + quote(name) + "&count=5&language=en&format=json")
        reply = self.network.get(QNetworkRequest(url))
        reply.setProperty("city_request", name)
        reply.finished.connect(lambda: self.city_reply(reply))

    def city_reply(self, reply):
        try:
            request = str(reply.property("city_request"))
            if norm_city(request) != norm_city(self.city_edit.text()):
                return
            if reply.error():
                self.set_status("city_failed")
                return
            results = json.loads(bytes(reply.readAll()).decode("utf-8")).get("results", [])
            if not results:
                self.set_status("city_not_found")
                return
            same = [item for item in results if norm_city(item.get("name", "")) == norm_city(request)]
            chosen = (same or results)[0]
            self.accept_city(chosen["name"], float(chosen["latitude"]),
                             float(chosen["longitude"]), chosen.get("timezone", ""))
        except (KeyError, ValueError, TypeError):
            self.set_status("city_failed")
        finally:
            reply.deleteLater()

    def accept_city(self, city, latitude, longitude, timezone):
        try:
            ZoneInfo(timezone)
        except (ValueError, KeyError, OSError):
            self.set_status("city_failed")
            return
        self.city_edit.setText(city)
        changes = {"city": city, "city_confirmed": True, "latitude": latitude,
                   "longitude": longitude, "timezone": timezone}
        self.data.update(changes)
        registry_set(SETTINGS_KEY, changes)
        self.update_solar_label()
        self.last_mode = None
        self.update_screen(force=True)
        self.set_status("city_found", city=city)
        self.update_kbd_panels()
        if self.data["kbd_schedule"] == "automation":
            self.sync_keyboard_schedule(force=True)
        if self.data["schedule_kind"] == "sun":
            self.tick()

    def expected_mode(self):
        kind = self.data["schedule_kind"]
        if kind == "manual":
            return None
        if kind == "sun":
            values = self.sun_times()
            if not values:
                return None
            now, sunrise, sunset = values
            return "light" if sunrise <= now < sunset else "dark"
        try:
            now = datetime.datetime.now().time()
            start = datetime.time.fromisoformat(self.data["light_time"])
            end = datetime.time.fromisoformat(self.data["dark_time"])
        except ValueError:
            return None
        if start == end:
            return "dark"
        if start < end:
            return "light" if start <= now < end else "dark"
        return "light" if now >= start or now < end else "dark"

    def guard_reason(self):
        if self.data["game_guard"]:
            if self.gpu_value is None:
                return self.t("gpu_unavailable")
            if self.gpu_value >= self.data["gpu_threshold"]:
                return self.t("blocked_gpu", value=self.gpu_value,
                              threshold=self.data["gpu_threshold"])
        if self.data["apps_guard"]:
            matches = running_blocked_apps(self.data["blocked_apps"])
            if matches:
                return self.t("blocked_app", apps=", ".join(matches))
        if self.data["idle_guard"] and idle_seconds() < self.data["idle_minutes"] * 60:
            return self.t("blocked_idle")
        return ""

    def open_monitor_settings(self):
        if self.monitor_dialog is None:
            self.monitor_dialog = MonitorSettingsDialog(self)
        else:
            self.monitor_dialog.refresh_monitors()
        self.monitor_dialog.show()
        self.monitor_dialog.raise_()
        self.monitor_dialog.activateWindow()

    def store_monitor_profiles(self):
        value = json.dumps(self.monitor_profiles, ensure_ascii=False,
                           separators=(",", ":"))
        self.data["monitor_profiles"] = value
        registry_set(SETTINGS_KEY, {"monitor_profiles": value})

    def open_wallpaper_monitor_settings(self):
        if self.wallpaper_monitor_dialog is None:
            self.wallpaper_monitor_dialog = WallpaperMonitorDialog(self)
        else:
            self.wallpaper_monitor_dialog.refresh_monitors()
        self.wallpaper_monitor_dialog.show()
        self.wallpaper_monitor_dialog.raise_()
        self.wallpaper_monitor_dialog.activateWindow()

    def store_wallpaper_monitors(self):
        value = json.dumps(self.wallpaper_monitors, ensure_ascii=False,
                           separators=(",", ":"))
        self.data["wallpaper_monitors"] = value
        registry_set(SETTINGS_KEY, {"wallpaper_monitors": value})

    def on_live_wallpaper_error(self, state):
        self.wallpaper_last_state = state
        self.update_wallpaper_status()

    def update_wallpaper_status(self):
        if not hasattr(self, "wallpaper_status"):
            return
        state = self.wallpaper_last_state
        if not self.data["wallpaper_enabled"] or state in ("off", "static"):
            self.wallpaper_status.setText("")
            self.wallpaper_status.setVisible(False)
            return
        if state == "live":
            fps = self.data["wallpaper_fps"]
            fps_txt = self.t("wallpaper_fps_orig") if fps == 0 else f"{fps} FPS"
            audio_txt = self.t("wallpaper_audio_on" if self.data["wallpaper_audio"] else "wallpaper_audio_off")
            self.wallpaper_status.setText(self.t("wallpaper_status_live", fps=fps_txt, audio=audio_txt))
        elif state == "we":
            self.wallpaper_status.setText(self.t("wallpaper_status_we"))
        elif state == "we_missing":
            self.wallpaper_status.setText(self.t("wallpaper_status_we_missing"))
        elif state == "converting":
            self.wallpaper_status.setText(self.t("wallpaper_status_converting"))
        elif state == "error":
            self.wallpaper_status.setText(self.t("wallpaper_status_error"))
        else:
            self.wallpaper_status.setText("")
            self.wallpaper_status.setVisible(False)
            return
        self.wallpaper_status.setVisible(True)

    def apply_wallpaper_for_mode(self, mode):
        """Apply static, animated GIF/video, or hybrid Wallpaper Engine wallpaper for mode."""
        if not self.data["wallpaper_enabled"]:
            self.live_wallpaper.stop()
            self.wallpaper_last_state = "off"
            self.update_wallpaper_status()
            return False
        wallpaper = self.data["wallpaper_dark" if mode == "dark" else "wallpaper_light"]
        if not wallpaper:
            self.live_wallpaper.stop()
            self.wallpaper_last_state = "off"
            self.update_wallpaper_status()
            return False
        state = self.live_wallpaper.apply(
            wallpaper,
            fps=self.data["wallpaper_fps"],
            audio=self.data["wallpaper_audio"],
            fit_mode=self.data["wallpaper_fit"],
            pause_fullscreen=self.data["wallpaper_pause_fullscreen"],
            monitor_overrides=self.wallpaper_monitors,
        )
        self.wallpaper_last_state = state
        self.update_wallpaper_status()
        return state in ("invalid", "error", "we_missing")

    def update_wallpaper_buttons(self):
        if not hasattr(self, "wall_split_row"):
            return
        same = bool(self.data.get("wallpaper_same", False))
        self.wall_split_row.setVisible(not same)
        self.wall_both_btn.setVisible(same)
        has_light = bool(self.data.get("wallpaper_light"))
        has_dark = bool(self.data.get("wallpaper_dark"))
        has_both = has_light or has_dark
        self.wall_light_btn.setText(self.t("wall_pick_light") + (" ✓" if has_light else ""))
        self.wall_dark_btn.setText(self.t("wall_pick_dark") + (" ✓" if has_dark else ""))
        self.wall_both_btn.setText(self.t("wall_pick_both") + (" ✓" if has_both else ""))

    def pick_wallpaper(self, target):
        filter_text = (
            "Wallpapers (*.png *.jpg *.jpeg *.bmp *.webp *.gif *.mp4 *.mkv *.avi *.webm project.json *.pkg);;"
            "Animated / Video (*.gif *.mp4 *.mkv *.avi *.webm);;"
            "Wallpaper Engine (project.json *.pkg);;"
            "Images (*.png *.jpg *.jpeg *.bmp *.webp);;"
            "All files (*)"
        )
        path, _ = QFileDialog.getOpenFileName(self, self.t("choose_wallpaper"), "", filter_text)
        if not path:
            return
        if target == "both" or self.data.get("wallpaper_same"):
            updates = {"wallpaper_light": path, "wallpaper_dark": path}
        elif target == "light":
            updates = {"wallpaper_light": path}
        else:
            updates = {"wallpaper_dark": path}
        self.data.update(updates)
        registry_set(SETTINGS_KEY, updates)
        self.update_wallpaper_buttons()
        self.apply_current_wallpaper()

    def apply_current_wallpaper(self):
        mode = self.last_mode or ("dark" if windows_dark() else "light")
        problem = self.apply_wallpaper_for_mode(mode)
        if problem and self.wallpaper_last_state == "we_missing":
            self.set_status("wallpaper_status_we_missing")
        elif problem:
            self.set_status("invalid_file")

    def screen_day_bounds(self):
        solar = self.sun_times()
        if solar:
            _, sunrise, sunset = solar
            local_rise = sunrise.astimezone()
            local_set = sunset.astimezone()
            return (local_rise.hour + local_rise.minute / 60,
                    local_set.hour + local_set.minute / 60)
        try:
            start = datetime.time.fromisoformat(self.data["light_time"])
            end = datetime.time.fromisoformat(self.data["dark_time"])
            rise = start.hour + start.minute / 60
            set_ = end.hour + end.minute / 60
            return (rise, set_) if rise < set_ else (7.0, 19.0)
        except ValueError:
            return (7.0, 19.0)

    def screen_profile(self, hour, bounds=None):
        if not self.data["screen_auto"]:
            return (self.data["screen_manual_kelvin"], self.data["screen_night_dim"])
        if self.data.get("screen_follow_theme", True):
            mode = self.last_mode or ("dark" if windows_dark() else "light")
            level = 0.0 if mode == "dark" else 1.0
        else:
            rise, set_ = bounds or self.screen_day_bounds()
            level = daylight_weight(hour, rise, set_, self.data["screen_transition"])
        temp = round((self.data["screen_night_kelvin"] +
                      (self.data["screen_day_kelvin"] - self.data["screen_night_kelvin"]) * level) / 25) * 25
        dim = round(self.data["screen_night_dim"] * (1 - level))
        return (int(temp), int(dim))

    def update_screen(self, force=False):
        if not hasattr(self, "screen_status"):
            return
        if not self.data["screen_enabled"]:
            # Restore the saved original LUT on every connected display.
            if self.gamma.displays:
                self.gamma.restore()
            self.last_screen_profile = None
            self.screen_status.setText(self.t("screen_off"))
            self.screen_graph.update()
            return

        now = datetime.datetime.now()
        current = now.hour + now.minute / 60 + now.second / 3600
        profile = self.screen_profile(current)
        # Always examine EVERY monitor, even when the Kelvin value has not
        # changed. Windows may reset just one display after a theme switch,
        # sleep/resume or a monitor connection change.
        success = self.gamma.apply(*profile, force=force,
                                   profiles=self.monitor_profiles)
        total = len(self.gamma.targets)
        applied = len(self.gamma.applied_names)
        self.last_screen_profile = profile if success else None
        if not success:
            self.screen_status.setText(self.t("screen_unavailable") + " · " +
                                       self.t("screen_monitors", ok=applied, total=total))
        else:
            caption = (self.t("screen_now", temp=profile[0], dim=profile[1]) + " · " +
                       self.t("screen_monitors", ok=applied, total=total))
            if self.gamma.failed_names:
                caption += "\n" + self.t("screen_partial",
                                         names=", ".join(self.gamma.failed_names))
            self.screen_status.setText(caption)
        self.screen_graph.update()

    def display_configuration_changed(self, *_args):
        # Qt screen notifications are emitted for plugged/unplugged displays;
        # the native Windows event also catches resolution/driver changes.
        self.gamma.mark_display_change()
        if self.monitor_dialog is not None and self.monitor_dialog.isVisible():
            QTimer.singleShot(800, self.monitor_dialog.refresh_monitors)
        if self.wallpaper_monitor_dialog is not None and self.wallpaper_monitor_dialog.isVisible():
            QTimer.singleShot(800, self.wallpaper_monitor_dialog.refresh_monitors)
        if self.data["screen_enabled"]:
            QTimer.singleShot(500, lambda: self.update_screen(force=True))
            QTimer.singleShot(2300, lambda: self.update_screen(force=True))
        if self.data["wallpaper_enabled"]:
            if self.live_wallpaper.active_kind in ("video", "gif"):
                QTimer.singleShot(900, self.live_wallpaper.rebuild_surfaces)
            elif self.last_mode in ("light", "dark"):
                wallpaper = self.data["wallpaper_" + self.last_mode]
                src = resolve_wallpaper_source(wallpaper)
                if src and src["kind"] == "static":
                    QTimer.singleShot(1200,
                        lambda p=src["path"]: set_wallpaper_all_monitors(p))

    def nativeEvent(self, event_type, message):
        if WINDOWS:
            try:
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                # WM_DISPLAYCHANGE, WM_DEVICECHANGE, WM_POWERBROADCAST
                if msg.message in (0x007E, 0x0219, 0x0218):
                    self.display_configuration_changed()
                if msg.message in (0x0219, 0x0218):
                    self.kbd_resume_timer.start(2200)
            except (ValueError, TypeError, OSError):
                pass
        return super().nativeEvent(event_type, message)

    def expected_kbd_time_state(self):
        try:
            now = datetime.datetime.now().time()
            on_t = datetime.time.fromisoformat(self.data["kbd_on_time"])
            off_t = datetime.time.fromisoformat(self.data["kbd_off_time"])
        except ValueError:
            return None
        if on_t == off_t:
            return True
        if on_t < off_t:
            return on_t <= now < off_t
        return now >= on_t or now < off_t

    def expected_kbd_scheduled_state(self):
        """Desired backlight state for scheduled kinds, or None when undecidable."""
        kind = self.data["kbd_schedule"]
        if kind == "time":
            return self.expected_kbd_time_state()
        if kind == "automation":
            mode = self.expected_mode()
            return None if mode is None else mode == "dark"
        return None

    def update_kbd_panels(self):
        kind = self.data["kbd_schedule"]
        if hasattr(self, "auto_kbd_link"):
            self.auto_kbd_link.setText(self.t("auto_kbd_linked" if kind == "automation"
                                              else "auto_kbd_unlinked"))
        if not hasattr(self, "kbd_note"):
            return
        self.kbd_time_panel.setVisible(kind == "time")
        power = self.data["kbd_power"]
        show_link = False
        if kind == "automation":
            schedule = self.data["schedule_kind"]
            if schedule == "time":
                text = self.t("kbd_note_auto_time", dark=self.data["dark_time"],
                              light=self.data["light_time"], power=power)
            elif schedule == "sun":
                values = self.sun_times()
                if values:
                    _, sunrise, sunset = values
                    text = self.t("kbd_note_auto_sun", rise=sunrise.strftime("%H:%M"),
                                  set=sunset.strftime("%H:%M"), power=power)
                else:
                    text = self.t("kbd_note_auto_sun_missing")
                    show_link = True
            else:
                text = self.t("kbd_note_auto_off")
                show_link = True
        elif kind == "theme":
            text = self.t("kbd_note_theme", power=power)
        elif kind == "time":
            text = self.t("kbd_tip")
        else:
            text = self.t("kbd_note_manual")
        self.kbd_note.setText(text)
        self.kbd_note.setProperty("warn", show_link)
        self.kbd_note.style().unpolish(self.kbd_note)
        self.kbd_note.style().polish(self.kbd_note)
        self.kbd_go_automation.setVisible(kind == "automation")

    def go_to_tab(self, name):
        if name in self.TABS:
            self.pages.setCurrentIndex(self.TABS.index(name))

    def reveal_kbd_schedule(self):
        """Open Personalization, scroll to the backlight control and blink it."""
        self.go_to_tab("personalization")
        QTimer.singleShot(0, lambda: self._scroll_and_flash(
            self.personalization_scroll, (self.kbd_schedule_caption, self.kbd_schedule)))

    def _scroll_and_flash(self, scroll, widgets):
        target = widgets[-1]
        scroll.ensureWidgetVisible(target, 0, 90)
        self.flash_widgets(widgets)

    def flash_widgets(self, widgets, blinks=3):
        timer = getattr(self, "_flash_timer", None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()
        for widget in getattr(self, "_flash_targets", ()):
            self._set_flash(widget, False)
        self._flash_targets = tuple(widgets)
        state = {"step": 0}
        timer = QTimer(self)
        timer.setInterval(230)

        def step():
            on = state["step"] % 2 == 0 and state["step"] < blinks * 2
            for widget in self._flash_targets:
                self._set_flash(widget, on)
            state["step"] += 1
            if state["step"] > blinks * 2:
                timer.stop()

        timer.timeout.connect(step)
        self._flash_timer = timer
        step()
        timer.start()

    @staticmethod
    def _set_flash(widget, on):
        if widget.property("flash") == on:
            return
        widget.setProperty("flash", on)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def update_kbd_status(self):
        if not hasattr(self, "kbd_status"):
            return
        on = bool(self.data["kbd_on"])
        self.kbd_on_btn.setChecked(on)
        self.kbd_off_btn.setChecked(not on)
        power = self.data["kbd_power"]
        if self.kbd_detecting:
            self.kbd_status.setText(self.t("kbd_detecting"))
            return
        if not self.kbd_available:
            self.kbd_status.setText(self.t("kbd_none", power=power))
            return
        device = self.kbd_device_name or "Keyboard"
        if not self.kbd_last_ok:
            self.kbd_status.setText(self.t("kbd_status_sleep", device=device, power=power))
        elif on:
            self.kbd_status.setText(self.t("kbd_status_on", device=device, power=power))
        else:
            self.kbd_status.setText(self.t("kbd_status_off", device=device, power=power))

    def apply_keyboard(self, enabled, manual=False):
        enabled = bool(enabled)
        if manual and self.data["kbd_schedule"] in ("time", "automation"):
            # A manual press wins until the schedule itself flips again.
            self.kbd_manual_hold = self.expected_kbd_scheduled_state()
        if self.data["kbd_on"] != enabled:
            self.data["kbd_on"] = enabled
            registry_set(SETTINGS_KEY, {"kbd_on": enabled})
        # Turning on always uses the last saved non-zero power (kbd_power).
        self.update_kbd_status()
        self.kbd_worker.request_apply(enabled, self.data["kbd_power"])

    def sync_keyboard_schedule(self, force=False):
        kind = self.data["kbd_schedule"]
        if kind in ("time", "automation"):
            desired = self.expected_kbd_scheduled_state()
            if desired is None:
                return
            if force:
                self.kbd_manual_hold = None
            elif self.kbd_manual_hold is not None:
                if desired == self.kbd_manual_hold:
                    return
                self.kbd_manual_hold = None
            if force or desired != self.last_kbd_scheduled:
                self.last_kbd_scheduled = desired
                self.apply_keyboard(desired, manual=False)
        elif kind == "theme" and force:
            self.apply_keyboard(windows_dark(), manual=False)

    def handle_kbd_device_event(self):
        if not self.kbd_available:
            self.kbd_worker.request_probe()
        elif not self.kbd_last_ok or self.data["kbd_schedule"] in ("time", "theme", "automation"):
            self.kbd_worker.request_apply(self.data["kbd_on"], self.data["kbd_power"])

    def receive_kbd_state(self, result):
        if not isinstance(result, dict):
            return
        self.kbd_detecting = False
        self.kbd_available = bool(result.get("available"))
        if result.get("name"):
            self.kbd_device_name = result["name"]
        if result.get("action") == "probe":
            self.kbd_last_ok = True
            if self.kbd_available and self.data["kbd_schedule"] == "manual" and result.get("enabled") is not None:
                hw_on = bool(result["enabled"])
                if self.data["kbd_on"] != hw_on:
                    self.data["kbd_on"] = hw_on
                    registry_set(SETTINGS_KEY, {"kbd_on": hw_on})
            self.update_kbd_status()
            if self.data["kbd_schedule"] in ("time", "automation"):
                self.sync_keyboard_schedule(force=True)
            elif self.data["kbd_schedule"] == "theme" and self.data["schedule_kind"] == "manual":
                self.apply_keyboard(windows_dark(), manual=False)
        else:
            self.kbd_last_ok = bool(result.get("ok"))
            if not self.kbd_last_ok:
                self.kbd_retry_after = time.monotonic() + 20.0
            self.update_kbd_status()

    def tick(self):
        self.set_ui_theme()
        self.update_appearance_label()
        self.update_screen()
        self.sync_keyboard_schedule(force=False)
        if self.data["kbd_schedule"] == "theme" and not self.is_applying:
            # Follow theme switches made outside the app (Windows Settings etc.).
            dark_now = windows_dark()
            if dark_now != bool(self.data["kbd_on"]) and dark_now != self.last_seen_dark:
                self.apply_keyboard(dark_now, manual=False)
            self.last_seen_dark = dark_now
        if (self.kbd_available and not self.kbd_last_ok
                and time.monotonic() >= self.kbd_retry_after and idle_seconds() < 15):
            self.kbd_retry_after = time.monotonic() + 30.0
            self.kbd_worker.request_apply(self.data["kbd_on"], self.data["kbd_power"])
        if self.is_applying:
            return
        desired = self.expected_mode()
        if desired is None:
            return
        if self.manual_hold is not None:
            if desired == self.manual_hold:
                return
            self.manual_hold = None
        if desired == self.last_mode:
            return
        reason = self.guard_reason()
        if reason:
            if self.last_block != reason:
                self.status.setText(self.t("paused", reason=reason))
                self.last_block = reason
            return
        self.last_block = ""
        self.apply_theme(desired)

    def apply_theme(self, mode, manual=False):
        if not WINDOWS:
            self.set_status("windows_only")
            return
        if self.is_applying:
            return
        if manual and self.data["schedule_kind"] != "manual":
            self.manual_hold = self.expected_mode()
        self.is_applying = True
        path = self.data["theme_dark" if mode == "dark" else "theme_light"]
        if self.data["theme_enabled"] and path:
            if not Path(path).is_file() or Path(path).suffix.casefold() != ".theme":
                self.is_applying = False
                self.set_status("invalid_file")
                return
            try:
                os.startfile(path)
            except OSError:
                self.is_applying = False
                self.set_status("apply_failed")
                return
            # Windows theme files can overwrite color registry values.
            QTimer.singleShot(2000, lambda: self.finish_theme(mode))
        else:
            self.finish_theme(mode)

    def reapply_wallpaper_if_current(self, wallpaper, mode):
        if self.last_mode == mode and self.data["wallpaper_enabled"]:
            src = resolve_wallpaper_source(wallpaper)
            if src and src["kind"] == "static":
                set_wallpaper_all_monitors(src["path"])

    def finish_theme(self, mode):
        dark = mode == "dark"
        try:
            changes = {}
            if self.data["windows_mode"]:
                changes["SystemUsesLightTheme"] = int(not dark)
            if self.data["app_mode"]:
                changes["AppsUseLightTheme"] = int(not dark)
            registry_set(PERSONALIZE, changes)
            if self.data["title_accent"]:
                registry_set(DWM, {"ColorPrevalence": int(dark)})
            if self.data["taskbar_accent"]:
                registry_set(PERSONALIZE, {"ColorPrevalence": int(dark)})
            if self.data["touch_theme"]:
                registry_set(TOUCH, {"SelectedThemeName": "DarkTheme" if dark else "LightTheme",
                                     "SelectedThemeIndex": int(dark), "ThemeDataVersion": 2})
            if self.data["color_filter"]:
                set_color_filter(dark)
            wallpaper_problem = self.apply_wallpaper_for_mode(mode)
            notify_windows()
            # Explorer applies taskbar accent asynchronously; secondary
            # taskbars often miss the first notification.
            for delay in (800, 2500):
                QTimer.singleShot(delay, notify_taskbars)
            # Reconcile color ramps across all monitors after Windows applies
            # a theme; delayed passes handle asynchronous per-display resets.
            if self.data["wallpaper_enabled"] and not wallpaper_problem:
                # .theme files and Explorer can asynchronously replace the
                # static wallpaper on secondary screens after our first COM call.
                wallpaper = self.data["wallpaper_dark" if dark else "wallpaper_light"]
                src = resolve_wallpaper_source(wallpaper)
                if src and src["kind"] == "static":
                    for delay in (750, 2500, 5500):
                        QTimer.singleShot(delay,
                            lambda p=wallpaper, m=mode: self.reapply_wallpaper_if_current(p, m))
            if self.data["screen_enabled"]:
                QTimer.singleShot(350, lambda: self.update_screen(force=True))
                QTimer.singleShot(1800, lambda: self.update_screen(force=True))
                QTimer.singleShot(4200, lambda: self.update_screen(force=True))
            self.last_mode = mode
            if self.data["kbd_schedule"] == "theme":
                self.apply_keyboard(dark, manual=False)
            self.set_ui_theme()
            self.update_appearance_label()
            if wallpaper_problem:
                self.set_status("wallpaper_status_we_missing" if self.wallpaper_last_state == "we_missing" else "invalid_file")
            else:
                self.set_status("applied", mode=self.t("dark_word" if dark else "light_word"))
            if self.data["notify"] and self.tray.isVisible():
                self.tray.showMessage(DISPLAY_NAME, self.status.text(), QSystemTrayIcon.Information, 2500)
        except (OSError, ValueError, AttributeError):
            self.set_status("apply_failed")
        finally:
            self.is_applying = False

    def receive_gpu(self, value):
        if not self.data["game_guard"]:
            return
        self.gpu_value = value
        self.gpu_sampled = True
        self.update_gpu_label()
        if self.data["schedule_kind"] != "manual":
            self.tick()

    def update_gpu_label(self):
        if not self.data["game_guard"]:
            self.gpu_label.setText(self.t("gpu_idle"))
            self.gpu_bar.setValue(0)
        elif self.gpu_value is None:
            self.gpu_label.setText(self.t("gpu_unavailable" if self.gpu_sampled else "gpu_wait"))
            self.gpu_bar.setValue(0)
        else:
            self.gpu_label.setText(f"GPU: {self.gpu_value:g}%")
            self.gpu_bar.setValue(round(self.gpu_value))

    def browse_file(self, edit, kind):
        if kind == "image":
            filter_text = (
                "Wallpapers (*.png *.jpg *.jpeg *.bmp *.webp *.gif *.mp4 *.mkv *.avi *.webm project.json *.pkg);;"
                "Animated / Video (*.gif *.mp4 *.mkv *.avi *.webm);;"
                "Wallpaper Engine (project.json *.pkg);;"
                "Images (*.png *.jpg *.jpeg *.bmp *.webp);;"
                "All files (*)"
            )
            title = self.t("choose_wallpaper")
        else:
            filter_text = "Windows Theme (*.theme)"
            title = self.t("choose_theme")
        path, _ = QFileDialog.getOpenFileName(self, title, "", filter_text)
        if path:
            edit.setText(path)
            self.changed()

    def add_process(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("choose_exe"), "", "Applications (*.exe)")
        if not path:
            return
        existing = [s.strip() for s in self.apps_edit.text().split(",") if s.strip()]
        name = Path(path).name
        if name.casefold() not in {s.casefold() for s in existing}:
            existing.append(name)
        self.apps_edit.setText(", ".join(existing))
        self.controls["apps_guard"].setChecked(True)
        self.changed()

    @staticmethod
    def open_personalization():
        if WINDOWS:
            os.startfile("ms-settings:personalization-colors")

    def update_startup(self):
        if not WINDOWS:
            return
        if self.data["startup"]:
            if getattr(sys, "frozen", False):
                executable = f'"{sys.executable}" --minimized'
            else:
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                python_bin = pythonw if pythonw.is_file() else Path(sys.executable)
                executable = f'"{python_bin}" "{Path(__file__).resolve()}" --minimized'
            registry_set(STARTUP_KEY, {APP: executable})
        else:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_KEY, 0,
                                    winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, APP)
            except OSError:
                pass

    def build_tray(self):
        self.tray = QSystemTrayIcon(tray_icon(), self)
        menu = TrayMenu(self)
        menu.aboutToShow.connect(lambda: menu.set_dark(self.ui_is_dark))
        menu.addAction(DISPLAY_NAME, self.show_window)
        menu.addSeparator()
        self.tray_dark = menu.addAction(self.t("tray_dark"), lambda: self.apply_theme("dark", manual=True))
        self.tray_light = menu.addAction(self.t("tray_light"), lambda: self.apply_theme("light", manual=True))
        self.tray_kbd = menu.addAction(
            self.t("tray_kbd_toggle"),
            lambda: self.apply_keyboard(not self.data["kbd_on"], manual=True))
        menu.addSeparator()
        self.tray_exit = menu.addAction(self.t("quit"), self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip(DISPLAY_NAME)
        # Trigger = single left click; right click still opens the menu.
        self.tray.activated.connect(lambda reason: self.show_window()
                                    if reason == QSystemTrayIcon.Trigger else None)

    def update_tray(self):
        self.tray.setVisible(not self.data["hide_tray"] and QSystemTrayIcon.isSystemTrayAvailable())

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self.quit_requested:
            event.accept()
        else:
            event.ignore()
            self.hide()

    def quit_app(self):
        self.quit_requested = True
        if self.monitor_dialog is not None:
            self.monitor_dialog.close()
        if self.wallpaper_monitor_dialog is not None:
            self.wallpaper_monitor_dialog.close()
        self.live_wallpaper.stop()
        self.gamma.restore()
        self.kbd_worker.stop()
        self.kbd_worker.wait(3000)
        self.gpu_worker.requestInterruption()
        self.gpu_worker.wait(10000)
        self.tray.hide()
        QApplication.instance().quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont("Segoe UI", 9))
    app.setWindowIcon(app_icon())

    # Mutex prevents a second Windows process; local socket reopens the first.
    user = re.sub(r"[^\w-]", "_", os.environ.get("USERNAME", "user"))
    socket_name = f"ByteAutoTheme_{user}"
    mutex = None
    kernel = None
    if WINDOWS:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateMutexW
        create.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        create.restype = ctypes.c_void_p
        mutex = create(None, 0, f"Local\\ByteAutoTheme.{user}")
        if not mutex:
            return 1
        if ctypes.get_last_error() == 183:
            connection = QLocalSocket()
            connection.connectToServer(socket_name)
            if connection.waitForConnected(1500):
                connection.write(b"SHOW")
                connection.flush()
                connection.waitForBytesWritten(1000)
                connection.disconnectFromServer()
            kernel.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel.CloseHandle(mutex)
            return 0

    server = QLocalServer()
    if not server.listen(socket_name):
        if not WINDOWS:
            QLocalServer.removeServer(socket_name)
        if not server.listen(socket_name):
            if mutex and kernel:
                kernel.CloseHandle(mutex)
            return 1

    window = ByteAutoTheme()

    def reopen():
        while server.hasPendingConnections():
            connection = server.nextPendingConnection()
            window.show_window()
            connection.disconnectFromServer()
            connection.deleteLater()

    server.newConnection.connect(reopen)
    if "--minimized" not in sys.argv:
        window.show()
    try:
        return app.exec()
    finally:
        server.close()
        if mutex and kernel:
            kernel.CloseHandle(mutex)


def relaunch_without_console():
    """Keep a .py entry point; when possible, rerun with pythonw.exe."""
    if not WINDOWS or getattr(sys, "frozen", False) or "--console" in sys.argv:
        return False
    interpreter = Path(sys.executable)
    if interpreter.name.casefold() not in ("python.exe", "python3.exe"):
        return False
    pythonw = interpreter.with_name("pythonw.exe")
    if not pythonw.is_file():
        return False
    try:
        subprocess.Popen([str(pythonw), str(Path(__file__).resolve()), *sys.argv[1:]],
                         cwd=str(Path(__file__).resolve().parent),
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except OSError:
        return False


if __name__ == "__main__":
    if not relaunch_without_console():
        sys.exit(main())
