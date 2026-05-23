# Additional Features — Tech Learning Discipline Buddy

These 5 features extend the base system defined in `CLAUDE.md`.
Build these after the core modules are working. Each feature lists its own
new files, DB changes, dashboard routes, and scheduler jobs.

Import this file in the root `CLAUDE.md` by adding `@FEATURES.md` at the bottom.

---

## Feature 1: Weekly Planning + Review

### What it does
Every Sunday night Ollama generates a personalized weekly plan based on weak spots
(topics skipped, tracks neglected). Every Sunday evening it auto-generates a written
review: what was crushed, what was avoided, streak health across all 3 tracks.

### New File: `core/weekly_planner.py`
- `generate_weekly_plan()` — queries last 7 days from DB, finds:
  - DSA topics not touched in 7+ days
  - System Design areas with 0 logs this week
  - AI track days missed
  - Sends all context to Ollama, returns a structured 7-day plan
- `generate_weekly_review()` — summarises the past week:
  - Total problems solved vs. goal
  - Best day / worst day per track
  - Streak maintained / broken
  - One paragraph Ollama-generated honest review (roast-y but fair)
- `save_weekly_plan(plan: str)` — stores in `weekly_plans` table
- `get_last_plan()` — fetch most recent plan for display

### DB Changes (`core/tracker.py`)
Add tables:
```sql
weekly_plans (id, week_start_date, plan_text, generated_at)
weekly_reviews (id, week_start_date, review_text, stats_json, generated_at)
```

### Scheduler Jobs (`core/scheduler.py`)
```python
# Every Sunday at 8:00 PM — generate next week's plan
scheduler.add_job(generate_weekly_plan, CronTrigger(day_of_week='sun', hour=20))

# Every Sunday at 9:00 PM — generate this week's review
scheduler.add_job(generate_weekly_review, CronTrigger(day_of_week='sun', hour=21))
```

### Dashboard Routes (`dashboard/app.py`)
- `/weekly` — shows current week's plan (day-by-day breakdown) + last week's review side by side
- `/weekly/history` — list of all past weekly reviews

### Weekly Plan Prompt Template
```
You are a strict tech interview coach. Based on this week's activity:
DSA: {dsa_problems_solved} problems solved. Topics covered: {dsa_topics}. Topics NOT touched: {dsa_gaps}.
System Design: {sd_topics_covered}. Gaps: {sd_gaps}.
AI/ML: {ai_tasks_done}. Gaps: {ai_gaps}.
Streak health: DSA {dsa_streak} days, SD {sd_streak} days, AI {ai_streak} days.

Generate a realistic 7-day study plan for next week. Be specific — name actual
topics (e.g. "Monday: Binary Search + 3 LeetCode mediums", "Thursday: Design Twitter").
Keep it achievable, not aspirational. Max 200 words.
```

### Weekly Review Prompt Template
```
You are a no-nonsense accountability coach doing a weekly review.
This week's data:
- DSA: {dsa_done}/{dsa_goal} daily goals hit. Problems solved: {total_problems}. Topics: {topics_list}.
- System Design: {sd_done}/{sd_goal} daily goals hit. Topics: {sd_topics}.
- AI/ML: {ai_done}/{ai_goal} daily goals hit. Work done: {ai_work}.
- Perfect days (all 3 tracks): {perfect_days}/7.
- Total distraction time: {distraction_hours} hours.

Write a 3-paragraph weekly review. Para 1: what they did well. Para 2: where they slacked
and what it'll cost them. Para 3: one specific focus for next week. Be honest, slightly roast-y,
but end on a motivating note. Max 150 words.
```

---

## Feature 2: Topic Coverage Heatmap

### What it does
Tracks *which specific topics* the user has studied vs. avoided across all 3 tracks.
Renders a visual heatmap in the dashboard so blind spots are impossible to ignore.

### New File: `core/topic_tracker.py`
- Predefined topic lists per track (see below)
- `log_topic(track, topic, date)` — mark a topic as studied on a date
- `get_topic_coverage(track)` — returns dict: `{topic: [dates_studied]}`
- `get_never_touched(track)` — topics with 0 study sessions ever
- `get_coverage_score(track)` — % of topics touched at least once

### Topic Lists (hardcode as constants, user can extend via config)

**DSA Topics** (20 core):
Arrays, Strings, Linked Lists, Stacks & Queues, Hash Maps, Binary Search,
Sliding Window, Two Pointers, Recursion, Backtracking, Trees, BST, Graphs (BFS/DFS),
Dynamic Programming, Greedy, Heaps/Priority Queues, Tries, Intervals, Bit Manipulation, Math & Number Theory

**System Design Topics** (15 core):
Load Balancing, Caching, Database Sharding, CAP Theorem, Consistent Hashing,
Message Queues, Rate Limiting, CDN, SQL vs NoSQL, Microservices, API Design (REST/GraphQL),
Search Systems, Notification Systems, Design URL Shortener, Design Twitter/Instagram Feed

**AI/ML Topics** (15 core):
Linear & Logistic Regression, Neural Networks Basics, CNNs, RNNs/LSTMs,
Transformers & Attention, Fine-tuning LLMs, RAG (Retrieval Augmented Generation),
Vector Databases, Prompt Engineering, LangChain/LlamaIndex, Diffusion Models,
Reinforcement Learning Basics, MLOps & Model Serving, Evaluation Metrics, AI Safety Basics

### DB Changes
```sql
topic_logs (id, date, track, topic, source_notes)
```

### Dashboard Route
- `/heatmap` — three side-by-side heatmaps (one per track)
  - Each cell = one topic; colour intensity = times studied (white → deep green)
  - Red border on topics never touched
  - Click a cell to see all log entries for that topic
  - Summary stat: "You've covered X/20 DSA topics, Y/15 SD topics, Z/15 AI topics"

### Integration with `/log` page
Add a multi-select dropdown on the log form: "Which topics did you work on today?"
Tags get saved to `topic_logs` automatically when user submits the daily log.

### Ollama Integration
In the weekly plan prompt, pass `get_never_touched()` results per track so the
planner specifically recommends neglected topics. In nudges, occasionally surface:
"You haven't touched DP in 12 days. It's 20% of interview questions."

---

## Feature 3: LeetCode + GitHub Auto-Sync

### What it does
Automatically pulls LeetCode solved count and GitHub commit activity so the user
doesn't have to manually log everything. Runs as a background sync job.

### New File: `core/sync.py`

#### LeetCode Sync
- Use LeetCode's unofficial GraphQL API (no auth needed for public stats):
  ```
  POST https://leetcode.com/graphql
  query: userProfilePublicProfile (username)
  ```
- Fetch: `totalSolved`, `easySolved`, `mediumSolved`, `hardSolved`, `recentSubmissions`
- `sync_leetcode(username)` — pulls stats, compares with last sync, logs delta to `dsa_log`
- Store `leetcode_username` in `config/settings.py`
- Recent submissions also extract topic tags → auto-populate `topic_logs`

#### GitHub Sync
- Use GitHub public API (no auth for public repos, optional token for private):
  ```
  GET https://api.github.com/users/{username}/events
  ```
- Filter for `PushEvent` commits today
- Classify repo as AI/ML project if repo name/description contains keywords:
  `ml, ai, llm, model, neural, transformer, kaggle, nlp, cv, pytorch, tensorflow`
- `sync_github(username)` — logs AI track activity if ML commits found today
- Store `github_username` in `config/settings.py`; `github_token` optional

#### Sync Schedule
```python
# Every 2 hours during study hours
scheduler.add_job(sync_leetcode, IntervalTrigger(hours=2))
scheduler.add_job(sync_github, IntervalTrigger(hours=2))
```

### DB Changes
```sql
sync_log (id, synced_at, source, items_synced, raw_json)
```
Add columns to `config/settings.py`:
```python
LEETCODE_USERNAME = ""      # set by user
GITHUB_USERNAME = ""        # set by user
GITHUB_TOKEN = ""           # optional, for private repos
AUTO_SYNC_ENABLED = True
```

### Dashboard Integration
- `/config` page: add fields for LeetCode username, GitHub username, GitHub token
- `/` home page: show "Last synced: X minutes ago" with per-source status
- Synced problems show a 🔄 icon in the log to distinguish from manual entries
- If LeetCode username not set, show a banner: "Connect LeetCode to enable auto-sync → /config"

### Graceful Failure
- Wrap all sync calls in try/except — never crash the main process on sync failure
- If LeetCode API is unreachable, log warning and skip (don't block dashboard)
- Rate limit: max 1 LeetCode API call per 30 minutes to avoid being blocked

---

## Feature 4: Interview Readiness Score

### What it does
A weekly 0–100 score that acts as a north star metric. Calculated from topic coverage,
consistency, problem volume, and difficulty distribution. Shown prominently on the dashboard.

### New File: `core/readiness_score.py`

### Scoring Formula (total = 100 points)

| Component | Weight | How calculated |
|---|---|---|
| DSA Topic Coverage | 20 pts | `(topics_touched / 20) * 20` |
| SD Topic Coverage | 15 pts | `(topics_touched / 15) * 15` |
| AI Topic Coverage | 10 pts | `(topics_touched / 15) * 10` |
| DSA Streak (last 30d) | 15 pts | `(streak_days / 30) * 15` |
| SD + AI Streak (last 30d) | 10 pts | `(avg_streak / 30) * 10` |
| Problems solved (last 30d) | 15 pts | capped at 60 problems = full score |
| Hard problem ratio | 10 pts | `(hard_solved / total_solved) * 10`, cap at 30% = full |
| Weekly plan completion | 5 pts | `(plans_hit / plans_made) * 5` last 4 weeks |

- `calculate_score()` → returns dict with total + component breakdown
- `get_score_history()` → weekly scores for the last 12 weeks (for trend chart)
- `get_score_label(score)` → returns label:
  - 0–30: "Just Starting 🌱"
  - 31–50: "Building Habits"
  - 51–70: "Getting Serious"
  - 71–85: "Interview Ready"
  - 86–100: "Cracked It 🔥"

### DB Changes
```sql
readiness_scores (id, week_start_date, total_score, breakdown_json, label)
```
Score is recalculated and saved every Sunday night (piggyback on weekly review job).

### Dashboard Integration
- `/` home page: large score display front and center with label + colour (red → green gradient)
- Score breakdown shown as a horizontal bar chart (one bar per component)
- `/readiness` — full page: current score breakdown + 12-week trend line chart
- Score delta from last week shown: "+4 pts this week" or "-2 pts — slacking on SD"

### Ollama Integration
When score drops week-over-week, include it in Sunday review nudge:
```
Your readiness score dropped from {last_score} to {this_score} this week.
The biggest gap: {lowest_component}. Address this first next week.
```

---

## Feature 5: Daily Standup with Ollama

### What it does
Each morning the agent asks 3 standup questions. Answers are stored and used to make
nudges smarter and more contextual throughout the day. Gives the agent memory of
what the user *planned* to do, so it can call them out if they drift.

### New File: `core/standup.py`
- `trigger_standup()` — opens a small Tkinter popup (or terminal prompt) at 9 AM with 3 questions:
  1. "What did you study yesterday? (DSA / SD / AI)"
  2. "What's your focus today? Be specific."
  3. "Any blockers or things to avoid today?"
- `save_standup(answers: dict)` — stores in `standup_log` table
- `get_today_standup()` — fetch today's answers for use in nudge context
- `generate_standup_summary(answers)` — Ollama summarises answers into a one-line daily intention

### DB Changes
```sql
standup_log (id, date, yesterday_summary, today_focus, blockers, ollama_intention, completed_at)
```

### Standup UI
- Prefer a **small Tkinter popup window** (always on top, can't be ignored)
- If Tkinter unavailable, fall back to terminal `input()` prompts
- Must be completable in under 60 seconds — keep it friction-free
- After submission, show Ollama's generated "daily intention" as a confirmation toast

### Scheduler Job
```python
# 9:00 AM daily — trigger standup
scheduler.add_job(trigger_standup, CronTrigger(hour=9, minute=0))

# If standup not completed by 9:30 AM, send a desktop notification reminder
scheduler.add_job(check_standup_done, CronTrigger(hour=9, minute=30))
```

### Integration with Nudges
When sending a distraction nudge, pull `get_today_standup()` and include the user's
own stated intention in the nudge prompt:

```
The user said this morning their focus today was: "{today_focus}".
They are currently on {distraction_app} for {minutes} minutes instead.
Call them out on this specifically. Keep it under 3 sentences.
```

This makes nudges feel personal and hard to ignore — the agent is holding them
to *their own words*, not generic advice.

### Dashboard Integration
- `/` home page: show today's standup answers in a collapsible card
- If standup not done yet, show a "Start your standup →" CTA button
- `/standup/history` — calendar view of past standups with completion rate %

---

## Updated File Structure

```
dsa-buddy/
├── CLAUDE.md
├── FEATURES.md                ← this file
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
│   ├── scheduler.py
│   ├── weekly_planner.py      ← Feature 1
│   ├── topic_tracker.py       ← Feature 2
│   ├── sync.py                ← Feature 3
│   ├── readiness_score.py     ← Feature 4
│   └── standup.py             ← Feature 5
├── dashboard/
│   ├── app.py
│   └── templates/
│       ├── base.html
│       ├── index.html
│       ├── log.html
│       ├── streak.html
│       ├── config.html
│       ├── weekly.html         ← Feature 1
│       ├── heatmap.html        ← Feature 2
│       ├── readiness.html      ← Feature 4
│       └── standup_history.html ← Feature 5
└── data/
    └── .gitkeep
```

## Updated requirements.txt additions
```
tkinter          # standup popup (usually pre-installed with Python)
PyGithub         # GitHub sync (optional, cleaner than raw requests)
```

---

## Build Order Recommendation

Build features in this order to avoid dependency issues:

1. **Feature 5 (Standup)** — standalone, gives richer context to everything else
2. **Feature 2 (Heatmap)** — needs topic list; feeds into Feature 1 and 4
3. **Feature 3 (Auto-Sync)** — populates data automatically; makes Features 1 and 4 more accurate
4. **Feature 4 (Readiness Score)** — depends on topic coverage + sync data being populated
5. **Feature 1 (Weekly Planning)** — best when all other data sources are flowing