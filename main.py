#!/usr/bin/env python3
import sys
import time
import threading
import argparse
from datetime import datetime


def ts():
    return datetime.now().strftime("%H:%M:%S")


def parse_args():
    parser = argparse.ArgumentParser(description="Study Buddy — local discipline agent")
    parser.add_argument("--dry-run", action="store_true", help="Start without Ollama, use fallback messages")
    parser.add_argument("--no-scheduler", action="store_true", help="Run dashboard only, no background monitoring")
    return parser.parse_args()


def main():
    args = parse_args()

    print(f"[{ts()}] Starting Study Buddy...")

    # Init database
    from core.tracker import init_db
    init_db()
    print(f"[{ts()}] Database ready")

    # Check Ollama
    if args.dry_run:
        print(f"[{ts()}] Dry-run mode: skipping Ollama, using fallback messages")
    else:
        from core.ollama_agent import check_ollama_status
        ok = check_ollama_status()
        if ok:
            from config.settings import OLLAMA_MODEL
            print(f"[{ts()}] Ollama connected (model: {OLLAMA_MODEL})")
        else:
            print(f"[{ts()}] Ollama not running — falling back to hardcoded messages")
            print(f"[{ts()}] Tip: run `ollama serve` in another terminal, then `ollama pull llama3.2`")

    # Start scheduler
    scheduler = None
    if not args.no_scheduler:
        try:
            from core.scheduler import create_scheduler
            scheduler = create_scheduler()
            scheduler.start()
            print(f"[{ts()}] Scheduler started (activity check every 5 min)")
        except Exception as e:
            print(f"[{ts()}] Scheduler failed to start: {e}")

    # Start Flask dashboard in a background thread
    from dashboard.app import app
    from config.settings import DASHBOARD_PORT

    flask_thread = threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=DASHBOARD_PORT, debug=False, use_reloader=False),
        daemon=True,
    )
    flask_thread.start()
    print(f"[{ts()}] Dashboard running at http://localhost:{DASHBOARD_PORT}")
    print(f"[{ts()}] Press Ctrl+C to stop")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n[{ts()}] Shutting down Study Buddy...")
        if scheduler:
            scheduler.shutdown(wait=False)
        print(f"[{ts()}] Goodbye. Don't forget to log today's progress!")
        sys.exit(0)


if __name__ == "__main__":
    main()
