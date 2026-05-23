import json
import datetime
import sqlite3
import requests
from datetime import datetime as dt

AI_REPO_KEYWORDS = {
    "ml", "ai", "llm", "model", "neural", "transformer",
    "kaggle", "nlp", "cv", "pytorch", "tensorflow",
}


def _conn():
    from config.settings import DB_PATH
    return sqlite3.connect(DB_PATH)


def sync_github(username: str = "", token: str = "") -> dict:
    from config import settings as cfg
    username = username or getattr(cfg, "GITHUB_USERNAME", "")
    token = token or getattr(cfg, "GITHUB_TOKEN", "")
    if not username:
        return {"status": "skipped", "reason": "no username configured"}

    try:
        headers = {"Accept": "application/vnd.github+json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        resp = requests.get(
            f"https://api.github.com/users/{username}/events",
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        events = resp.json()
        today = datetime.date.today().isoformat()

        ai_commits = 0
        dsa_commits = 0
        for event in events:
            if event.get("type") != "PushEvent":
                continue
            if (event.get("created_at") or "")[:10] != today:
                continue
            repo_name = (event.get("repo") or {}).get("name", "").lower()
            commits = (event.get("payload") or {}).get("commits") or []
            commit_msgs = " ".join((c.get("message") or "").lower() for c in commits)
            text = repo_name + " " + commit_msgs

            if any(kw in text for kw in AI_REPO_KEYWORDS):
                ai_commits += len(commits)
            # NeetCode / DSA repos typically named neetcode, dsa, leetcode, algo, etc.
            if any(kw in text for kw in {"neetcode", "dsa", "leetcode", "algo", "blind75", "grind75"}):
                dsa_commits += len(commits)

        if ai_commits > 0:
            from core.tracker import log_ai_progress
            log_ai_progress(projects_worked_on=f"[auto-synced: {ai_commits} AI commit(s) on GitHub]")

        if dsa_commits > 0:
            from core.tracker import log_dsa_progress
            log_dsa_progress(dsa_commits, notes=f"[auto-synced: {dsa_commits} DSA commit(s) on GitHub]")

        raw = json.dumps({"ai_commits": ai_commits, "dsa_commits": dsa_commits})
        with _conn() as con:
            con.execute(
                "INSERT INTO sync_log (synced_at, source, items_synced, raw_json) VALUES (?,?,?,?)",
                (dt.now().isoformat(), "github", ai_commits + dsa_commits, raw),
            )
            con.commit()

        print(f"[sync] GitHub: ai_commits={ai_commits}, dsa_commits={dsa_commits}")
        return {"status": "ok", "ai_commits": ai_commits, "dsa_commits": dsa_commits}

    except Exception as e:
        print(f"[sync] GitHub sync failed: {e}")
        return {"status": "error", "reason": str(e)}


def get_last_sync_status() -> dict:
    with _conn() as con:
        rows = con.execute(
            "SELECT source, synced_at, items_synced FROM sync_log ORDER BY synced_at DESC LIMIT 10"
        ).fetchall()
    result: dict = {}
    for source, synced_at, items in rows:
        if source not in result:
            result[source] = {"synced_at": synced_at, "items_synced": items}
    return result
