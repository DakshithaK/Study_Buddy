import json
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from core.tracker import (
    get_today_stats, get_streak_per_track,
    log_dsa_progress, log_sysdesign_progress, log_ai_progress, update_streak,
)
from config import settings as cfg

app = Flask(__name__)
app.secret_key = "studybuddy-secret"


@app.route("/")
def index():
    stats = get_today_stats()
    streaks = get_streak_per_track()
    goals = {
        "dsa": cfg.DAILY_DSA_GOAL,
        "sysdesign": cfg.DAILY_SYSDESIGN_GOAL,
        "ai": cfg.DAILY_AI_GOAL,
    }
    try:
        from core.standup import get_today_standup
        standup = get_today_standup()
    except Exception:
        standup = None
    try:
        from core.readiness_score import calculate_score
        readiness = calculate_score()
    except Exception:
        readiness = None
    try:
        from core.sync import get_last_sync_status
        sync_status = get_last_sync_status()
    except Exception:
        sync_status = {}

    has_github = bool(getattr(cfg, "GITHUB_USERNAME", ""))
    return render_template(
        "index.html",
        stats=stats, streaks=streaks, goals=goals,
        standup=standup, readiness=readiness,
        sync_status=sync_status, has_github=has_github,
    )


@app.route("/log", methods=["GET", "POST"])
def log():
    from core.topic_tracker import TOPICS_BY_TRACK
    if request.method == "POST":
        track = request.form.get("track")
        try:
            if track == "dsa":
                problems = int(request.form.get("problems_solved", 0))
                topics_text = request.form.get("topics", "")
                notes = request.form.get("notes", "")
                log_dsa_progress(problems, topics_text, notes)
                _celebrate("DSA", f"{problems} problem(s) solved")
                _save_selected_topics(request.form.getlist("topic_tags"), "dsa")
                flash(f"Logged {problems} DSA problem(s)!", "success")

            elif track == "sysdesign":
                topics = request.form.get("topics_covered", "")
                cases = request.form.get("case_studies", "")
                notes = request.form.get("notes", "")
                log_sysdesign_progress(topics, cases, notes)
                _celebrate("System Design", topics)
                _save_selected_topics(request.form.getlist("topic_tags"), "sysdesign")
                flash("System Design progress logged!", "success")

            elif track == "ai":
                papers = int(request.form.get("papers_read", 0))
                projects = request.form.get("projects_worked_on", "")
                courses = request.form.get("courses_progress", "")
                notes = request.form.get("notes", "")
                log_ai_progress(papers, projects, courses, notes)
                _celebrate("AI/ML", f"{papers} paper(s), {courses}")
                _save_selected_topics(request.form.getlist("topic_tags"), "ai")
                flash("AI/ML progress logged!", "success")

        except Exception as e:
            flash(f"Error saving progress: {e}", "error")

        return redirect(url_for("log"))

    return render_template("log.html", topics=TOPICS_BY_TRACK)


def _save_selected_topics(tags: list, track: str):
    if not tags:
        return
    try:
        from core.topic_tracker import log_topic
        for tag in tags:
            log_topic(track, tag)
    except Exception:
        pass


def _celebrate(track: str, detail: str):
    try:
        from core.ollama_agent import generate_celebration
        from core.notifier import send_notification
        msg = generate_celebration(track, detail)
        send_notification(f"Nice work on {track}!", msg)
    except Exception:
        pass


@app.route("/streak")
def streak():
    streaks = get_streak_per_track()
    return render_template("streak.html", streaks=streaks)


@app.route("/config", methods=["GET", "POST"])
def config():
    if request.method == "POST":
        try:
            cfg.DAILY_DSA_GOAL = int(request.form.get("dsa_goal", cfg.DAILY_DSA_GOAL))
            cfg.DAILY_SYSDESIGN_GOAL = int(request.form.get("sd_goal", cfg.DAILY_SYSDESIGN_GOAL))
            cfg.DAILY_AI_GOAL = int(request.form.get("ai_goal", cfg.DAILY_AI_GOAL))
            cfg.NUDGE_AFTER_MINS = int(request.form.get("nudge_after", cfg.NUDGE_AFTER_MINS))
            cfg.OLLAMA_MODEL = request.form.get("ollama_model", cfg.OLLAMA_MODEL).strip()

            distraction_raw = request.form.get("distraction_apps", "")
            cfg.DISTRACTION_APPS = [x.strip().lower() for x in distraction_raw.split(",") if x.strip()]

            cfg.LEETCODE_USERNAME = request.form.get("leetcode_username", "").strip()
            cfg.GITHUB_USERNAME = request.form.get("github_username", "").strip()
            cfg.GITHUB_TOKEN = request.form.get("github_token", "").strip()
            cfg.AUTO_SYNC_ENABLED = bool(request.form.get("auto_sync_enabled"))

            flash("Settings saved for this session!", "success")
        except Exception as e:
            flash(f"Error saving settings: {e}", "error")
        return redirect(url_for("config"))

    return render_template("config.html", cfg=cfg)


# ── Feature 1: Weekly Planning ────────────────────────────────────────────────

@app.route("/weekly")
def weekly():
    from core.weekly_planner import get_last_plan, get_last_review
    plan = get_last_plan()
    review = get_last_review()
    return render_template("weekly.html", plan=plan, review=review)


@app.route("/weekly/generate", methods=["POST"])
def weekly_generate():
    action = request.form.get("action", "plan")
    try:
        if action == "plan":
            from core.weekly_planner import generate_weekly_plan
            generate_weekly_plan()
            flash("Next week's plan generated!", "success")
        else:
            from core.weekly_planner import generate_weekly_review
            generate_weekly_review()
            flash("Weekly review generated!", "success")
    except Exception as e:
        flash(f"Error generating: {e}", "error")
    return redirect(url_for("weekly"))


@app.route("/weekly/history")
def weekly_history():
    from core.weekly_planner import get_review_history
    reviews = get_review_history()
    return render_template("weekly_history.html", reviews=reviews)


# ── Feature 2: Topic Heatmap ──────────────────────────────────────────────────

@app.route("/heatmap")
def heatmap():
    from core.topic_tracker import get_all_coverage
    coverage = get_all_coverage()
    return render_template("heatmap.html", coverage=coverage)


@app.route("/heatmap/topic/<track>/<path:topic>")
def heatmap_topic(track, topic):
    from core.topic_tracker import get_topic_coverage
    coverage = get_topic_coverage(track)
    dates = coverage.get(topic, [])
    return jsonify({"topic": topic, "track": track, "dates": dates, "count": len(dates)})


# ── Feature 3: Sync ───────────────────────────────────────────────────────────

@app.route("/sync", methods=["POST"])
def manual_sync():
    source = request.form.get("source", "all")
    results = {}
    try:
        from core.sync import sync_github
        results["github"] = sync_github()
        flash("Sync complete!", "success")
    except Exception as e:
        flash(f"Sync error: {e}", "error")
    return redirect(request.referrer or url_for("index"))


# ── Feature 4: Readiness Score ────────────────────────────────────────────────

@app.route("/readiness")
def readiness():
    from core.readiness_score import calculate_score, get_score_history
    score = calculate_score()
    history = get_score_history()
    return render_template("readiness.html", score=score, history=history)


# ── Feature 5: Standup ────────────────────────────────────────────────────────

@app.route("/standup", methods=["GET", "POST"])
def standup():
    from core.standup import get_today_standup, save_standup
    if request.method == "POST":
        answers = {
            "yesterday": request.form.get("yesterday", ""),
            "today_focus": request.form.get("today_focus", ""),
            "blockers": request.form.get("blockers", ""),
        }
        intention = save_standup(answers)
        flash(f"Standup saved! Intention: {intention}", "success")
        return redirect(url_for("index"))
    existing = get_today_standup()
    return render_template("standup.html", existing=existing)


@app.route("/standup/history")
def standup_history():
    from core.standup import get_standup_history
    history = get_standup_history(60)
    return render_template("standup_history.html", history=history)
