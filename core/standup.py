import datetime
import sqlite3
from config.settings import DB_PATH


def _conn():
    return sqlite3.connect(DB_PATH)


def save_standup(answers: dict) -> str:
    intention = generate_standup_summary(answers)
    with _conn() as con:
        con.execute(
            """INSERT INTO standup_log (date, yesterday_summary, today_focus, blockers, ollama_intention, completed_at)
               VALUES (?,?,?,?,?,?)
               ON CONFLICT(date) DO UPDATE SET
               yesterday_summary=excluded.yesterday_summary,
               today_focus=excluded.today_focus,
               blockers=excluded.blockers,
               ollama_intention=excluded.ollama_intention,
               completed_at=excluded.completed_at""",
            (
                datetime.date.today().isoformat(),
                answers.get("yesterday", ""),
                answers.get("today_focus", ""),
                answers.get("blockers", ""),
                intention,
                datetime.datetime.now().isoformat(),
            ),
        )
        con.commit()
    return intention


def get_today_standup() -> dict | None:
    with _conn() as con:
        row = con.execute(
            "SELECT yesterday_summary, today_focus, blockers, ollama_intention, completed_at FROM standup_log WHERE date=?",
            (datetime.date.today().isoformat(),),
        ).fetchone()
    if row:
        return {
            "yesterday": row[0],
            "today_focus": row[1],
            "blockers": row[2],
            "intention": row[3],
            "completed_at": row[4],
        }
    return None


def get_standup_history(limit: int = 30) -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT date, yesterday_summary, today_focus, blockers, ollama_intention, completed_at "
            "FROM standup_log ORDER BY date DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {
            "date": r[0], "yesterday": r[1], "today_focus": r[2],
            "blockers": r[3], "intention": r[4], "completed_at": r[5],
        }
        for r in rows
    ]


def generate_standup_summary(answers: dict) -> str:
    try:
        from core.ollama_agent import _call_ollama
        prompt = (
            "Summarise this daily standup into one sharp, motivating sentence that captures the user's daily intention.\n"
            f"Yesterday: {answers.get('yesterday', 'not specified')}\n"
            f"Today's focus: {answers.get('today_focus', 'not specified')}\n"
            f"Blockers: {answers.get('blockers', 'none')}\n"
            "Return ONLY the one-sentence intention. No preamble, no quotes."
        )
        result = _call_ollama(prompt)
        if result:
            return result
    except Exception:
        pass
    return f"Today: {answers.get('today_focus', 'focused work')}"


def trigger_standup():
    try:
        _show_tkinter_standup()
    except Exception:
        _show_terminal_standup()


def _show_tkinter_standup():
    import tkinter as tk

    root = tk.Tk()
    root.title("Morning Standup — Study Buddy")
    root.attributes("-topmost", True)
    root.configure(bg="#0f1117")
    root.geometry("480x440")
    root.resizable(False, False)

    bg, fg, muted, accent = "#0f1117", "#e2e8f0", "#64748b", "#7c6fff"
    entry_bg = "#1a1d27"

    tk.Label(root, text="Morning Standup", bg=bg, fg=accent,
             font=("Segoe UI", 14, "bold")).pack(pady=(16, 8))

    fields = [
        ("What did you study yesterday?", 3),
        ("What's your focus today? Be specific.", 3),
        ("Any blockers or things to avoid today?", 2),
    ]
    texts = []
    for label_text, height in fields:
        tk.Label(root, text=label_text, bg=bg, fg=muted,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=20)
        t = tk.Text(root, height=height, bg=entry_bg, fg=fg, font=("Segoe UI", 10),
                    relief="flat", padx=6, pady=4, insertbackground=fg)
        t.pack(fill="x", padx=20, pady=(2, 10))
        texts.append(t)

    def submit():
        answers = {
            "yesterday": texts[0].get("1.0", "end").strip(),
            "today_focus": texts[1].get("1.0", "end").strip(),
            "blockers": texts[2].get("1.0", "end").strip(),
        }
        intention = save_standup(answers)
        for w in root.winfo_children():
            w.destroy()
        tk.Label(root, text="Standup saved!", bg=bg, fg="#4ade80",
                 font=("Segoe UI", 13, "bold")).pack(pady=(60, 12))
        tk.Label(root, text=intention, bg=bg, fg=fg,
                 font=("Segoe UI", 10), wraplength=420).pack(padx=20)
        root.after(3000, root.destroy)

    tk.Button(root, text="Submit Standup", command=submit, bg=accent, fg="#fff",
              font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=6,
              cursor="hand2").pack(pady=4)
    root.mainloop()


def _show_terminal_standup():
    print("\n--- Morning Standup (Study Buddy) ---")
    yesterday = input("What did you study yesterday? ").strip()
    focus = input("What's your focus today? Be specific: ").strip()
    blockers = input("Any blockers or things to avoid? ").strip()
    intention = save_standup({"yesterday": yesterday, "today_focus": focus, "blockers": blockers})
    print(f"\nDaily intention: {intention}\n")


def check_standup_done():
    if not get_today_standup():
        try:
            from core.notifier import send_notification
            send_notification("Study Buddy", "Morning standup not done yet. 60 seconds. Do it now.")
        except Exception:
            pass
