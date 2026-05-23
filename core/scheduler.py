from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from config.settings import NUDGE_AFTER_MINS, STUDY_START_HOUR, STUDY_END_HOUR


def _check_and_nudge():
    from core.activity_monitor import check_activity
    from core.notifier import send_notification
    from core.tracker import get_today_stats
    from core.ollama_agent import generate_nudge

    status = check_activity()
    if status["category"] == "distraction" and status["distraction_mins"] >= NUDGE_AFTER_MINS:
        stats = get_today_stats()
        msg = generate_nudge(status["title"], status["distraction_mins"], stats)
        send_notification("Study Buddy", msg)


def _morning_motivation():
    from core.notifier import send_notification
    from core.ollama_agent import generate_morning_motivation
    msg = generate_morning_motivation()
    send_notification("Good Morning — Study Buddy", msg)


def _evening_summary():
    from core.notifier import send_notification
    from core.tracker import get_today_stats, get_streak_per_track, update_streak
    from core.ollama_agent import generate_evening_summary

    update_streak()
    stats = get_today_stats()
    streaks = get_streak_per_track()
    msg = generate_evening_summary(stats, streaks)
    send_notification("Evening Summary — Study Buddy", msg)


def _checkin():
    now = datetime.now()
    if not (STUDY_START_HOUR <= now.hour < STUDY_END_HOUR):
        return
    from core.tracker import get_today_stats
    from core.notifier import send_notification
    from config.settings import DAILY_DSA_GOAL, DAILY_SYSDESIGN_GOAL

    stats = get_today_stats()
    dsa_done = stats["dsa"]["problems_solved"]
    sd_done = bool(stats["sysdesign"]["topics_covered"])

    if dsa_done < DAILY_DSA_GOAL and not sd_done:
        send_notification("Study Buddy Check-in", "Still haven't hit your goals. What are you waiting for?")
    elif dsa_done < DAILY_DSA_GOAL:
        send_notification("Study Buddy Check-in", f"DSA: {dsa_done}/{DAILY_DSA_GOAL} done. Keep pushing.")
    else:
        send_notification("Study Buddy Check-in", "Goals looking good! Stay on track.")


def _run_standup():
    from core.standup import trigger_standup
    trigger_standup()


def _check_standup():
    from core.standup import check_standup_done
    check_standup_done()


def _weekly_plan():
    from core.weekly_planner import generate_weekly_plan
    try:
        generate_weekly_plan()
    except Exception as e:
        print(f"[scheduler] weekly plan failed: {e}")


def _weekly_review():
    from core.weekly_planner import generate_weekly_review
    try:
        generate_weekly_review()
    except Exception as e:
        print(f"[scheduler] weekly review failed: {e}")


def _auto_sync():
    from config import settings as cfg
    if not getattr(cfg, "AUTO_SYNC_ENABLED", False):
        return
    try:
        from core.sync import sync_github
        sync_github()
    except Exception as e:
        print(f"[scheduler] auto-sync failed: {e}")


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()

    scheduler.add_job(_check_and_nudge, "interval", minutes=5, id="activity_check")
    scheduler.add_job(_morning_motivation, "cron", hour=9, minute=0, id="morning")
    scheduler.add_job(_evening_summary, "cron", hour=22, minute=0, id="evening")
    scheduler.add_job(_checkin, "interval", minutes=30, id="checkin")

    # 9:00 AM: morning standup popup
    scheduler.add_job(_run_standup, "cron", hour=9, minute=0, id="standup")

    # 9:30 AM: reminder if standup not done
    scheduler.add_job(_check_standup, "cron", hour=9, minute=30, id="standup_reminder")

    # Sunday 8 PM: generate next week's plan
    scheduler.add_job(_weekly_plan, "cron", day_of_week="sun", hour=20, id="weekly_plan")

    # Sunday 9 PM: generate this week's review
    scheduler.add_job(_weekly_review, "cron", day_of_week="sun", hour=21, id="weekly_review")

    # Every 2 hours: auto-sync LeetCode + GitHub
    scheduler.add_job(_auto_sync, "interval", hours=2, id="auto_sync")

    return scheduler
