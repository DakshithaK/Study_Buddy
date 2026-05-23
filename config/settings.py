import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gemma4"
OLLAMA_FALLBACK_MODELS = []

DAILY_DSA_GOAL = 2
DAILY_SYSDESIGN_GOAL = 1
DAILY_AI_GOAL = 1

NUDGE_AFTER_MINS = 10
STUDY_START_HOUR = 9
STUDY_END_HOUR = 23

DB_PATH = os.path.join(BASE_DIR, "data", "buddy.db")
DASHBOARD_PORT = 5050

DISTRACTION_APPS = [
    "youtube", "instagram", "twitter", "reddit", "netflix",
    "reels", "tiktok", "zomato", "swiggy", "facebook",
    "snapchat", "x.com", "primevideo", "hotstar",
]

CODE_EDITOR_APPS = [
    "electron", "code", "visual studio code", "pycharm", "intellij", "idea",
    "xcode", "sublime", "vim", "nvim", "cursor", "zed",
]

DSA_APPS = [
    "leetcode", "geeksforgeeks", "codeforces", "hackerrank",
    "neetcode", "striver", "takeuforward", "tuf+", "tuf ", "cs50",
]

SYSDESIGN_APPS = [
    "grokking", "bytebytego", "system-design-primer", "excalidraw",
    "draw.io", "highscalability", "infoq", "martinfowler",
    "designgurus", "design school", "designschool",
]

AI_APPS = [
    "huggingface", "paperswithcode", "arxiv", "fast.ai",
    "deeplearning.ai", "karpathy", "distill.pub", "towardsdatascience",
    "kaggle", "openai", "anthropic", "langchain",
]

GENERAL_PRODUCTIVE_APPS = [
    "github", "gitlab", "stackoverflow", "oreilly", "safari books",
    "medium", "dev.to", "hashnode",
]

GITHUB_USERNAME = ""
GITHUB_TOKEN = ""
AUTO_SYNC_ENABLED = False

FALLBACK_NUDGES = [
    "Stop scrolling. Open LeetCode. Now.",
    "That YouTube video won't land you the job. Close it.",
    "Every minute on Instagram is a minute someone else is grinding. Choose.",
    "You had a plan. Remember? Get back to it.",
    "The recruiter won't ask about your reels. Close the tab.",
    "Distraction is a choice. So is focus. Pick one.",
    "You're one consistent week away from a breakthrough. Don't waste today.",
]

FALLBACK_MORNING = [
    "New day, new DSA problem. Let's go.",
    "Morning. Time to earn that FAANG offer. Open LeetCode.",
    "Today's goals are waiting. Attack them before they attack you.",
]

FALLBACK_EVENING = [
    "Day's done. How did you use it? Log your progress.",
    "Evening check-in: did you do the work, or did the work do you?",
    "Reflect on today. Log it. Tomorrow, do better.",
]
