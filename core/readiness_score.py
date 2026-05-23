import json
import datetime
import sqlite3
from config.settings import DB_PATH


def _conn():
    return sqlite3.connect(DB_PATH)


def _week_start(date: datetime.date = None) -> str:
    d = date or datetime.date.today()
    monday = d - datetime.timedelta(days=d.weekday())
    return monday.isoformat()


def calculate_score() -> dict:
    from core.topic_tracker import get_coverage_score
    from core.tracker import get_streak_per_track

    thirty_days_ago = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()

    dsa_cov = get_coverage_score("dsa")
    sd_cov = get_coverage_score("sysdesign")
    ai_cov = get_coverage_score("ai")

    dsa_topic_pts = (dsa_cov / 100) * 20
    sd_topic_pts = (sd_cov / 100) * 15
    ai_topic_pts = (ai_cov / 100) * 10

    streaks = get_streak_per_track()
    dsa_streak = min(streaks.get("dsa", 0), 30)
    sd_streak = min(streaks.get("sysdesign", 0), 30)
    ai_streak = min(streaks.get("ai", 0), 30)

    dsa_streak_pts = (dsa_streak / 30) * 15
    sd_ai_streak_pts = (((sd_streak + ai_streak) / 2) / 30) * 10

    with _conn() as con:
        problems_30d = con.execute(
            "SELECT COALESCE(SUM(problems_solved), 0) FROM dsa_log WHERE date >= ?",
            (thirty_days_ago,),
        ).fetchone()[0]

    problems_pts = min(problems_30d / 60, 1.0) * 15

    # Hard ratio: estimated from GitHub sync DSA commits (proxy — heavier commit days = harder work)
    hard_pts = 0.0
    with _conn() as con:
        github_rows = con.execute(
            "SELECT raw_json FROM sync_log WHERE source='github' ORDER BY synced_at DESC LIMIT 30"
        ).fetchall()
    if github_rows:
        total_dsa = sum(json.loads(r[0]).get("dsa_commits", 0) for r in github_rows if r[0])
        # Award proportional points based on DSA commit activity (cap at 20 commits = full score)
        hard_pts = min(total_dsa / 20, 1.0) * 10

    plan_pts = 0.0
    with _conn() as con:
        total_plans = con.execute("SELECT COUNT(*) FROM weekly_plans").fetchone()[0]
    if total_plans > 0:
        plan_pts = min(total_plans / 4, 1.0) * 5

    total = (dsa_topic_pts + sd_topic_pts + ai_topic_pts + dsa_streak_pts +
             sd_ai_streak_pts + problems_pts + hard_pts + plan_pts)
    total = round(total, 1)

    breakdown = {
        "DSA Topic Coverage": round(dsa_topic_pts, 1),
        "SD Topic Coverage": round(sd_topic_pts, 1),
        "AI Topic Coverage": round(ai_topic_pts, 1),
        "DSA Streak (30d)": round(dsa_streak_pts, 1),
        "SD + AI Streak": round(sd_ai_streak_pts, 1),
        "Problems Volume": round(problems_pts, 1),
        "DSA Commit Activity": round(hard_pts, 1),
        "Plan Completion": round(plan_pts, 1),
    }
    max_pts = {
        "DSA Topic Coverage": 20, "SD Topic Coverage": 15, "AI Topic Coverage": 10,
        "DSA Streak (30d)": 15, "SD + AI Streak": 10, "Problems Volume": 15,
        "DSA Commit Activity": 10, "Plan Completion": 5,
    }

    return {
        "total": total,
        "breakdown": breakdown,
        "max_pts": max_pts,
        "label": get_score_label(total),
    }


def get_score_label(score: float) -> str:
    if score <= 30:
        return "Just Starting"
    elif score <= 50:
        return "Building Habits"
    elif score <= 70:
        return "Getting Serious"
    elif score <= 85:
        return "Interview Ready"
    else:
        return "Cracked It"


def save_score() -> dict:
    score_data = calculate_score()
    week_start = _week_start()
    with _conn() as con:
        con.execute(
            """INSERT INTO readiness_scores (week_start_date, total_score, breakdown_json, label)
               VALUES (?,?,?,?)
               ON CONFLICT(week_start_date) DO UPDATE SET
               total_score=excluded.total_score,
               breakdown_json=excluded.breakdown_json,
               label=excluded.label""",
            (week_start, score_data["total"], json.dumps(score_data["breakdown"]), score_data["label"]),
        )
        con.commit()
    return score_data


def get_score_history(weeks: int = 12) -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT week_start_date, total_score, label FROM readiness_scores ORDER BY week_start_date DESC LIMIT ?",
            (weeks,),
        ).fetchall()
    return [{"week": r[0], "score": r[1], "label": r[2]} for r in reversed(rows)]
