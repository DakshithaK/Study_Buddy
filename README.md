# Study Buddy

A local Ollama-powered discipline agent that monitors your active window, detects distractions,
and sends personalized nudges to keep you on track across three learning goals:
**DSA**, **System Design**, and **AI/ML**.

## Setup

1. **Install Ollama** — https://ollama.com
2. **Pull a model**
   ```bash
   ollama serve          # in one terminal
   ollama pull llama3.2  # in another
   ```
3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Run**
   ```bash
   python main.py
   ```
5. **Open dashboard** — http://localhost:5050

## Flags

| Flag | Description |
|------|-------------|
| `--dry-run` | Run without Ollama (uses fallback messages) |
| `--no-scheduler` | Dashboard only, no background monitoring |

## Dashboard Pages

| Page | URL | Description |
|------|-----|-------------|
| Today | `/` | Stats per track, distraction time |
| Log | `/log` | Log problems solved, topics read, papers |
| Streaks | `/streak` | 30-day heatmap per track |
| Config | `/config` | Edit goals, nudge delay, Ollama model |

## How it works

- Polls active window every 5 minutes
- If you've been on a distraction site for >`NUDGE_AFTER_MINS` (default 10), it generates a roast-y nudge via Ollama and sends a desktop notification
- Sends morning motivation at 9 AM and an evening summary at 10 PM
- Each track (DSA, SysDesign, AI) has its own streak counter

## Platform notes

- **macOS**: notifications via `osascript`, window title via AppleScript
- **Linux**: notifications via `notify-send`, window title via `xdotool`
- **Windows**: notifications via `plyer` / `win10toast`, window via `pygetwindow`

Active window detection requires the relevant platform tool to be installed.
If unavailable, monitoring degrades gracefully — the dashboard and logging still work.
