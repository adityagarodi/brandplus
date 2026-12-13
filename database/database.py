"""
BRANDPULSE - SQLite Database Module
Manages SQLite database connections, schema creation,
parameterized queries, and persistence for analysis sessions and posts.
"""

import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional
from services.insights_service import generate_smart_insights
from services.keyword_service import extract_top_keywords

# Define database directory and file path
DB_DIR = Path(__file__).resolve().parent
DB_PATH = DB_DIR / "brandpulse.db"


def get_db_connection() -> sqlite3.Connection:
    """
    Creates and returns a connection to the SQLite database.
    Configures sqlite3.Row for dictionary-like column access.
    """
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    # Enable foreign key support in SQLite
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ------------------------------------------------------------------------------
# 1. initialize_database()
# ------------------------------------------------------------------------------
def initialize_database():
    """
    Initializes the SQLite database tables if they do not already exist:
    - analysis_sessions
    - analyzed_posts
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Table 1: analysis_sessions
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand_name TEXT NOT NULL,
                total_posts INTEGER NOT NULL DEFAULT 0,
                positive_count INTEGER NOT NULL DEFAULT 0,
                negative_count INTEGER NOT NULL DEFAULT 0,
                neutral_count INTEGER NOT NULL DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Table 2: analyzed_posts
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS analyzed_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                post_text TEXT NOT NULL,
                username TEXT,
                source TEXT,
                sentiment TEXT,
                compound_score REAL DEFAULT 0.0,
                created_at TEXT,
                FOREIGN KEY (session_id) REFERENCES analysis_sessions(id) ON DELETE CASCADE
            )
            """
        )

        conn.commit()
        print("[Database] SQLite database tables verified and initialized successfully.")

    except sqlite3.Error as e:
        print(f"[Database Error] Failed to initialize database: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# 2. save_analysis_session(...)
# ------------------------------------------------------------------------------
def save_analysis_session(
    brand_name: str,
    total_posts: int,
    positive_count: int,
    negative_count: int,
    neutral_count: int,
) -> Optional[int]:
    """
    Saves a brand analysis session summary into analysis_sessions table.
    Uses parameterized queries to prevent SQL injection.
    Returns the generated session_id (INTEGER PRIMARY KEY) or None on error.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO analysis_sessions (
                brand_name, total_posts, positive_count, negative_count, neutral_count
            ) VALUES (?, ?, ?, ?, ?)
        """
        params = (
            brand_name.strip(),
            int(total_posts),
            int(positive_count),
            int(negative_count),
            int(neutral_count),
        )

        cursor.execute(query, params)
        conn.commit()
        session_id = cursor.lastrowid
        return session_id

    except sqlite3.Error as e:
        print(f"[Database Error] Failed to save analysis session: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# 3. save_analyzed_posts(...)
# ------------------------------------------------------------------------------
def save_analyzed_posts(session_id: int, posts: List[Dict[str, Any]]) -> int:
    """
    Saves a list of analyzed posts linked to a specific session_id.
    Uses parameterized batch execution (executemany) for efficiency.
    Returns the number of post records inserted.
    """
    if not posts or not session_id:
        return 0

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO analyzed_posts (
                session_id, post_text, username, source, sentiment, compound_score, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """

        records = []
        for p in posts:
            post_text = p.get("post_text") or p.get("text") or ""
            username = p.get("username") or p.get("author") or "anonymous"
            source = p.get("source") or p.get("platform") or "Demo Data"
            sentiment = p.get("sentiment") or p.get("sentiment_label") or "Neutral"
            compound_score = float(p.get("compound_score", 0.0))
            created_at = str(p.get("created_at") or p.get("created_date") or "")

            records.append((
                session_id,
                post_text,
                username,
                source,
                sentiment,
                compound_score,
                created_at,
            ))

        cursor.executemany(query, records)
        conn.commit()
        return len(records)

    except sqlite3.Error as e:
        print(f"[Database Error] Failed to save analyzed posts: {e}")
        if conn:
            conn.rollback()
        return 0
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# 4. get_dashboard_statistics()
# ------------------------------------------------------------------------------
def get_dashboard_statistics() -> Dict[str, Any]:
    """
    Computes global statistics across all stored analysis sessions and posts:
    - Total sessions executed
    - Total posts analyzed
    - Cumulative positive, negative, and neutral counts & percentages
    - Average brand health score benchmark
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Total Sessions
        cursor.execute("SELECT COUNT(*) AS total FROM analysis_sessions")
        total_sessions = cursor.fetchone()["total"]

        # Total Posts
        cursor.execute("SELECT COUNT(*) AS total FROM analyzed_posts")
        total_posts = cursor.fetchone()["total"]

        # Sentiment breakdown across all posts
        cursor.execute(
            """
            SELECT sentiment, COUNT(*) AS count
            FROM analyzed_posts
            GROUP BY sentiment
            """
        )
        counts = {"Positive": 0, "Negative": 0, "Neutral": 0}
        for row in cursor.fetchall():
            s = row["sentiment"]
            if s in counts:
                counts[s] = row["count"]

        # Calculate percentages
        pos_pct = round((counts["Positive"] / total_posts) * 100.0, 1) if total_posts > 0 else 0.0
        neg_pct = round((counts["Negative"] / total_posts) * 100.0, 1) if total_posts > 0 else 0.0
        neu_pct = round((counts["Neutral"] / total_posts) * 100.0, 1) if total_posts > 0 else 0.0

        # Average compound score across all posts
        cursor.execute("SELECT AVG(compound_score) AS avg_compound FROM analyzed_posts")
        avg_row = cursor.fetchone()
        avg_compound = round(avg_row["avg_compound"], 3) if avg_row and avg_row["avg_compound"] is not None else 0.0

        # Map average compound score [-1.0, 1.0] to a 0 - 100 health index
        health_score = round(((avg_compound + 1.0) / 2.0) * 100.0, 1)

        stats = {
            "total_searches": total_sessions,
            "total_sessions": total_sessions,
            "total_posts": total_posts,
            "positive_count": counts["Positive"],
            "negative_count": counts["Negative"],
            "neutral_count": counts["Neutral"],
            "positive_pct": pos_pct,
            "negative_pct": neg_pct,
            "neutral_pct": neu_pct,
            "avg_compound": avg_compound,
            "avg_health_score": health_score,
            "brand_health_score": health_score,
            "sentiment_counts": counts,
        }
        stats["insights"] = generate_smart_insights(stats, brand_name="Portfolio")
        return stats

    except sqlite3.Error as e:
        print(f"[Database Error] Error fetching dashboard statistics: {e}")
        return {
            "total_searches": 0,
            "total_sessions": 0,
            "total_posts": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "positive_pct": 0.0,
            "negative_pct": 0.0,
            "neutral_pct": 0.0,
            "avg_compound": 0.0,
            "avg_health_score": 50.0,
            "brand_health_score": 50.0,
            "sentiment_counts": {"Positive": 0, "Negative": 0, "Neutral": 0},
        }
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# 5. get_analysis_history(limit=50, search=None, sort_by="newest")
# ------------------------------------------------------------------------------
def get_analysis_history(
    limit: Optional[int] = 50,
    search: Optional[str] = None,
    sort_by: str = "newest",
) -> List[Dict[str, Any]]:
    """
    Retrieves analysis sessions from the analysis_sessions table.
    Enriches each record with calculated percentages and health scores for UI templates.
    Supports optional search by brand name, sorting (newest/oldest/brand/posts), and limit.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM analysis_sessions"
        params = []

        # Optional search by brand name
        if search and search.strip():
            query += " WHERE LOWER(brand_name) LIKE ?"
            params.append(f"%{search.strip().lower()}%")

        # Sorting option
        if sort_by == "oldest":
            query += " ORDER BY id ASC"
        elif sort_by in ("brand_asc", "brand"):
            query += " ORDER BY brand_name COLLATE NOCASE ASC"
        elif sort_by == "brand_desc":
            query += " ORDER BY brand_name COLLATE NOCASE DESC"
        elif sort_by in ("posts_desc", "posts"):
            query += " ORDER BY total_posts DESC, id DESC"
        elif sort_by == "posts_asc":
            query += " ORDER BY total_posts ASC, id DESC"
        else:  # "newest" (default)
            query += " ORDER BY id DESC"

        if limit is not None and int(limit) > 0:
            query += " LIMIT ?"
            params.append(int(limit))

        cursor.execute(query, params)
        rows = cursor.fetchall()

        history = []
        for r in rows:
            item = dict(r)
            total = item.get("total_posts", 0)
            pos = item.get("positive_count", 0)
            neg = item.get("negative_count", 0)
            neu = item.get("neutral_count", 0)

            # Compute percentage distributions
            item["positive_pct"] = round((pos / total) * 100.0, 1) if total > 0 else 0.0
            item["negative_pct"] = round((neg / total) * 100.0, 1) if total > 0 else 0.0
            item["neutral_pct"] = round((neu / total) * 100.0, 1) if total > 0 else 0.0

            # Approximation of health score: (pos - neg) scaled to 0-100
            diff = (pos - neg) / total if total > 0 else 0.0
            item["brand_health_score"] = round(((diff + 1.0) / 2.0) * 100.0, 1)
            item["data_source"] = "Demo Data"
            item["timestamp"] = item.get("created_at", "")

            history.append(item)

        return history

    except sqlite3.Error as e:
        print(f"[Database Error] Failed to fetch analysis history: {e}")
        return []
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# 6. get_posts_by_session(session_id)
# ------------------------------------------------------------------------------
def get_posts_by_session(session_id: int) -> List[Dict[str, Any]]:
    """
    Retrieves all analyzed posts belonging to a given session_id.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            SELECT * FROM analyzed_posts
            WHERE session_id = ?
            ORDER BY id ASC
        """
        cursor.execute(query, (int(session_id),))
        rows = cursor.fetchall()

        posts = []
        for r in rows:
            post = dict(r)
            # Ensure aliases for templates
            post["author"] = post.get("username", "anonymous")
            post["sentiment_label"] = post.get("sentiment", "Neutral")
            posts.append(post)

        return posts

    except sqlite3.Error as e:
        print(f"[Database Error] Failed to fetch posts for session #{session_id}: {e}")
        return []
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------------------
# Session Retrieval & Controller Helper Functions
# ------------------------------------------------------------------------------
def get_search_by_id(session_id: int) -> Optional[Dict[str, Any]]:
    """
    Fetches full session details and attaches its associated analyzed posts.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM analysis_sessions WHERE id = ?", (int(session_id),))
        row = cursor.fetchone()

        if not row:
            return None

        session_data = dict(row)
        total = session_data.get("total_posts", 0)
        pos = session_data.get("positive_count", 0)
        neg = session_data.get("negative_count", 0)
        neu = session_data.get("neutral_count", 0)

        session_data["positive_pct"] = round((pos / total) * 100.0, 1) if total > 0 else 0.0
        session_data["negative_pct"] = round((neg / total) * 100.0, 1) if total > 0 else 0.0
        session_data["neutral_pct"] = round((neu / total) * 100.0, 1) if total > 0 else 0.0
        diff = (pos - neg) / total if total > 0 else 0.0
        session_data["brand_health_score"] = round(((diff + 1.0) / 2.0) * 100.0, 1)
        session_data["data_source"] = "Demo Data"
        session_data["timestamp"] = session_data.get("created_at", "")

        # Generate rule-based Smart Insights
        session_data["insights"] = generate_smart_insights(
            session_data,
            brand_name=session_data.get("brand_name")
        )

        # Attach child posts
        session_data["posts"] = get_posts_by_session(session_id)
        session_data["keywords"] = extract_top_keywords(session_data["posts"], brand_name=session_data.get("brand_name"))
        return session_data

    except sqlite3.Error as e:
        print(f"[Database Error] Error fetching session #{session_id}: {e}")
        return None
    finally:
        if conn:
            conn.close()


def save_analysis(
    brand_name: str,
    summary: Dict[str, Any],
    posts: List[Dict[str, Any]],
    data_source: str = "Demo Data",
) -> Optional[int]:
    """
    Convenience wrapper function that calls both save_analysis_session()
    and save_analyzed_posts() in sequence.
    """
    total = summary.get("total_posts", len(posts))
    pos = summary.get("positive_count", 0)
    neg = summary.get("negative_count", 0)
    neu = summary.get("neutral_count", 0)

    session_id = save_analysis_session(
        brand_name=brand_name,
        total_posts=total,
        positive_count=pos,
        negative_count=neg,
        neutral_count=neu,
    )

    if session_id:
        save_analyzed_posts(session_id, posts)

    return session_id


def delete_search(session_id: int):
    """Deletes an analysis session and cascade-deletes all its linked posts."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM analyzed_posts WHERE session_id = ?", (int(session_id),))
        cursor.execute("DELETE FROM analysis_sessions WHERE id = ?", (int(session_id),))
        conn.commit()
    except sqlite3.Error as e:
        print(f"[Database Error] Failed to delete session #{session_id}: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()


# Backwards compatibility aliases
init_db = initialize_database
get_global_stats = get_dashboard_statistics
get_recent_searches = get_analysis_history
