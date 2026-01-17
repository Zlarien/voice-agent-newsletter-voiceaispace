"""
Voice AI Content Curator
Filters and processes data from multiple sources based on Voice AI relevance.
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class ContentCategory(Enum):
    """Categories for curated content."""
    BUSINESS = "Business/Funding"
    TECH = "Tech/Research"
    TOOLS = "Tools"
    UNCATEGORIZED = "Uncategorized"


@dataclass
class ContentItem:
    """Represents a single piece of content."""
    title: str
    url: str
    source: str
    published_date: datetime
    summary: str = ""
    category: ContentCategory = ContentCategory.UNCATEGORIZED
    relevance_score: float = 0.0
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "published_date": self.published_date.isoformat(),
            "summary": self.summary,
            "category": self.category.value,
            "relevance_score": self.relevance_score,
            "tags": self.tags,
        }


class VoiceAICurator:
    """Curates content related to Voice AI with intelligent filtering."""
    
    # Voice AI related keywords (weighted by importance)
    VOICE_AI_KEYWORDS = {
        # Core Voice AI terms (high weight)
        "voice ai": 3.0,
        "voice agent": 3.0,
        "voice assistant": 2.5,
        "conversational ai": 2.5,
        "speech synthesis": 2.5,
        "text-to-speech": 2.5,
        "tts": 2.0,
        "speech-to-text": 2.5,
        "stt": 2.0,
        "asr": 2.0,
        "automatic speech recognition": 2.5,
        
        # Technology terms (medium weight)
        "deepgram": 2.0,
        "cartesia": 2.0,
        "elevenlabs": 2.0,
        "whisper": 1.8,
        "wav2vec": 1.8,
        "tacotron": 1.8,
        "vits": 1.8,
        "bark": 1.8,
        "xtts": 2.0,
        
        # Architecture terms (medium weight)
        "latency": 1.5,
        "streaming": 1.5,
        "real-time": 1.5,
        "webrtc": 1.8,
        "voice pipeline": 2.0,
        "audio processing": 1.5,
        
        # Related AI terms (low weight)
        "llm": 1.0,
        "multimodal": 1.2,
        "transformer": 0.8,
        "diffusion": 1.0,
        "neural": 0.8,
        
        # Framework/Tools (medium weight)
        "pipecat": 2.5,
        "daily.co": 2.0,
        "twilio": 1.5,
        "vonage": 1.5,
    }
    
    # Noise keywords to filter out (negative scoring)
    NOISE_KEYWORDS = {
        "cryptocurrency": -2.0,
        "blockchain": -2.0,
        "nft": -2.0,
        "gaming": -1.0,
        "metaverse": -1.0,
    }
    
    # Business/funding indicators
    BUSINESS_KEYWORDS = [
        "funding", "raised", "series", "investment", "valuation",
        "startup", "venture", "acquisition", "ipo", "round"
    ]
    
    # Research indicators
    RESEARCH_KEYWORDS = [
        "paper", "research", "arxiv", "study", "analysis",
        "benchmark", "dataset", "model", "architecture", "performance"
    ]
    
    # Tools indicators
    TOOLS_KEYWORDS = [
        "open source", "github", "release", "api", "sdk",
        "library", "framework", "tool", "platform", "demo"
    ]
    
    def __init__(self, min_relevance_score: float = 2.0):
        """
        Initialize the curator.
        
        Args:
            min_relevance_score: Minimum relevance score to include content
        """
        self.min_relevance_score = min_relevance_score
    
    def calculate_relevance_score(self, text: str) -> float:
        """
        Calculate relevance score based on keyword matching.
        
        Args:
            text: Text to analyze (title + summary)
            
        Returns:
            Relevance score (higher is more relevant)
        """
        text_lower = text.lower()
        score = 0.0
        
        # Add points for Voice AI keywords
        for keyword, weight in self.VOICE_AI_KEYWORDS.items():
            if keyword in text_lower:
                score += weight
        
        # Subtract points for noise keywords
        for keyword, weight in self.NOISE_KEYWORDS.items():
            if keyword in text_lower:
                score += weight  # weight is negative
        
        return score
    
    def categorize_content(self, item: ContentItem) -> ContentCategory:
        """
        Categorize content based on keywords.
        
        Args:
            item: Content item to categorize
            
        Returns:
            Content category
        """
        text_lower = (item.title + " " + item.summary).lower()
        
        business_count = sum(1 for kw in self.BUSINESS_KEYWORDS if kw in text_lower)
        research_count = sum(1 for kw in self.RESEARCH_KEYWORDS if kw in text_lower)
        tools_count = sum(1 for kw in self.TOOLS_KEYWORDS if kw in text_lower)
        
        # Determine category based on highest count
        max_count = max(business_count, research_count, tools_count)
        
        if max_count == 0:
            return ContentCategory.UNCATEGORIZED
        elif business_count == max_count:
            return ContentCategory.BUSINESS
        elif research_count == max_count:
            return ContentCategory.TECH
        else:
            return ContentCategory.TOOLS
    
    def extract_tags(self, text: str) -> List[str]:
        """
        Extract relevant tags from text.
        
        Args:
            text: Text to extract tags from
            
        Returns:
            List of relevant tags
        """
        text_lower = text.lower()
        tags = []
        
        for keyword in self.VOICE_AI_KEYWORDS.keys():
            if keyword in text_lower and len(keyword) > 3:  # Only meaningful keywords
                tags.append(keyword)
        
        return list(set(tags))[:5]  # Return up to 5 unique tags
    
    def filter_by_date(
        self,
        items: List[ContentItem],
        days: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[ContentItem]:
        """
        Filter items by date range.
        
        Args:
            items: List of content items
            days: Filter to last N days (if provided)
            start_date: Start date (if provided)
            end_date: End date (if provided)
            
        Returns:
            Filtered list of items
        """
        if days:
            cutoff_date = datetime.now() - timedelta(days=days)
            return [item for item in items if item.published_date >= cutoff_date]
        
        if start_date and end_date:
            return [
                item for item in items
                if start_date <= item.published_date <= end_date
            ]
        
        if start_date:
            return [item for item in items if item.published_date >= start_date]
        
        if end_date:
            return [item for item in items if item.published_date <= end_date]
        
        return items
    
    def curate(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Curate a list of content items.
        
        Args:
            items: Raw list of content items
            
        Returns:
            Curated and enriched list of items
        """
        curated_items = []
        
        for item in items:
            # Calculate relevance
            text = f"{item.title} {item.summary}"
            item.relevance_score = self.calculate_relevance_score(text)
            
            # Skip if not relevant enough
            if item.relevance_score < self.min_relevance_score:
                continue
            
            # Categorize
            item.category = self.categorize_content(item)
            
            # Extract tags
            item.tags = self.extract_tags(text)
            
            curated_items.append(item)
        
        # Sort by relevance score (highest first)
        curated_items.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return curated_items
    
    def generate_summary(self, items: List[ContentItem]) -> Dict[str, Any]:
        """
        Generate a summary of curated content.
        
        Args:
            items: List of curated items
            
        Returns:
            Summary dictionary with statistics
        """
        by_category = {cat: [] for cat in ContentCategory}
        
        for item in items:
            by_category[item.category].append(item)
        
        return {
            "total_items": len(items),
            "by_category": {
                cat.value: len(items_list)
                for cat, items_list in by_category.items()
                if len(items_list) > 0
            },
            "date_range": {
                "earliest": min(item.published_date for item in items).isoformat() if items else None,
                "latest": max(item.published_date for item in items).isoformat() if items else None,
            },
            "top_tags": self._get_top_tags(items, top_n=10),
            "avg_relevance": sum(item.relevance_score for item in items) / len(items) if items else 0,
        }
    
    def _get_top_tags(self, items: List[ContentItem], top_n: int = 10) -> List[Dict[str, Any]]:
        """Get most common tags across all items."""
        tag_counts = {}
        for item in items:
            for tag in item.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        return [{"tag": tag, "count": count} for tag, count in sorted_tags[:top_n]]


def export_to_json(items: List[ContentItem], filepath: str):
    """Export curated items to JSON file."""
    import json
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(
            [item.to_dict() for item in items],
            f,
            indent=2,
            ensure_ascii=False
        )


def export_to_csv(items: List[ContentItem], filepath: str):
    """Export curated items to CSV file."""
    import csv
    
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        if not items:
            return
        
        writer = csv.DictWriter(f, fieldnames=[
            "title", "url", "source", "published_date", "category",
            "relevance_score", "tags", "summary"
        ])
        writer.writeheader()
        
        for item in items:
            row = item.to_dict().copy()  # Create a copy to avoid modifying original
            row["tags"] = ", ".join(row["tags"])
            writer.writerow(row)
