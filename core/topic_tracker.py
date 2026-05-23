import datetime
import sqlite3
from config.settings import DB_PATH

DSA_TOPICS = [
    "Arrays", "Strings", "Linked Lists", "Stacks & Queues", "Hash Maps",
    "Binary Search", "Sliding Window", "Two Pointers", "Recursion", "Backtracking",
    "Trees", "BST", "Graphs (BFS/DFS)", "Dynamic Programming", "Greedy",
    "Heaps/Priority Queues", "Tries", "Intervals", "Bit Manipulation", "Math & Number Theory",
]

SD_TOPICS = [
    "Load Balancing", "Caching", "Database Sharding", "CAP Theorem", "Consistent Hashing",
    "Message Queues", "Rate Limiting", "CDN", "SQL vs NoSQL", "Microservices",
    "API Design (REST/GraphQL)", "Search Systems", "Notification Systems",
    "Design URL Shortener", "Design Twitter/Instagram Feed",
]

AI_TOPICS = [
    "Linear & Logistic Regression", "Neural Networks Basics", "CNNs", "RNNs/LSTMs",
    "Transformers & Attention", "Fine-tuning LLMs", "RAG (Retrieval Augmented Generation)",
    "Vector Databases", "Prompt Engineering", "LangChain/LlamaIndex",
    "Diffusion Models", "Reinforcement Learning Basics", "MLOps & Model Serving",
    "Evaluation Metrics", "AI Safety Basics",
]

TOPICS_BY_TRACK = {"dsa": DSA_TOPICS, "sysdesign": SD_TOPICS, "ai": AI_TOPICS}


def _conn():
    return sqlite3.connect(DB_PATH)


def log_topic(track: str, topic: str, date: str = None, source_notes: str = ""):
    date = date or datetime.date.today().isoformat()
    with _conn() as con:
        con.execute(
            "INSERT INTO topic_logs (date, track, topic, source_notes) VALUES (?,?,?,?)",
            (date, track, topic, source_notes),
        )
        con.commit()


def get_topic_coverage(track: str) -> dict:
    with _conn() as con:
        rows = con.execute(
            "SELECT topic, date FROM topic_logs WHERE track=? ORDER BY date",
            (track,),
        ).fetchall()
    coverage: dict = {}
    for topic, date in rows:
        coverage.setdefault(topic, []).append(date)
    return coverage


def get_never_touched(track: str) -> list:
    all_topics = TOPICS_BY_TRACK.get(track, [])
    coverage = get_topic_coverage(track)
    return [t for t in all_topics if t not in coverage]


def get_coverage_score(track: str) -> float:
    all_topics = TOPICS_BY_TRACK.get(track, [])
    if not all_topics:
        return 0.0
    coverage = get_topic_coverage(track)
    touched = sum(1 for t in all_topics if t in coverage)
    return round(touched / len(all_topics) * 100, 1)


def get_all_coverage() -> dict:
    result = {}
    for track, topics in TOPICS_BY_TRACK.items():
        coverage = get_topic_coverage(track)
        result[track] = {
            "topics": topics,
            "coverage": {t: len(coverage.get(t, [])) for t in topics},
            "score": get_coverage_score(track),
            "never_touched": get_never_touched(track),
        }
    return result
