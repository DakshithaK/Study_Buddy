import sys
import subprocess
import platform
from datetime import datetime
from config.settings import DISTRACTION_APPS, DSA_APPS, SYSDESIGN_APPS, AI_APPS, CODE_EDITOR_APPS, GENERAL_PRODUCTIVE_APPS

_OS = platform.system()

# Tracks continuous distraction time (minutes)
_distraction_start = None
_last_category = None
_last_app = ""


def get_active_window_title() -> str:
    try:
        if _OS == "Darwin":
            # Use a fast single-line osascript — multi-line version causes System Events timeouts
            script = 'tell application "System Events" to get name of first process whose frontmost is true'
            result = subprocess.run(
                ["osascript", "-e", script], capture_output=True, text=True, timeout=5
            )
            return result.stdout.strip()

        elif _OS == "Linux":
            # TODO: platform-specific — requires xdotool
            win_id = subprocess.run(
                ["xdotool", "getactivewindow"], capture_output=True, text=True, timeout=3
            ).stdout.strip()
            title = subprocess.run(
                ["xdotool", "getwindowname", win_id], capture_output=True, text=True, timeout=3
            ).stdout.strip()
            return title

        elif _OS == "Windows":
            # TODO: platform-specific — requires pygetwindow
            import pygetwindow as gw  # type: ignore
            win = gw.getActiveWindow()
            return win.title if win else ""

    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] activity_monitor: could not get window title: {e}")
    return ""


def classify_window(title: str) -> tuple[str, str]:
    """Returns (category, track). category: dsa_work | productive | distraction | idle"""
    title_lower = title.lower()

    for app in DISTRACTION_APPS:
        if app in title_lower:
            return "distraction", ""

    for app in DSA_APPS:
        if app in title_lower:
            return "dsa_work", "dsa"

    for app in SYSDESIGN_APPS:
        if app in title_lower:
            return "productive", "sysdesign"

    for app in AI_APPS:
        if app in title_lower:
            return "productive", "ai"

    for app in CODE_EDITOR_APPS:
        if app in title_lower:
            return "productive", ""

    for app in GENERAL_PRODUCTIVE_APPS:
        if app in title_lower:
            return "productive", ""

    if title_lower.strip():
        return "productive", ""

    return "idle", ""


def check_activity() -> dict:
    """Call every 5 minutes. Logs a session slice each time."""
    global _distraction_start, _last_category, _last_app

    title = get_active_window_title()
    category, track = classify_window(title)

    now = datetime.now()
    ts = now.strftime("%H:%M:%S")
    from core.tracker import log_session

    if category == "distraction":
        if _last_category != "distraction":
            _distraction_start = now
            print(f"[{ts}] Distraction detected: {title}")
        # Log each 5-min slice as it happens so dashboard updates in real time
        log_session(title, 5, "distraction")
        distraction_mins = (now - _distraction_start).total_seconds() / 60 if _distraction_start else 5
    else:
        _distraction_start = None
        distraction_mins = 0
        # Log productive/dsa time every poll so focus time shows on dashboard
        if category in ("productive", "dsa_work") and title:
            log_session(title, 5, category, track)
            print(f"[{ts}] Active: {title[:60]} ({category})")

    _last_category = category
    _last_app = title

    return {
        "title": title,
        "category": category,
        "track": track,
        "distraction_mins": distraction_mins,
    }
