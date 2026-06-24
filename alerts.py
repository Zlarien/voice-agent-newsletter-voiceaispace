"""
Voice AI Alerts & Trend Detection System

Features:
- Breaking news detection (funding > $10M, acquisitions, major releases)
- Trend detection (week-over-week comparison)
- Alert notifications (console, file, webhook)
- Company tracking for competitive intelligence
"""

import os
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


# ============================================================
# ALERT TYPES & THRESHOLDS
# ============================================================

class AlertPriority(Enum):
    """Alert priority levels."""
    CRITICAL = "critical"   # Major acquisitions, >$100M funding
    HIGH = "high"           # >$10M funding, major product launches
    MEDIUM = "medium"       # Notable releases, partnerships
    LOW = "low"             # Minor updates, incremental news


class AlertType(Enum):
    """Types of alerts."""
    FUNDING = "funding"
    ACQUISITION = "acquisition"
    PRODUCT_LAUNCH = "product_launch"
    PARTNERSHIP = "partnership"
    OPEN_SOURCE = "open_source"
    BREAKING_BENCHMARK = "breaking_benchmark"
    COMPANY_WATCH = "company_watch"
    TREND_SPIKE = "trend_spike"


@dataclass
class Alert:
    """Represents a single alert."""
    type: AlertType
    priority: AlertPriority
    title: str
    description: str
    source_url: str
    timestamp: datetime = field(default_factory=datetime.now)
    company: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "type": self.type.value,
            "priority": self.priority.value,
            "title": self.title,
            "description": self.description,
            "source_url": self.source_url,
            "timestamp": self.timestamp.isoformat(),
            "company": self.company,
            "metrics": self.metrics
        }
    
    def to_markdown(self) -> str:
        """Format alert as markdown."""
        emoji = {
            AlertPriority.CRITICAL: "🚨",
            AlertPriority.HIGH: "⚠️",
            AlertPriority.MEDIUM: "📢",
            AlertPriority.LOW: "ℹ️"
        }
        return f"""
{emoji[self.priority]} **[{self.priority.value.upper()}] {self.title}**

- **Type**: {self.type.value}
- **Company**: {self.company or 'N/A'}
- **Source**: {self.source_url}
- **Time**: {self.timestamp.strftime('%Y-%m-%d %H:%M')}

{self.description}

{f"**Metrics**: {self.metrics}" if self.metrics else ""}
"""


# ============================================================
# ALERT THRESHOLDS
# ============================================================

THRESHOLDS = {
    "funding": {
        "critical": 100_000_000,  # $100M+
        "high": 10_000_000,       # $10M+
        "medium": 1_000_000,      # $1M+
    },
    "latency": {
        "breaking": 50,   # <50ms is breaking
        "notable": 100,   # <100ms is notable
    },
    "trend_spike": {
        "critical": 500,  # 500% increase
        "high": 200,      # 200% increase
        "medium": 100,    # 100% increase
    }
}


# Companies to watch closely
WATCHLIST_COMPANIES = [
    # STT Leaders
    "deepgram", "assemblyai", "speechmatics", "gladia", "soniox", "rev.ai",
    
    # TTS Leaders
    "elevenlabs", "cartesia", "playht", "play.ht", "resemble", "neets", "rime",
    
    # Voice Agent Platforms
    "retell", "vapi", "bland", "voiceflow", "hume", "hamming",
    "bolna", "ringg", "sarvam", "smallest", "sindarin", "parloa",
    
    # Open Source / Frameworks
    "pipecat", "livekit", "vocode", "coqui", "tortoise", "bark",
    
    # Infrastructure
    "daily", "agora", "twilio", "vonage", "signalwire", "telnyx", "100ms",
    
    # Big Tech Voice
    "openai", "anthropic", "google", "microsoft", "amazon", "nvidia", "meta", "apple",
    "alibaba", "baidu",
    
    # Hardware / Edge
    "soundhound", "cerence", "nuance",
]


# ============================================================
# ALERT DETECTOR
# ============================================================

class AlertDetector:
    """Detects breaking news and generates alerts from content items."""
    
    def __init__(self, watchlist: List[str] = None):
        """
        Initialize detector.
        
        Args:
            watchlist: Companies to track closely
        """
        self.watchlist = [c.lower() for c in (watchlist or WATCHLIST_COMPANIES)]
        self.alerts: List[Alert] = []
    
    def detect_alerts(self, items: List[Any]) -> List[Alert]:
        """
        Analyze content items and generate alerts.
        
        Args:
            items: List of ContentItem objects
            
        Returns:
            List of Alert objects
        """
        self.alerts = []
        
        for item in items:
            # Check for funding news
            funding_alert = self._check_funding(item)
            if funding_alert:
                self.alerts.append(funding_alert)
            
            # Check for acquisitions
            acquisition_alert = self._check_acquisition(item)
            if acquisition_alert:
                self.alerts.append(acquisition_alert)
            
            # Check for product launches
            launch_alert = self._check_product_launch(item)
            if launch_alert:
                self.alerts.append(launch_alert)
            
            # Check for breaking benchmarks
            benchmark_alert = self._check_benchmark(item)
            if benchmark_alert:
                self.alerts.append(benchmark_alert)
            
            # Check for watchlist companies
            company_alert = self._check_watchlist(item)
            if company_alert:
                self.alerts.append(company_alert)
        
        # Sort by priority
        priority_order = {
            AlertPriority.CRITICAL: 0,
            AlertPriority.HIGH: 1,
            AlertPriority.MEDIUM: 2,
            AlertPriority.LOW: 3
        }
        self.alerts.sort(key=lambda a: priority_order[a.priority])
        
        return self.alerts
    
    def _check_funding(self, item) -> Optional[Alert]:
        """Check for funding news."""
        text = f"{item.title} {item.summary}".lower()
        
        # Look for funding patterns
        patterns = [
            r'\$(\d+(?:\.\d+)?)\s*(million|m|billion|b)\s*(?:series|round|funding|raised|investment)',
            r'raises?\s*\$(\d+(?:\.\d+)?)\s*(million|m|billion|b)',
            r'secures?\s*\$(\d+(?:\.\d+)?)\s*(million|m|billion|b)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1)
                unit = match.group(2).lower()
                
                # Convert to number
                amount = float(amount_str)
                if unit in ['billion', 'b']:
                    amount *= 1_000_000_000
                elif unit in ['million', 'm']:
                    amount *= 1_000_000
                
                # Determine priority
                if amount >= THRESHOLDS["funding"]["critical"]:
                    priority = AlertPriority.CRITICAL
                elif amount >= THRESHOLDS["funding"]["high"]:
                    priority = AlertPriority.HIGH
                elif amount >= THRESHOLDS["funding"]["medium"]:
                    priority = AlertPriority.MEDIUM
                else:
                    return None  # Below threshold
                
                # Find company name
                company = self._extract_company(text)
                
                return Alert(
                    type=AlertType.FUNDING,
                    priority=priority,
                    title=f"Funding Alert: {company or 'Voice AI Company'} raises ${amount/1_000_000:.0f}M",
                    description=item.summary[:300] if item.summary else item.title,
                    source_url=item.url,
                    company=company,
                    metrics={"funding_amount": amount}
                )
        
        return None
    
    def _check_acquisition(self, item) -> Optional[Alert]:
        """Check for acquisition news."""
        text = f"{item.title} {item.summary}".lower()
        
        acquisition_keywords = [
            "acquires", "acquired", "acquisition", "buys", "bought",
            "purchase", "purchased", "merger", "merging", "acqui-hire"
        ]
        
        if any(kw in text for kw in acquisition_keywords):
            company = self._extract_company(text)
            
            return Alert(
                type=AlertType.ACQUISITION,
                priority=AlertPriority.CRITICAL,
                title=f"Acquisition Alert: {company or 'Voice AI Company'}",
                description=item.summary[:300] if item.summary else item.title,
                source_url=item.url,
                company=company
            )
        
        return None
    
    def _check_product_launch(self, item) -> Optional[Alert]:
        """Check for major product launches."""
        text = f"{item.title} {item.summary}".lower()
        
        launch_keywords = [
            "launches", "launched", "announces", "announced", "introduces",
            "releases", "released", "unveils", "unveiled", "debuts"
        ]
        
        major_indicators = [
            "v2", "v3", "2.0", "3.0", "major", "new model", "breakthrough",
            "sota", "state-of-the-art", "fastest", "best", "first"
        ]
        
        if any(kw in text for kw in launch_keywords):
            is_major = any(ind in text for ind in major_indicators)
            company = self._extract_company(text)
            
            if is_major or (company and company.lower() in self.watchlist):
                return Alert(
                    type=AlertType.PRODUCT_LAUNCH,
                    priority=AlertPriority.HIGH if is_major else AlertPriority.MEDIUM,
                    title=f"Product Launch: {company or 'Voice AI Company'}",
                    description=item.summary[:300] if item.summary else item.title,
                    source_url=item.url,
                    company=company
                )
        
        return None
    
    def _check_benchmark(self, item) -> Optional[Alert]:
        """Check for breaking benchmark results."""
        text = f"{item.title} {item.summary}".lower()
        
        # Look for latency numbers
        latency_pattern = r'(\d+)\s*(?:ms|milliseconds?)'
        match = re.search(latency_pattern, text)
        
        if match:
            latency = int(match.group(1))
            
            if latency <= THRESHOLDS["latency"]["breaking"]:
                company = self._extract_company(text)
                
                return Alert(
                    type=AlertType.BREAKING_BENCHMARK,
                    priority=AlertPriority.HIGH,
                    title=f"Benchmark Alert: {latency}ms latency achieved",
                    description=item.summary[:300] if item.summary else item.title,
                    source_url=item.url,
                    company=company,
                    metrics={"latency_ms": latency}
                )
        
        return None
    
    def _check_watchlist(self, item) -> Optional[Alert]:
        """Check if item mentions watchlist company."""
        text = f"{item.title} {item.summary}".lower()
        
        for company in self.watchlist:
            if company in text:
                # Only alert if not already captured by other alerts
                # and if it seems newsworthy
                newsworthy_indicators = [
                    "announces", "launches", "releases", "partners",
                    "raises", "acquires", "introduces", "unveils"
                ]
                
                if any(ind in text for ind in newsworthy_indicators):
                    return Alert(
                        type=AlertType.COMPANY_WATCH,
                        priority=AlertPriority.MEDIUM,
                        title=f"Watchlist: {company.title()} in the news",
                        description=item.summary[:300] if item.summary else item.title,
                        source_url=item.url,
                        company=company
                    )
        
        return None
    
    def _extract_company(self, text: str) -> Optional[str]:
        """Try to extract company name from text."""
        text_lower = text.lower()
        
        for company in self.watchlist:
            if company in text_lower:
                return company.title()
        
        return None
    
    def get_critical_alerts(self) -> List[Alert]:
        """Get only critical priority alerts."""
        return [a for a in self.alerts if a.priority == AlertPriority.CRITICAL]
    
    def get_high_alerts(self) -> List[Alert]:
        """Get critical and high priority alerts."""
        return [a for a in self.alerts if a.priority in [AlertPriority.CRITICAL, AlertPriority.HIGH]]


# ============================================================
# TREND DETECTOR
# ============================================================

@dataclass
class TrendData:
    """Trend data for a topic/company."""
    name: str
    current_count: int
    previous_count: int
    change_percent: float
    is_trending_up: bool
    examples: List[str] = field(default_factory=list)


class TrendDetector:
    """Detects trending topics by comparing current vs previous period."""
    
    def __init__(self, history_path: str = "data/trend_history.json"):
        """
        Initialize trend detector.
        
        Args:
            history_path: Path to store historical trend data
        """
        self.history_path = Path(history_path)
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.history = self._load_history()
    
    def _load_history(self) -> Dict:
        """Load historical data."""
        if self.history_path.exists():
            with open(self.history_path, 'r') as f:
                return json.load(f)
        return {"weeks": {}}
    
    def _save_history(self):
        """Save historical data."""
        with open(self.history_path, 'w') as f:
            json.dump(self.history, f, indent=2)
    
    def record_week(self, items: List[Any], week_key: str = None):
        """
        Record this week's data for trend comparison.
        
        Args:
            items: List of ContentItem objects
            week_key: Optional custom week identifier
        """
        if week_key is None:
            week_key = datetime.now().strftime("%Y-W%W")
        
        # Count mentions per topic/company
        topic_counts = {}
        
        for item in items:
            text = f"{item.title} {item.summary}".lower()
            
            # Count company mentions
            for company in WATCHLIST_COMPANIES:
                if company in text:
                    topic_counts[company] = topic_counts.get(company, 0) + 1
            
            # Count category mentions (from tags)
            if hasattr(item, 'tags') and item.tags:
                for tag in item.tags:
                    tag_lower = tag.lower()
                    topic_counts[tag_lower] = topic_counts.get(tag_lower, 0) + 1
        
        # Store
        self.history["weeks"][week_key] = {
            "timestamp": datetime.now().isoformat(),
            "item_count": len(items),
            "topic_counts": topic_counts
        }
        
        self._save_history()
    
    def detect_trends(self, current_items: List[Any], lookback_weeks: int = 1) -> List[TrendData]:
        """
        Detect trending topics by comparing with previous periods.
        
        Args:
            current_items: Current week's content items
            lookback_weeks: How many weeks back to compare
            
        Returns:
            List of TrendData objects sorted by change
        """
        # Get current week data
        current_key = datetime.now().strftime("%Y-W%W")
        
        # Count current topics
        current_counts = {}
        for item in current_items:
            text = f"{item.title} {getattr(item, 'summary', '')}".lower()
            
            for company in WATCHLIST_COMPANIES:
                if company in text:
                    if company not in current_counts:
                        current_counts[company] = {"count": 0, "examples": []}
                    current_counts[company]["count"] += 1
                    if len(current_counts[company]["examples"]) < 3:
                        current_counts[company]["examples"].append(item.title[:50])
        
        # Get previous week data
        sorted_weeks = sorted(self.history.get("weeks", {}).keys(), reverse=True)
        previous_counts = {}
        
        if len(sorted_weeks) > 0:
            # Skip current week if already recorded
            weeks_to_check = [w for w in sorted_weeks if w != current_key][:lookback_weeks]
            
            for week in weeks_to_check:
                week_data = self.history["weeks"].get(week, {})
                topic_counts = week_data.get("topic_counts", {})
                
                for topic, count in topic_counts.items():
                    previous_counts[topic] = previous_counts.get(topic, 0) + count
            
            # Average over lookback period
            if weeks_to_check:
                for topic in previous_counts:
                    previous_counts[topic] /= len(weeks_to_check)
        
        # Calculate trends
        trends = []
        all_topics = set(current_counts.keys()) | set(previous_counts.keys())
        
        for topic in all_topics:
            current = current_counts.get(topic, {}).get("count", 0)
            previous = previous_counts.get(topic, 0)
            
            if previous > 0:
                change = ((current - previous) / previous) * 100
            elif current > 0:
                change = 100.0  # New topic
            else:
                change = 0
            
            if abs(change) > 20 or current >= 3:  # Only significant trends
                trends.append(TrendData(
                    name=topic,
                    current_count=current,
                    previous_count=int(previous),
                    change_percent=change,
                    is_trending_up=change > 0,
                    examples=current_counts.get(topic, {}).get("examples", [])
                ))
        
        # Sort by absolute change
        trends.sort(key=lambda t: abs(t.change_percent), reverse=True)
        
        return trends
    
    def generate_trend_alerts(self, trends: List[TrendData]) -> List[Alert]:
        """
        Generate alerts from significant trends.
        
        Args:
            trends: List of TrendData objects
            
        Returns:
            List of Alert objects for significant trends
        """
        alerts = []
        
        for trend in trends:
            if trend.change_percent >= THRESHOLDS["trend_spike"]["critical"]:
                priority = AlertPriority.CRITICAL
            elif trend.change_percent >= THRESHOLDS["trend_spike"]["high"]:
                priority = AlertPriority.HIGH
            elif trend.change_percent >= THRESHOLDS["trend_spike"]["medium"]:
                priority = AlertPriority.MEDIUM
            else:
                continue  # Below threshold
            
            alerts.append(Alert(
                type=AlertType.TREND_SPIKE,
                priority=priority,
                title=f"Trending: {trend.name.title()} (+{trend.change_percent:.0f}%)",
                description=f"Mentions increased from {trend.previous_count} to {trend.current_count}. Examples: {', '.join(trend.examples[:2])}",
                source_url="",
                company=trend.name if trend.name.lower() in [c.lower() for c in WATCHLIST_COMPANIES] else None,
                metrics={
                    "current_count": trend.current_count,
                    "previous_count": trend.previous_count,
                    "change_percent": trend.change_percent
                }
            ))
        
        return alerts


# ============================================================
# ALERT NOTIFICATION
# ============================================================

class AlertNotifier:
    """Send alert notifications through various channels."""
    
    def __init__(self):
        """Initialize notifier with configured channels."""
        self.channels: List[Callable[[Alert], None]] = []
        
        # Always add console output
        self.channels.append(self._notify_console)
        
        # Add file logging
        self.channels.append(self._notify_file)
        
        # Add webhook if configured
        webhook_url = os.getenv("ALERT_WEBHOOK_URL")
        if webhook_url:
            self.channels.append(lambda a: self._notify_webhook(a, webhook_url))
    
    def notify(self, alerts: List[Alert], min_priority: AlertPriority = AlertPriority.MEDIUM):
        """
        Send notifications for alerts.
        
        Args:
            alerts: List of alerts to notify
            min_priority: Minimum priority to notify
        """
        priority_order = {
            AlertPriority.CRITICAL: 0,
            AlertPriority.HIGH: 1,
            AlertPriority.MEDIUM: 2,
            AlertPriority.LOW: 3
        }
        min_order = priority_order[min_priority]
        
        for alert in alerts:
            if priority_order[alert.priority] <= min_order:
                for channel in self.channels:
                    try:
                        channel(alert)
                    except Exception as e:
                        print(f"Error sending notification: {e}")
    
    def _notify_console(self, alert: Alert):
        """Print alert to console."""
        emoji = {
            AlertPriority.CRITICAL: "🚨🚨🚨",
            AlertPriority.HIGH: "⚠️⚠️",
            AlertPriority.MEDIUM: "📢",
            AlertPriority.LOW: "ℹ️"
        }
        print(f"\n{emoji[alert.priority]} {alert.title}")
        print(f"   {alert.description[:100]}...")
        print(f"   Source: {alert.source_url}")
    
    def _notify_file(self, alert: Alert):
        """Log alert to file."""
        log_path = Path("data/alerts.log")
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n[{alert.timestamp.isoformat()}] [{alert.priority.value.upper()}] {alert.title}\n")
            f.write(f"  {alert.description[:200]}\n")
            f.write(f"  URL: {alert.source_url}\n")
    
    def _notify_webhook(self, alert: Alert, webhook_url: str):
        """Send alert to webhook (Slack, Discord, etc.)."""
        try:
            import httpx
            
            payload = {
                "text": f"*[{alert.priority.value.upper()}]* {alert.title}",
                "attachments": [
                    {
                        "text": alert.description,
                        "footer": alert.source_url
                    }
                ]
            }
            
            with httpx.Client(timeout=10) as client:
                client.post(webhook_url, json=payload)
        except ImportError:
            pass  # httpx not available
        except Exception as e:
            print(f"Webhook error: {e}")


# ============================================================
# CLI
# ============================================================

def main():
    """CLI for testing alerts and trends."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Voice AI Alerts & Trends")
    parser.add_argument("--test", action="store_true", help="Run with test data")
    parser.add_argument("--show-watchlist", action="store_true", help="Show watchlist companies")
    
    args = parser.parse_args()
    
    if args.show_watchlist:
        print("📋 Watchlist Companies:")
        for i, company in enumerate(WATCHLIST_COMPANIES, 1):
            print(f"  {i}. {company}")
        return
    
    if args.test:
        print("🧪 Running alert detection test...\n")
        
        # Create test items
        from dataclasses import dataclass as dc
        
        @dc
        class TestItem:
            title: str
            summary: str
            url: str
        
        test_items = [
            TestItem(
                title="Deepgram Raises $130M Series C at $1.3B Valuation",
                summary="Voice AI startup Deepgram announced a massive funding round led by top VCs.",
                url="https://example.com/deepgram-funding"
            ),
            TestItem(
                title="ElevenLabs Acquires Voice Startup",
                summary="ElevenLabs has acquired a small voice synthesis startup to expand capabilities.",
                url="https://example.com/elevenlabs-acquisition"
            ),
            TestItem(
                title="Cartesia Sonic-3 Achieves 45ms Latency",
                summary="New TTS model breaks latency records with sub-50ms response time.",
                url="https://example.com/cartesia-sonic"
            ),
            TestItem(
                title="OpenAI Launches Voice Mode 2.0",
                summary="ChatGPT voice mode gets major upgrade with emotional understanding.",
                url="https://example.com/openai-voice"
            ),
        ]
        
        # Run detection
        detector = AlertDetector()
        alerts = detector.detect_alerts(test_items)
        
        print(f"Found {len(alerts)} alerts:\n")
        
        notifier = AlertNotifier()
        notifier.notify(alerts, AlertPriority.LOW)
        
        # Test trend detection
        print("\n\n📊 Testing Trend Detection...")
        trend_detector = TrendDetector()
        trend_detector.record_week(test_items)
        trends = trend_detector.detect_trends(test_items)
        
        print(f"Found {len(trends)} significant trends:")
        for trend in trends[:5]:
            direction = "📈" if trend.is_trending_up else "📉"
            print(f"  {direction} {trend.name}: {trend.change_percent:+.0f}% ({trend.previous_count} → {trend.current_count})")
    
    else:
        print("Use --test to run with sample data, or --show-watchlist to see tracked companies")


if __name__ == "__main__":
    main()
