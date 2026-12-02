"""Email deduplication and Claude API response cache with SQLite backend."""

import hashlib
import json
import logging
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

import aiosqlite

logger = logging.getLogger(__name__)


class EmailCache:
    """SQLite-backed cache for email deduplication and Claude analysis caching.

    Tables (created automatically on first use)::

        emails(id TEXT PRIMARY KEY, hash TEXT, analyzed_at REAL)
        analysis_cache(key TEXT PRIMARY KEY, response_json TEXT, ttl REAL)

    All public methods are async (aiosqlite). A sync ``get_sync`` helper is
    provided for code that cannot await.
    """

    DEFAULT_TTL_HOURS = 24
    DEFAULT_DB_PATH = "./data/cache.db"

    def __init__(
        self,
        db_path: Optional[str] = None,
        ttl_hours: float = DEFAULT_TTL_HOURS,
    ) -> None:
        self._db_path = db_path or os.environ.get(
            "CACHE_DB_PATH", self.DEFAULT_DB_PATH
        )
        self._ttl_hours = ttl_hours
        self._ttl_seconds = ttl_hours * 3600
        self._lock: Optional[sqlite3.Connection] = None

    # ------------------------------------------------------------------
    # Public API — async
    # ------------------------------------------------------------------

    async def initialize(self) -> None:
        """Create tables if they don't exist."""
        db_dir = Path(self._db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS emails (
                    id TEXT PRIMARY KEY,
                    hash TEXT NOT NULL,
                    analyzed_at REAL NOT NULL DEFAULT 0
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS analysis_cache (
                    key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL,
                    ttl REAL NOT NULL
                )
                """
            )
            await db.commit()

        logger.info("EmailCache initialized: db=%s ttl=%dh", self._db_path, self._ttl_hours)

    async def is_duplicate(self, email_id: str) -> bool:
        """Return True if *email_id* was already analyzed within TTL."""
        try:
            async with aiosqlite.connect(self._db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute(
                    "SELECT analyzed_at FROM emails WHERE id = ?", (email_id,)
                ) as cursor:
                    row = await cursor.fetchone()
                    if row is None:
                        return False
                    elapsed = time.time() - row["analyzed_at"]
                    return elapsed < self._ttl_seconds
        except Exception as exc:
            logger.warning("Duplicate check failed for '%s': %s", email_id, exc)
            return False

    async def store_email(self, email_id: str, email_hash: str) -> None:
        """Record that *email_id* has been analyzed."""
        try:
            async with aiosqlite.connect(self._db_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO emails (id, hash, analyzed_at)
                    VALUES (?, ?, ?)
                    """,
                    (email_id, email_hash, time.time()),
                )
                await db.commit()
        except Exception as exc:
            logger.warning("Failed to store email '%s' in cache: %s", email_id, exc)

    async def store_analysis(self, key: str, response_json: str) -> None:
        """Cache a Claude API response with TTL."""
        try:
            ttl = time.time() + self._ttl_seconds
            async with aiosqlite.connect(self._db_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO analysis_cache (key, response_json, ttl)
                    VALUES (?, ?, ?)
                    """,
                    (key, response_json, ttl),
                )
                await db.commit()
        except Exception as exc:
            logger.warning("Failed to store analysis cache for key '%s': %s", key, exc)

    async def get_cached_analysis(self, key: str) -> Optional[str]:
        """Return cached Claude response string, or ``None`` if missing/expired."""
        try:
            async with aiosqlite.connect(self._db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute(
                    "SELECT response_json, ttl FROM analysis_cache WHERE key = ?", (key,)
                ) as cursor:
                    row = await cursor.fetchone()
                    if row is None:
                        return None
                    if time.time() > row["ttl"]:
                        await db.execute("DELETE FROM analysis_cache WHERE key = ?", (key,))
                        await db.commit()
                        return None
                    return row["response_json"]
        except Exception as exc:
            logger.warning("Cache lookup failed for key '%s': %s", key, exc)
            return None

    async def compute_email_hash(self, subject: str, from_addr: str, body_preview: str) -> str:
        """Generate a dedup hash for an email."""
        raw = f"{subject}|{from_addr}|{body_preview[:500]}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def cleanup_expired(self) -> int:
        """Remove expired analysis_cache rows. Returns count deleted."""
        try:
            async with aiosqlite.connect(self._db_path) as db:
                cursor = await db.execute(
                    "DELETE FROM analysis_cache WHERE ttl < ?", (time.time(),)
                )
                await db.commit()
                deleted = cursor.rowcount
                if deleted:
                    logger.info("Cleaned up %d expired cache entries", deleted)
                return deleted
        except Exception as exc:
            logger.warning("Cleanup failed: %s", exc)
            return 0

    # ------------------------------------------------------------------
    # Sync helpers (for non-async contexts)
    # ------------------------------------------------------------------

    def is_duplicate_sync(self, email_id: str) -> bool:
        """Synchronous duplicate check."""
        try:
            conn = sqlite3.connect(self._db_path)
            cursor = conn.execute("SELECT analyzed_at FROM emails WHERE id = ?", (email_id,))
            row = cursor.fetchone()
            conn.close()
            if row is None:
                return False
            elapsed = time.time() - row[0]
            return elapsed < self._ttl_seconds
        except Exception as exc:
            logger.warning("Duplicate check failed for '%s': %s", email_id, exc)
            return False

    def get_cached_analysis_sync(self, key: str) -> Optional[str]:
        """Synchronous cache lookup."""
        try:
            conn = sqlite3.connect(self._db_path)
            cursor = conn.execute(
                "SELECT response_json, ttl FROM analysis_cache WHERE key = ?", (key,)
            )
            row = cursor.fetchone()
            conn.close()
            if row is None:
                return None
            if time.time() > row[1]:
                return None
            return row[0]
        except Exception as exc:
            logger.warning("Cache lookup failed for key '%s': %s", key, exc)
            return None
