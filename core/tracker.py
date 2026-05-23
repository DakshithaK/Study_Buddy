import sqlite3
import datetime
from config.settings import DB_PATH


def _conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with _conn() as con:
        cur = con.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                app TEXT,
                duration_mins REAL,
                category TEXT,
                track TEXT
            );
            CREATE TABLE IF NOT EXISTS dsa_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                problems_solved INTEGER DEFAULT 0,
                topics TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS sysdesign_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                topics_covered TEXT,
                case_studies TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS ai_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                papers_read INTEGER DEFAULT 0,
                projects_worked_on TEXT,
                courses_progress TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS streaks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                dsa_kept INTEGER DEFAULT 0,
                sysdesign_kept INTEGER DEFAULT 0,
                ai_kept INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS topic_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                track TEXT,
                topic TEXT,
                source_notes TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                synced_at TEXT,
                source TEXT,
                items_synced INTEGER DEFAULT 0,
                raw_json TEXT DEFAULT '{}'
            );
            CREATE TABLE IF NOT EXISTS standup_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                yesterday_summary TEXT DEFAULT '',
                today_focus TEXT DEFAULT '',
                blockers TEXT DEFAULT '',
                ollama_intention TEXT DEFAULT '',
                completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS weekly_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start_date TEXT,
                plan_text TEXT,
                generated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS weekly_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start_date TEXT,
                review_text TEXT,
                stats_json TEXT DEFAULT '{}',
                generated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS readiness_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_start_date TEXT UNIQUE,
                total_score REAL DEFAULT 0,
                breakdown_json TEXT DEFAULT '{}',
                label TEXT DEFAULT ''
            );
        """)
        con.commit()


def today():
    return datetime.date.today().isoformat()


def log_session(app: str, duration_mins: float, category: str, track: str = ""):
    with _conn() as con:
        con.execute(
            "INSERT INTO sessions (date, app, duration_mins, category, track) VALUES (?,?,?,?,?)",
            (today(), app, duration_mins, category, track),
        )
        con.commit()


def log_dsa_progress(problems_solved: int, topics: str = "", notes: str = ""):
    with _conn() as con:
        existing = con.execute(
            "SELECT id, problems_solved FROM dsa_log WHERE date=?", (today(),)
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE dsa_log SET problems_solved=?, topics=?, notes=? WHERE id=?",
                (existing[1] + problems_solved, topics, notes, existing[0]),
            )
        else:
            con.execute(
                "INSERT INTO dsa_log (date, problems_solved, topics, notes) VALUES (?,?,?,?)",
                (today(), problems_solved, topics, notes),
            )
        con.commit()


def log_sysdesign_progress(topics_covered: str, case_studies: str = "", notes: str = ""):
    with _conn() as con:
        existing = con.execute(
            "SELECT id FROM sysdesign_log WHERE date=?", (today(),)
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE sysdesign_log SET topics_covered=?, case_studies=?, notes=? WHERE id=?",
                (topics_covered, case_studies, notes, existing[0]),
            )
        else:
            con.execute(
                "INSERT INTO sysdesign_log (date, topics_covered, case_studies, notes) VALUES (?,?,?,?)",
                (today(), topics_covered, case_studies, notes),
            )
        con.commit()


def log_ai_progress(papers_read: int = 0, projects_worked_on: str = "", courses_progress: str = "", notes: str = ""):
    with _conn() as con:
        existing = con.execute(
            "SELECT id, papers_read FROM ai_log WHERE date=?", (today(),)
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE ai_log SET papers_read=?, projects_worked_on=?, courses_progress=?, notes=? WHERE id=?",
                (existing[1] + papers_read, projects_worked_on, courses_progress, notes, existing[0]),
            )
        else:
            con.execute(
                "INSERT INTO ai_log (date, papers_read, projects_worked_on, courses_progress, notes) VALUES (?,?,?,?,?)",
                (today(), papers_read, projects_worked_on, courses_progress, notes),
            )
        con.commit()


def get_today_stats():
    with _conn() as con:
        dsa = con.execute(
            "SELECT problems_solved, topics FROM dsa_log WHERE date=?", (today(),)
        ).fetchone() or (0, "")

        sd = con.execute(
            "SELECT topics_covered, case_studies FROM sysdesign_log WHERE date=?", (today(),)
        ).fetchone() or ("", "")

        ai = con.execute(
            "SELECT papers_read, projects_worked_on, courses_progress FROM ai_log WHERE date=?", (today(),)
        ).fetchone() or (0, "", "")

        sessions = con.execute(
            "SELECT category, SUM(duration_mins) FROM sessions WHERE date=? GROUP BY category",
            (today(),),
        ).fetchall()

        session_map = {row[0]: row[1] for row in sessions}

        return {
            "dsa": {"problems_solved": dsa[0], "topics": dsa[1]},
            "sysdesign": {"topics_covered": sd[0], "case_studies": sd[1]},
            "ai": {"papers_read": ai[0], "projects": ai[1], "courses": ai[2]},
            "distraction_mins": session_map.get("distraction", 0),
            "productive_mins": session_map.get("productive", 0) + session_map.get("dsa_work", 0),
        }


def update_streak():
    stats = get_today_stats()
    from config.settings import DAILY_DSA_GOAL, DAILY_SYSDESIGN_GOAL, DAILY_AI_GOAL

    dsa_kept = 1 if stats["dsa"]["problems_solved"] >= DAILY_DSA_GOAL else 0
    sd_kept = 1 if stats["sysdesign"]["topics_covered"] else 0
    ai_kept = 1 if (stats["ai"]["papers_read"] >= DAILY_AI_GOAL or stats["ai"]["courses"]) else 0

    with _conn() as con:
        con.execute(
            """INSERT INTO streaks (date, dsa_kept, sysdesign_kept, ai_kept)
               VALUES (?,?,?,?)
               ON CONFLICT(date) DO UPDATE SET
               dsa_kept=excluded.dsa_kept,
               sysdesign_kept=excluded.sysdesign_kept,
               ai_kept=excluded.ai_kept""",
            (today(), dsa_kept, sd_kept, ai_kept),
        )
        con.commit()

    return dsa_kept, sd_kept, ai_kept


def get_streak_per_track():
    with _conn() as con:
        rows = con.execute(
            "SELECT date, dsa_kept, sysdesign_kept, ai_kept FROM streaks ORDER BY date DESC LIMIT 30"
        ).fetchall()

    def count_streak(col_idx):
        streak = 0
        for row in rows:
            if row[col_idx]:
                streak += 1
            else:
                break
        return streak

    return {
        "dsa": count_streak(1),
        "sysdesign": count_streak(2),
        "ai": count_streak(3),
        "history": [
            {"date": r[0], "dsa": r[1], "sysdesign": r[2], "ai": r[3]}
            for r in reversed(rows)
        ],
    }
