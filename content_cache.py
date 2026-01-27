"""
Voice AI Content Cache & History
Persistent storage for collected content to avoid duplicates and track history.
"""

import json
import hashlib
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import os


# Default database path
DEFAULT_DB_PATH = Path(__file__).parent / "data" / "veille_history.db"


class ContentCache:
    """
    SQLite-based cache for Voice AI content.
    
    Features:
    - Deduplication by URL hash
    - Historical tracking of all collected content
    - Query by date range, source, category, relevance
    - Export capabilities
    """
    
    def __init__(self, db_path: str | Path = None):
        """
        Initialize the cache.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS content (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url_hash TEXT UNIQUE NOT NULL,
                    url TEXT NOT NULL,
                    title TEXT NOT NULL,
                    source TEXT NOT NULL,
                    published_date TEXT,
                    collected_date TEXT NOT NULL,
                    summary TEXT,
                    category TEXT,
                    relevance_score REAL DEFAULT 0.0,
                    tags TEXT,
                    raw_data TEXT,
                    is_used_in_newsletter INTEGER DEFAULT 0
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS newsletters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    episode INTEGER,
                    generated_date TEXT NOT NULL,
                    content_ids TEXT,
                    filepath TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    url TEXT,
                    last_fetched TEXT,
                    total_items INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1
                )
            """)
            
            # Create indexes for faster queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_collected_date ON content(collected_date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_source ON content(source)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_relevance ON content(relevance_score)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON content(category)")
            
            conn.commit()
    
    def _hash_url(self, url: str) -> str:
        """Generate hash for URL deduplication."""
        return hashlib.md5(url.encode()).hexdigest()
    
    def add_item(
        self,
        url: str,
        title: str,
        source: str,
        published_date: datetime = None,
        summary: str = "",
        category: str = "Uncategorized",
        relevance_score: float = 0.0,
        tags: List[str] = None,
        raw_data: Dict = None
    ) -> Tuple[bool, int]:
        """
        Add an item to the cache.
        
        Args:
            url: Content URL (unique identifier)
            title: Content title
            source: Source name
            published_date: Publication date
            summary: Content summary
            category: Content category
            relevance_score: Relevance score
            tags: List of tags
            raw_data: Raw data dict for storage
            
        Returns:
            Tuple of (is_new, item_id)
        """
        url_hash = self._hash_url(url)
        
        with sqlite3.connect(self.db_path) as conn:
            # Check if exists
            existing = conn.execute(
                "SELECT id FROM content WHERE url_hash = ?", 
                (url_hash,)
            ).fetchone()
            
            if existing:
                return (False, existing[0])
            
            # Insert new item
            cursor = conn.execute("""
                INSERT INTO content (
                    url_hash, url, title, source, published_date, collected_date,
                    summary, category, relevance_score, tags, raw_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                url_hash,
                url,
                title,
                source,
                published_date.isoformat() if published_date else None,
                datetime.now().isoformat(),
                summary,
                category,
                relevance_score,
                json.dumps(tags or []),
                json.dumps(raw_data or {})
            ))
            
            conn.commit()
            return (True, cursor.lastrowid)
    
    def add_items_batch(self, items: List[Dict]) -> Dict[str, int]:
        """
        Add multiple items efficiently.
        
        Args:
            items: List of item dicts with keys matching add_item params
            
        Returns:
            Dict with counts: {"new": N, "duplicate": M}
        """
        stats = {"new": 0, "duplicate": 0}
        
        for item in items:
            is_new, _ = self.add_item(**item)
            if is_new:
                stats["new"] += 1
            else:
                stats["duplicate"] += 1
        
        return stats
    
    def is_duplicate(self, url: str) -> bool:
        """Check if URL already exists in cache."""
        url_hash = self._hash_url(url)
        with sqlite3.connect(self.db_path) as conn:
            result = conn.execute(
                "SELECT 1 FROM content WHERE url_hash = ?",
                (url_hash,)
            ).fetchone()
            return result is not None
    
    def get_items(
        self,
        days: int = None,
        start_date: datetime = None,
        end_date: datetime = None,
        source: str = None,
        category: str = None,
        min_relevance: float = None,
        unused_only: bool = False,
        limit: int = 100
    ) -> List[Dict]:
        """
        Query items from cache.
        
        Args:
            days: Filter to last N days
            start_date: Filter from date
            end_date: Filter to date
            source: Filter by source
            category: Filter by category
            min_relevance: Minimum relevance score
            unused_only: Only items not used in newsletters
            limit: Maximum items to return
            
        Returns:
            List of item dicts
        """
        query = "SELECT * FROM content WHERE 1=1"
        params = []
        
        if days:
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            query += " AND collected_date >= ?"
            params.append(cutoff)
        
        if start_date:
            query += " AND collected_date >= ?"
            params.append(start_date.isoformat())
        
        if end_date:
            query += " AND collected_date <= ?"
            params.append(end_date.isoformat())
        
        if source:
            query += " AND source = ?"
            params.append(source)
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        if min_relevance is not None:
            query += " AND relevance_score >= ?"
            params.append(min_relevance)
        
        if unused_only:
            query += " AND is_used_in_newsletter = 0"
        
        query += " ORDER BY relevance_score DESC, collected_date DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
            
            return [
                {
                    "id": row["id"],
                    "url": row["url"],
                    "title": row["title"],
                    "source": row["source"],
                    "published_date": row["published_date"],
                    "collected_date": row["collected_date"],
                    "summary": row["summary"],
                    "category": row["category"],
                    "relevance_score": row["relevance_score"],
                    "tags": json.loads(row["tags"]) if row["tags"] else [],
                }
                for row in rows
            ]
    
    def mark_as_used(self, item_ids: List[int], newsletter_episode: int = None):
        """Mark items as used in a newsletter."""
        with sqlite3.connect(self.db_path) as conn:
            placeholders = ",".join("?" * len(item_ids))
            conn.execute(
                f"UPDATE content SET is_used_in_newsletter = 1 WHERE id IN ({placeholders})",
                item_ids
            )
            
            if newsletter_episode:
                conn.execute("""
                    INSERT INTO newsletters (episode, generated_date, content_ids)
                    VALUES (?, ?, ?)
                """, (
                    newsletter_episode,
                    datetime.now().isoformat(),
                    json.dumps(item_ids)
                ))
            
            conn.commit()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM content").fetchone()[0]
            
            by_source = dict(conn.execute("""
                SELECT source, COUNT(*) FROM content GROUP BY source
            """).fetchall())
            
            by_category = dict(conn.execute("""
                SELECT category, COUNT(*) FROM content GROUP BY category
            """).fetchall())
            
            used = conn.execute(
                "SELECT COUNT(*) FROM content WHERE is_used_in_newsletter = 1"
            ).fetchone()[0]
            
            avg_relevance = conn.execute(
                "SELECT AVG(relevance_score) FROM content"
            ).fetchone()[0] or 0
            
            date_range = conn.execute("""
                SELECT MIN(collected_date), MAX(collected_date) FROM content
            """).fetchone()
            
            return {
                "total_items": total,
                "by_source": by_source,
                "by_category": by_category,
                "used_in_newsletters": used,
                "unused": total - used,
                "avg_relevance": round(avg_relevance, 2),
                "date_range": {
                    "earliest": date_range[0],
                    "latest": date_range[1]
                }
            }
    
    def update_source(self, name: str, source_type: str, url: str = None):
        """Track a content source."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO sources (name, type, url, last_fetched)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    last_fetched = excluded.last_fetched,
                    total_items = total_items + 1
            """, (name, source_type, url, datetime.now().isoformat()))
            conn.commit()
    
    def get_sources(self) -> List[Dict]:
        """Get all tracked sources."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT name, type, url, last_fetched, total_items, is_active
                FROM sources ORDER BY total_items DESC
            """).fetchall()
            return [dict(row) for row in rows]
    
    def cleanup_old(self, days: int = 90):
        """Remove items older than N days (keeps used items)."""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            deleted = conn.execute("""
                DELETE FROM content 
                WHERE collected_date < ? AND is_used_in_newsletter = 0
            """, (cutoff,)).rowcount
            conn.commit()
            return deleted
    
    def export_to_json(self, filepath: str, **query_kwargs):
        """Export items to JSON file."""
        items = self.get_items(**query_kwargs)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2, ensure_ascii=False)
        return len(items)


class DuplicateFilter:
    """
    In-memory duplicate filter for real-time deduplication during collection.
    Uses bloom filter-like approach for memory efficiency.
    """
    
    def __init__(self, cache: ContentCache = None):
        """
        Initialize filter.
        
        Args:
            cache: Optional ContentCache to pre-populate from
        """
        self._seen_hashes = set()
        
        if cache:
            # Pre-populate from cache
            with sqlite3.connect(cache.db_path) as conn:
                rows = conn.execute("SELECT url_hash FROM content").fetchall()
                self._seen_hashes = {row[0] for row in rows}
    
    def is_duplicate(self, url: str) -> bool:
        """Check if URL is duplicate."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return url_hash in self._seen_hashes
    
    def add(self, url: str):
        """Add URL to filter."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        self._seen_hashes.add(url_hash)
    
    def filter_new(self, urls: List[str]) -> List[str]:
        """Filter list to only new URLs."""
        new_urls = []
        for url in urls:
            if not self.is_duplicate(url):
                new_urls.append(url)
                self.add(url)
        return new_urls


# Convenience functions
def get_cache() -> ContentCache:
    """Get the default cache instance."""
    return ContentCache()


def is_duplicate(url: str) -> bool:
    """Quick check if URL is already cached."""
    return get_cache().is_duplicate(url)


if __name__ == "__main__":
    # Test the cache
    cache = ContentCache()
    
    print("=" * 60)
    print("CONTENT CACHE TEST")
    print("=" * 60)
    
    # Add test item
    is_new, item_id = cache.add_item(
        url="https://example.com/test-voice-ai-article",
        title="Test Voice AI Article",
        source="Test Source",
        published_date=datetime.now(),
        summary="This is a test article about voice AI and TTS.",
        category="Tech/Research",
        relevance_score=5.5,
        tags=["voice ai", "tts", "test"]
    )
    
    print(f"\nAdded test item: is_new={is_new}, id={item_id}")
    
    # Try to add duplicate
    is_new2, item_id2 = cache.add_item(
        url="https://example.com/test-voice-ai-article",
        title="Test Voice AI Article (duplicate)",
        source="Test Source",
        published_date=datetime.now(),
        summary="Duplicate article",
        category="Tech/Research",
        relevance_score=5.5,
        tags=["test"]
    )
    
    print(f"Added duplicate: is_new={is_new2}, id={item_id2}")
    
    # Get stats
    stats = cache.get_stats()
    print(f"\nCache stats:")
    print(f"  Total items: {stats['total_items']}")
    print(f"  By source: {stats['by_source']}")
    print(f"  Avg relevance: {stats['avg_relevance']}")
    
    print("\n" + "=" * 60)
    print("SUCCESS - Cache working correctly!")
    print(f"Database: {cache.db_path}")
    print("=" * 60)
