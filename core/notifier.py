import platform
import subprocess
from datetime import datetime

_OS = platform.system()


def send_notification(title: str, body: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] NOTIFY | {title}: {body}")

    try:
        if _OS == "Darwin":
            _notify_macos(title, body)
        elif _OS == "Linux":
            _notify_linux(title, body)
        elif _OS == "Windows":
            _notify_windows(title, body)
    except Exception as e:
        print(f"[{ts}] notifier error: {e}")


def _notify_macos(title: str, body: str):
    # Try osascript first, fall back to plyer
    try:
        script = f'display notification "{body}" with title "{title}"'
        subprocess.run(["osascript", "-e", script], timeout=5, check=True)
    except Exception:
        try:
            from plyer import notification  # type: ignore
            notification.notify(title=title, message=body, app_name="Study Buddy", timeout=8)
        except Exception:
            pass  # Already printed to stdout above


def _notify_linux(title: str, body: str):
    try:
        subprocess.run(["notify-send", "-t", "8000", title, body], timeout=5, check=True)
    except Exception:
        try:
            from plyer import notification  # type: ignore
            notification.notify(title=title, message=body, app_name="Study Buddy", timeout=8)
        except Exception:
            pass


def _notify_windows(title: str, body: str):
    try:
        from plyer import notification  # type: ignore
        notification.notify(title=title, message=body, app_name="Study Buddy", timeout=8)
    except Exception:
        try:
            from win10toast import ToastNotifier  # type: ignore
            ToastNotifier().show_toast(title, body, duration=8, threaded=True)
        except Exception:
            pass
