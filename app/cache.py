
import sqlite3
import hashlib
import json

from pathlib import Path
from datetime import datetime, timedelta, timezone
from contextlib import closing


class ResponseCache:

    def __init__(self, db_path=None, ttl_seconds=3600):

        if db_path is None:
            db_path = (
                Path(__file__).resolve().parent.parent
                / "gateway.db"
            )

        self.db_path = str(db_path)
        self.ttl_seconds = ttl_seconds

        self.create_table()

    # Database connection
    def get_connection(self):

        return sqlite3.connect(
            self.db_path,
            timeout=10
        )

    # Create cache and analytics tables
    def create_table(self):

        with closing(self.get_connection()) as conn:
            with conn:

                conn.execute("""
                    PRAGMA journal_mode=WAL
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS response_cache (
                        cache_key TEXT PRIMARY KEY,
                        response TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        model TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS cache_metrics (
                        id INTEGER PRIMARY KEY CHECK (id = 1),
                        total_hits INTEGER DEFAULT 0,
                        total_misses INTEGER DEFAULT 0,
                        total_writes INTEGER DEFAULT 0
                    )
                """)

                conn.execute("""
                    INSERT OR IGNORE INTO cache_metrics (id)
                    VALUES (1)
                """)

    # Generate unique cache key
    def generate_key(self, prompt, provider, model):

        cache_data = {
            "prompt": prompt,
            "provider": provider,
            "model": model
        }

        serialized = json.dumps(
            cache_data,
            sort_keys=True,
            ensure_ascii=False
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    # Retrieve cached response
    def get(self, prompt, provider, model):

        cache_key = self.generate_key(
            prompt,
            provider,
            model
        )

        now = datetime.now(timezone.utc).isoformat()

        with closing(self.get_connection()) as conn:
            with conn:

                result = conn.execute("""
                    SELECT response, provider, model
                    FROM response_cache
                    WHERE cache_key = ?
                    AND expires_at > ?
                """, (cache_key, now)).fetchone()

                if result is None:

                    conn.execute("""
                        UPDATE cache_metrics
                        SET total_misses = total_misses + 1
                        WHERE id = 1
                    """)

                    return None

                conn.execute("""
                    UPDATE cache_metrics
                    SET total_hits = total_hits + 1
                    WHERE id = 1
                """)

                return {
                    "response": result[0],
                    "provider": result[1],
                    "model": result[2],
                    "cache_hit": True
                }

    # Store response
    def set(self, prompt, provider, model, response):

        cache_key = self.generate_key(
            prompt,
            provider,
            model
        )

        now = datetime.now(timezone.utc)

        expires_at = now + timedelta(
            seconds=self.ttl_seconds
        )

        with closing(self.get_connection()) as conn:
            with conn:

                conn.execute("""
                    INSERT OR REPLACE INTO response_cache
                    (
                        cache_key,
                        response,
                        provider,
                        model,
                        created_at,
                        expires_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    cache_key,
                    response,
                    provider,
                    model,
                    now.isoformat(),
                    expires_at.isoformat()
                ))

                conn.execute("""
                    UPDATE cache_metrics
                    SET total_writes = total_writes + 1
                    WHERE id = 1
                """)

    # Get analytics
    def get_stats(self):

        now = datetime.now(timezone.utc).isoformat()

        with closing(self.get_connection()) as conn:

            metrics = conn.execute("""
                SELECT total_hits,
                       total_misses,
                       total_writes
                FROM cache_metrics
                WHERE id = 1
            """).fetchone()

            active_entries = conn.execute("""
                SELECT COUNT(*)
                FROM response_cache
                WHERE expires_at > ?
            """, (now,)).fetchone()[0]

            expired_entries = conn.execute("""
                SELECT COUNT(*)
                FROM response_cache
                WHERE expires_at <= ?
            """, (now,)).fetchone()[0]

        hits, misses, writes = metrics

        total_requests = hits + misses

        hit_rate = (
            (hits / total_requests) * 100
            if total_requests else 0
        )

        miss_rate = (
            (misses / total_requests) * 100
            if total_requests else 0
        )

        return {
            "total_requests": total_requests,
            "cache_hits": hits,
            "cache_misses": misses,
            "hit_rate": round(hit_rate, 2),
            "miss_rate": round(miss_rate, 2),
            "total_writes": writes,
            "active_entries": active_entries,
            "expired_entries": expired_entries
        }

    # Delete expired entries
    def delete_expired(self):

        now = datetime.now(timezone.utc).isoformat()

        with closing(self.get_connection()) as conn:
            with conn:

                cursor = conn.execute("""
                    DELETE FROM response_cache
                    WHERE expires_at <= ?
                """, (now,))

                return cursor.rowcount

    # Clear cache and reset analytics
    def clear(self):

        with closing(self.get_connection()) as conn:
            with conn:

                conn.execute("""
                    DELETE FROM response_cache
                """)

                conn.execute("""
                    UPDATE cache_metrics
                    SET total_hits = 0,
                        total_misses = 0,
                        total_writes = 0
                    WHERE id = 1
                """)
