"""OS-level notification dispatch: win10toast on Windows, notify-send on Linux."""
from __future__ import annotations

import platform
import subprocess


def send(title: str, message: str) -> None:
    """Fire a best-effort OS notification. Silently fails if unavailable."""
    system = platform.system()
    try:
        if system == "Windows":
            _notify_windows(title, message)
        elif system == "Linux":
            _notify_linux(title, message)
        elif system == "Darwin":
            _notify_macos(title, message)
    except Exception:
        pass


def _notify_windows(title: str, message: str) -> None:
    try:
        from win10toast import ToastNotifier  # type: ignore
        ToastNotifier().show_toast(title, message, duration=5, threaded=True)
    except ImportError:
        # Fallback: PowerShell balloon notification
        ps = (
            f'Add-Type -AssemblyName System.Windows.Forms;'
            f'$n=New-Object System.Windows.Forms.NotifyIcon;'
            f'$n.Icon=[System.Drawing.SystemIcons]::Information;'
            f'$n.Visible=$true;'
            f'$n.ShowBalloonTip(5000,"{title}","{message}",'
            f'[System.Windows.Forms.ToolTipIcon]::Info)'
        )
        subprocess.Popen(
            ["powershell", "-WindowStyle", "Hidden", "-Command", ps],
            creationflags=0x08000000,  # CREATE_NO_WINDOW
        )


def _notify_linux(title: str, message: str) -> None:
    subprocess.Popen(["notify-send", title, message])


def _notify_macos(title: str, message: str) -> None:
    script = f'display notification "{message}" with title "{title}"'
    subprocess.Popen(["osascript", "-e", script])
