# Tech Learning Discipline Buddy — Project Instructions

## Project Overview

Build a **local Ollama-powered discipline agent** that runs as a background process on the user's laptop.
It monitors active window/app usage, detects distraction (YouTube, Instagram, Reddit, etc.),
and uses a local LLM via Ollama to send personalized nudges and motivational messages.
It tracks daily progress across three learning tracks: **DSA**, **System Design**, and **AI/ML**.
Shows a dashboard with streaks, stats, and per-track progress.

The user is a software engineer prepping across DSA, System Design, and AI learning who gets
distracted easily and wants an agent that acts like a strict-but-caring accountability buddy.
Tone of nudges: direct, slightly roast-y, motivating.

---

## What to Build

### Core Modules

1. **`core/activity_monitor.py`**
   - Poll the active window title every 60 seconds using:
     - Linux: `xdotool getactivewindow getwindowname` or `wnck`
     - macOS: `pyobjc` / `AppKit`
     - Windows: `pygetwindow`
   - Classify window as: `dsa_work`, `productive`, `distraction`, or `idle`
   - Distraction list (configurable): YouTube, Instagram, Twitter/X, Reddit, Netflix, Reels, TikTok, Zomato, Swiggy
   - Learning sites (count as productive), tagged by track:
     - **DSA**: LeetCode, GeeksforGeeks, Codeforces, HackerRank, NeetCode, Striver's A2Z, CS50
     - **System Design**: Grokking System Design, ByteByteGo, system-design-primer (GitHub), Excalidraw, Draw.io, High Scalability blog, InfoQ, Martin Fowler's blog
     - **AI/ML**: Hugging Face, Papers With Code, Arxiv, Fast.ai, DeepLearning.AI, Andrej Karpathy's blog, distill.pub, Towards Data Science, Kaggle, OpenAI docs, Anthropic docs, LangChain docs

2. **`core/ollama_agent.py`**
   - Connect to local Ollama API at `http://localhost:11434/api/generate`
   - Default model: `llama3.2` (fallback: `mistral`, `phi3`)
   - Generate nudge messages given: current distraction, time wasted, daily DSA goal progress
   - System prompt style: strict accountability buddy, slightly roast-y, South Asian context ok, short punchy messages (max 3 sentences)
   - Also generate: morning motivation, evening summary, streak celebration messages

3. **`core/tracker.py`**
   - SQLite database at `data/buddy.db`
   - Tables:
     - `sessions` (date, app, duration_mins, category, track)
     - `dsa_log` (date, problems_solved, topics, notes)
     - `sysdesign_log` (date, topics_covered, case_studies, notes)
     - `ai_log` (date, papers_read, projects_worked_on, courses_progress, notes)
     - `streaks` (date, dsa_kept, sysdesign_kept, ai_kept)
   - Functions: log_session(), log_dsa_progress(), log_sysdesign_progress(), log_ai_progress(), get_today_stats(), get_streak_per_track()

4. **`core/notifier.py`**
   - Send desktop notifications:
     - Linux: `notify-send` via subprocess
     - macOS: `osascript` / `plyer`
     - Windows: `plyer` or `win10toast`
   - Notification has title + body, optionally action buttons

5. **`core/scheduler.py`**
   - Uses `APScheduler` (BackgroundScheduler)
   - Jobs:
     - Every 5 min: check active window, if distraction > 10 min → nudge
     - 9:00 AM daily: morning motivation message
     - 10:00 PM daily: evening summary + streak update prompt
     - Every 30 min during study hours (9am–11pm): gentle check-in

6. **`dashboard/app.py`**
   - Simple local web dashboard using `Flask`
   - Runs at `http://localhost:5050`
   - Pages:
     - `/` — Today's summary: time per track (DSA / SysDesign / AI), distractions, goals met
     - `/log` — Tabbed form: log progress per track (DSA problems, SysDesign topics, AI papers/projects)
     - `/streak` — Per-track streak calendar heatmap (last 30 days), one row per track
     - `/config` — Edit distraction list, per-track daily goals, Ollama model

7. **`dashboard/templates/`** — Jinja2 HTML templates, dark theme, clean UI

8. **`main.py`**
   - Entry point: starts scheduler + Flask dashboard in background threads
   - Prints startup message with dashboard URL
   - Graceful shutdown on Ctrl+C

9. **`config/settings.py`**
   - All user-configurable settings as a dict or dataclass:
     - `OLLAMA_MODEL`, `OLLAMA_URL`
     - `DAILY_DSA_GOAL` (default: 2 problems)
     - `DAILY_SYSDESIGN_GOAL` (default: 1 topic/case study)
     - `DAILY_AI_GOAL` (default: 1 paper or 30 min course)
     - `DISTRACTION_APPS` list
     - `DSA_APPS` list
     - `NUDGE_AFTER_MINS` (default: 10)
     - `STUDY_START_HOUR`, `STUDY_END_HOUR`

---

## File Structure to Create

```
dsa-buddy/
├── CLAUDE.md                  ← this file
├── README.md
├── requirements.txt
├── main.py
├── config/
│   └── settings.py
├── core/
│   ├── activity_monitor.py
│   ├── ollama_agent.py
│   ├── tracker.py
│   ├── notifier.py
│   └── scheduler.py
├── dashboard/
│   ├── app.py
│   └── templates/
│       ├── base.html
│       ├── index.html
│       ├── log.html
│       ├── streak.html
│       └── config.html
└── data/
    └── .gitkeep
```

---

## Tech Stack & Dependencies

```
# requirements.txt should include:
flask
apscheduler
psutil
plyer
requests          # for Ollama API calls
pygetwindow       # Windows active window (optional)
pyobjc-framework-Cocoa  # macOS only (optional)
```

Detect OS at runtime and use the right window-fetching method. Wrap in try/except so it
degrades gracefully if a platform lib isn't available.

---

## Ollama Integration Notes

- Ollama must be running locally: `ollama serve`
- Check connectivity at startup; if Ollama is down, log a warning and skip LLM nudges
  (fall back to a hardcoded motivational message bank)
- API call pattern:
  ```python
  POST http://localhost:11434/api/generate
  {
    "model": "llama3.2",
    "prompt": "...",
    "stream": false
  }
  ```
- Response: `response["response"]`

---

## Nudge Prompt Template

```
You are a strict tech learning accountability buddy. The user has been on {distraction_app} for {minutes} minutes
instead of studying. Their goals today: {dsa_goal} DSA problems ({dsa_done} done), {sd_goal} System Design topic ({sd_done} done), {ai_goal} AI task ({ai_done} done).
Total track progress: {overall_pct}% of today's goals completed.
Write a short (2-3 sentence) nudge message. Be direct, slightly roast-y but supportive.
Don't use emojis. Sound like a friend who won't let them slack off.
```

---

## Key Behaviours

- **Don't nag constantly** — only nudge if distraction is continuous for `NUDGE_AFTER_MINS`
- **Celebrate wins** — when user logs any progress (problem solved, topic read, paper done), send a short congrats via Ollama
- **Evening summary** — at 10 PM, summarise the day per track: time wasted, progress on each track (DSA / SysDesign / AI), which streaks were kept
- **Streak logic** — each track has its own streak; a "perfect day" badge if all 3 tracks hit their goal

---

## Setup Instructions to Include in README

1. Install Ollama: https://ollama.com
2. Pull a model: `ollama pull llama3.2`
3. Clone this repo and cd into it
4. `pip install -r requirements.txt`
5. `python main.py`
6. Open dashboard: http://localhost:5050
7. Log problems solved via the dashboard or by running `python main.py log`

---

## Notes for Claude Code

- Prioritise making it actually runnable on first try — handle import errors gracefully
- Add clear `# TODO: platform-specific` comments where needed
- The user is on Linux (likely Ubuntu/Debian) as primary target, based in Bengaluru (South Asian context ok in nudge tone), but write cross-platform where easy
- Keep each file focused and under 200 lines where possible
- Add a `--dry-run` flag to `main.py` for testing without Ollama
- Use `print()` logs with timestamps for now (no logging framework needed)