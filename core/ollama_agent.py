import random
import requests
from datetime import datetime
from config.settings import (
    OLLAMA_URL, OLLAMA_MODEL, OLLAMA_FALLBACK_MODELS,
    FALLBACK_NUDGES, FALLBACK_MORNING, FALLBACK_EVENING,
)

_ollama_available = None


def _check_ollama() -> bool:
    global _ollama_available
    try:
        r = requests.get(OLLAMA_URL.replace("/api/generate", ""), timeout=3)
        _ollama_available = r.status_code == 200
    except Exception:
        _ollama_available = False
    if not _ollama_available:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Ollama not reachable — using fallback messages")
    return _ollama_available


def _call_ollama(prompt: str, model: str = OLLAMA_MODEL) -> str:
    models_to_try = [model] + [m for m in OLLAMA_FALLBACK_MODELS if m != model]
    for m in models_to_try:
        try:
            resp = requests.post(
                OLLAMA_URL,
                json={"model": m, "prompt": prompt, "stream": False},
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Ollama model {m} failed: {e}")
    return ""


def generate_nudge(distraction_app: str, minutes: float, stats: dict, settings: dict = None) -> str:
    if _ollama_available is None:
        _check_ollama()

    if settings is None:
        from config import settings as s
        settings = s

    dsa_goal = getattr(settings, "DAILY_DSA_GOAL", 2)
    sd_goal = getattr(settings, "DAILY_SYSDESIGN_GOAL", 1)
    ai_goal = getattr(settings, "DAILY_AI_GOAL", 1)

    dsa_done = stats.get("dsa", {}).get("problems_solved", 0)
    sd_done = 1 if stats.get("sysdesign", {}).get("topics_covered") else 0
    ai_done = stats.get("ai", {}).get("papers_read", 0)

    total = dsa_goal + sd_goal + ai_goal
    done = min(dsa_done, dsa_goal) + min(sd_done, sd_goal) + min(ai_done, ai_goal)
    overall_pct = int((done / total) * 100) if total else 0

    if not _ollama_available:
        return random.choice(FALLBACK_NUDGES)

    prompt = (
        f"You are a strict tech learning accountability buddy. "
        f"The user has been on {distraction_app} for {int(minutes)} minutes "
        f"instead of studying. Their goals today: {dsa_goal} DSA problems ({dsa_done} done), "
        f"{sd_goal} System Design topic ({sd_done} done), {ai_goal} AI task ({ai_done} done). "
        f"Total track progress: {overall_pct}% of today's goals completed. "
        f"Write a short (2-3 sentence) nudge message. Be direct, slightly roast-y but supportive. "
        f"Don't use emojis. Sound like a friend who won't let them slack off."
    )
    result = _call_ollama(prompt)
    return result if result else random.choice(FALLBACK_NUDGES)


def generate_morning_motivation(stats: dict = None) -> str:
    if _ollama_available is None:
        _check_ollama()
    if not _ollama_available:
        return random.choice(FALLBACK_MORNING)

    prompt = (
        "You are a strict tech learning accountability buddy. "
        "It's morning. Write a short (2 sentences max) motivational message to kick off a focused study day. "
        "Topics: DSA, System Design, AI/ML. Be punchy and direct. No emojis. South Asian engineering context is fine."
    )
    result = _call_ollama(prompt)
    return result if result else random.choice(FALLBACK_MORNING)


def generate_evening_summary(stats: dict, streaks: dict) -> str:
    if _ollama_available is None:
        _check_ollama()

    dsa_done = stats.get("dsa", {}).get("problems_solved", 0)
    sd_done = stats.get("sysdesign", {}).get("topics_covered", "")
    ai_done = stats.get("ai", {}).get("papers_read", 0)
    dist_mins = stats.get("distraction_mins", 0)

    if not _ollama_available:
        return (
            f"Day summary: {dsa_done} DSA problems, "
            f"{'1 SysDesign topic' if sd_done else '0 SysDesign'}, "
            f"{ai_done} AI papers. Distraction: {int(dist_mins)} mins. Log your progress!"
        )

    prompt = (
        f"You are a strict tech learning accountability buddy giving an evening summary. "
        f"Today's stats: DSA problems solved: {dsa_done}, System Design topics: {'yes' if sd_done else 'none'}, "
        f"AI papers: {ai_done}. Time wasted on distractions: {int(dist_mins)} mins. "
        f"DSA streak: {streaks.get('dsa', 0)} days, SysDesign streak: {streaks.get('sysdesign', 0)} days, "
        f"AI streak: {streaks.get('ai', 0)} days. "
        f"Write a 3-sentence evening summary: what went well, what didn't, and one thing to improve tomorrow. "
        f"Be honest and direct. No emojis."
    )
    result = _call_ollama(prompt)
    return result if result else random.choice(FALLBACK_EVENING)


def generate_celebration(track: str, detail: str) -> str:
    if _ollama_available is None:
        _check_ollama()
    if not _ollama_available:
        return f"Nice work on {track}! Keep going."

    prompt = (
        f"The user just made progress on {track}: {detail}. "
        f"Write a 1-2 sentence congratulations message. Be genuinely encouraging but brief. No emojis."
    )
    result = _call_ollama(prompt)
    return result if result else f"Nice work on {track}! Keep the momentum."


def check_ollama_status() -> bool:
    return _check_ollama()
