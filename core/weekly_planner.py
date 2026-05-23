import datetime
import json
import sqlite3
from config.settings import DB_PATH


def _conn():
    return sqlite3.connect(DB_PATH)


def _week_start(offset_weeks: int = 0) -> str:
    today = datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday()) + datetime.timedelta(weeks=offset_weeks)
    return monday.isoformat()


def _get_last_7_days_context() -> dict:
    cutoff = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    with _conn() as con:
        dsa_problems = con.execute(
            "SELECT COALESCE(SUM(problems_solved), 0) FROM dsa_log WHERE date >= ?", (cutoff,)
        ).fetchone()[0]
        dsa_topics = con.execute(
            "SELECT topics FROM dsa_log WHERE date >= ? AND topics != ''", (cutoff,)
        ).fetchall()
        sd_topics = con.execute(
            "SELECT topics_covered FROM sysdesign_log WHERE date >= ? AND topics_covered != ''", (cutoff,)
        ).fetchall()
        ai_rows = con.execute(
            "SELECT courses_progress, projects_worked_on FROM ai_log WHERE date >= ?", (cutoff,)
        ).fetchall()
        streak_rows = con.execute(
            "SELECT dsa_kept, sysdesign_kept, ai_kept FROM streaks ORDER BY date DESC LIMIT 7"
        ).fetchall()

    dsa_streak = sum(1 for r in streak_rows if r[0])
    sd_streak = sum(1 for r in streak_rows if r[1])
    ai_streak = sum(1 for r in streak_rows if r[2])

    from core.topic_tracker import get_never_touched
    dsa_gaps = get_never_touched("dsa")
    sd_gaps = get_never_touched("sysdesign")
    ai_gaps = get_never_touched("ai")

    return {
        "dsa_problems_solved": dsa_problems,
        "dsa_topics": ", ".join(t[0] for t in dsa_topics if t[0]) or "none",
        "dsa_gaps": ", ".join(dsa_gaps[:5]) or "none",
        "sd_topics_covered": ", ".join(t[0] for t in sd_topics if t[0]) or "none",
        "sd_gaps": ", ".join(sd_gaps[:5]) or "none",
        "ai_tasks_done": ", ".join(f"{r[0]} {r[1]}".strip() for r in ai_rows if r[0] or r[1]) or "none",
        "ai_gaps": ", ".join(ai_gaps[:5]) or "none",
        "dsa_streak": dsa_streak,
        "sd_streak": sd_streak,
        "ai_streak": ai_streak,
    }


def generate_weekly_plan() -> str:
    from core.ollama_agent import _call_ollama
    ctx = _get_last_7_days_context()

    prompt = (
        "You are a strict tech interview coach. Based on this week's activity:\n"
        f"DSA: {ctx['dsa_problems_solved']} problems solved. Topics covered: {ctx['dsa_topics']}. "
        f"Topics NOT touched: {ctx['dsa_gaps']}.\n"
        f"System Design: {ctx['sd_topics_covered']}. Gaps: {ctx['sd_gaps']}.\n"
        f"AI/ML: {ctx['ai_tasks_done']}. Gaps: {ctx['ai_gaps']}.\n"
        f"Streak health: DSA {ctx['dsa_streak']} days, SD {ctx['sd_streak']} days, "
        f"AI {ctx['ai_streak']} days.\n\n"
        "Generate a realistic 7-day study plan for next week. Be specific — name actual "
        "topics (e.g. \"Monday: Binary Search + 3 LeetCode mediums\", \"Thursday: Design Twitter\"). "
        "Keep it achievable, not aspirational. Max 200 words."
    )
    plan = _call_ollama(prompt) or _fallback_plan()
    save_weekly_plan(plan)
    return plan


def generate_weekly_review() -> str:
    from core.ollama_agent import _call_ollama
    from config.settings import DAILY_DSA_GOAL

    cutoff = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    with _conn() as con:
        streak_rows = con.execute(
            "SELECT dsa_kept, sysdesign_kept, ai_kept FROM streaks ORDER BY date DESC LIMIT 7"
        ).fetchall()
        total_problems = con.execute(
            "SELECT COALESCE(SUM(problems_solved), 0) FROM dsa_log WHERE date >= ?", (cutoff,)
        ).fetchone()[0]
        sd_rows = con.execute(
            "SELECT topics_covered FROM sysdesign_log WHERE date >= ?", (cutoff,)
        ).fetchall()
        ai_rows = con.execute(
            "SELECT courses_progress, projects_worked_on FROM ai_log WHERE date >= ?", (cutoff,)
        ).fetchall()
        dist_hours = con.execute(
            "SELECT COALESCE(SUM(duration_mins)/60.0, 0) FROM sessions "
            "WHERE date >= ? AND category='distraction'", (cutoff,)
        ).fetchone()[0]

    dsa_done = sum(1 for r in streak_rows if r[0])
    sd_done = sum(1 for r in streak_rows if r[1])
    ai_done = sum(1 for r in streak_rows if r[2])
    perfect_days = sum(1 for r in streak_rows if all(r))
    sd_topics = ", ".join(r[0] for r in sd_rows if r[0]) or "none"
    ai_work = ", ".join(f"{r[0]} {r[1]}".strip() for r in ai_rows if r[0] or r[1]) or "none"

    prompt = (
        "You are a no-nonsense accountability coach doing a weekly review.\n"
        "This week's data:\n"
        f"- DSA: {dsa_done}/7 daily goals hit. Problems solved: {total_problems}.\n"
        f"- System Design: {sd_done}/7 daily goals hit. Topics: {sd_topics}.\n"
        f"- AI/ML: {ai_done}/7 daily goals hit. Work done: {ai_work}.\n"
        f"- Perfect days (all 3 tracks): {perfect_days}/7.\n"
        f"- Total distraction time: {round(dist_hours, 1)} hours.\n\n"
        "Write a 3-paragraph weekly review. Para 1: what they did well. Para 2: where they slacked "
        "and what it'll cost them. Para 3: one specific focus for next week. Be honest, slightly "
        "roast-y, but end on a motivating note. Max 150 words."
    )
    review = _call_ollama(prompt) or "Solid effort this week. Keep the momentum. Next week, go harder."

    stats = {
        "dsa_done": dsa_done, "sd_done": sd_done, "ai_done": ai_done,
        "perfect_days": perfect_days, "total_problems": total_problems,
        "distraction_hours": round(dist_hours, 1),
    }
    _save_weekly_review(review, stats)

    try:
        from core.readiness_score import save_score
        save_score()
    except Exception:
        pass

    return review


def save_weekly_plan(plan: str):
    week_start = _week_start(offset_weeks=1)
    with _conn() as con:
        con.execute(
            "INSERT INTO weekly_plans (week_start_date, plan_text, generated_at) VALUES (?,?,?)",
            (week_start, plan, datetime.datetime.now().isoformat()),
        )
        con.commit()


def _save_weekly_review(review: str, stats: dict):
    week_start = _week_start()
    with _conn() as con:
        con.execute(
            "INSERT INTO weekly_reviews (week_start_date, review_text, stats_json, generated_at) VALUES (?,?,?,?)",
            (week_start, review, json.dumps(stats), datetime.datetime.now().isoformat()),
        )
        con.commit()


def get_last_plan() -> dict:
    with _conn() as con:
        row = con.execute(
            "SELECT week_start_date, plan_text, generated_at FROM weekly_plans ORDER BY generated_at DESC LIMIT 1"
        ).fetchone()
    if row:
        return {"week_start": row[0], "plan": row[1], "generated_at": row[2]}
    return {}


def get_last_review() -> dict:
    with _conn() as con:
        row = con.execute(
            "SELECT week_start_date, review_text, stats_json, generated_at FROM weekly_reviews "
            "ORDER BY generated_at DESC LIMIT 1"
        ).fetchone()
    if not row:
        return {}
    try:
        stats = json.loads(row[2]) if row[2] else {}
    except Exception:
        stats = {}
    return {"week_start": row[0], "review": row[1], "stats": stats, "generated_at": row[3]}


def get_review_history() -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT week_start_date, review_text, stats_json, generated_at "
            "FROM weekly_reviews ORDER BY generated_at DESC"
        ).fetchall()
    result = []
    for row in rows:
        try:
            stats = json.loads(row[2]) if row[2] else {}
        except Exception:
            stats = {}
        result.append({"week_start": row[0], "review": row[1], "stats": stats, "generated_at": row[3]})
    return result


def _fallback_plan() -> str:
    return (
        "Monday: Arrays + 2 LeetCode easy\n"
        "Tuesday: Binary Search + 2 LeetCode medium\n"
        "Wednesday: System Design — Design URL Shortener\n"
        "Thursday: Trees + 2 LeetCode medium\n"
        "Friday: AI/ML — RAG pipeline or fine-tuning tutorial\n"
        "Saturday: Graphs (BFS/DFS) + 2 LeetCode medium\n"
        "Sunday: Weak spot review + System Design case study"
    )
