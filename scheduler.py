"""
Voice AI Newsletter Scheduler

Automated scheduling system for:
- Daily content collection
- Weekly newsletter generation
- Alert notifications

Can be run via:
1. Cron job: `0 8 * * 1 python scheduler.py --weekly`
2. Windows Task Scheduler
3. Built-in daemon mode: `python scheduler.py --daemon`
"""

import os
import sys
import time
import argparse
import schedule
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import json

from dotenv import load_dotenv

load_dotenv()

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))


def run_daily_collection(days: int = 1, min_score: float = 2.0):
    """
    Run daily content collection and store in cache.
    
    Args:
        days: Number of days to look back
        min_score: Minimum relevance score
    """
    print(f"\n{'='*60}")
    print(f"📡 Daily Collection - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    
    try:
        from content_cache import ContentCache
        from curator import VoiceAICurator, ContentItem
        
        # Import sources (without Streamlit)
        import feedparser
        import requests
        
        cache = ContentCache()
        curator = VoiceAICurator(min_relevance_score=min_score)
        
        # Collect from sources
        items = []
        
        # RSS Feeds
        rss_feeds = {
            "VentureBeat AI": "https://venturebeat.com/category/ai/feed/",
            "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
        }
        
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for feed_name, feed_url in rss_feeds.items():
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:20]:
                    try:
                        if hasattr(entry, 'published_parsed') and entry.published_parsed:
                            pub_date = datetime(*entry.published_parsed[:6])
                        else:
                            pub_date = datetime.now()
                        
                        if pub_date >= cutoff_date:
                            items.append(ContentItem(
                                title=entry.title,
                                url=entry.link,
                                source=feed_name,
                                published_date=pub_date,
                                summary=getattr(entry, 'summary', '')[:300]
                            ))
                    except Exception:
                        continue
            except Exception as e:
                print(f"  ⚠️ Error fetching {feed_name}: {e}")
        
        print(f"  📰 Collected {len(items)} raw items")
        
        # Curate
        curated = curator.curate(items)
        print(f"  🎯 Curated to {len(curated)} relevant items")
        
        # Store in cache
        added = 0
        for item in curated:
            if cache.add_item(item):
                added += 1
        
        print(f"  💾 Added {added} new items to cache ({len(curated) - added} duplicates skipped)")
        
        # Check for alerts
        try:
            from alerts import AlertDetector, AlertNotifier, AlertPriority
            
            detector = AlertDetector()
            alerts = detector.detect_alerts(curated)
            
            high_priority = [a for a in alerts if a.priority in [AlertPriority.CRITICAL, AlertPriority.HIGH]]
            
            if high_priority:
                print(f"\n  🚨 {len(high_priority)} HIGH PRIORITY ALERTS:")
                notifier = AlertNotifier()
                notifier.notify(high_priority, AlertPriority.HIGH)
        except ImportError:
            pass
        
        print(f"\n✅ Daily collection complete")
        return True
        
    except Exception as e:
        print(f"❌ Error in daily collection: {e}")
        return False


def run_weekly_newsletter(provider: str = "gemini", output_dir: str = "data"):
    """
    Generate weekly newsletter from cached content.
    
    Args:
        provider: LLM provider (gemini, anthropic, openai)
        output_dir: Directory to save newsletter
    """
    print(f"\n{'='*60}")
    print(f"📝 Weekly Newsletter Generation - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    
    try:
        from content_cache import ContentCache
        from generator import NewsletterGenerator, GenerationConfig, OutputFormat
        
        cache = ContentCache()
        
        # Get items from last 7 days
        items = cache.get_items(days=7, min_relevance=2.5)
        
        if not items:
            print("  ⚠️ No items found in cache. Running collection first...")
            run_daily_collection(days=7)
            items = cache.get_items(days=7, min_relevance=2.5)
        
        if not items:
            print("  ❌ Still no items found. Cannot generate newsletter.")
            return False
        
        print(f"  📊 Found {len(items)} items from last 7 days")
        
        # Initialize generator
        generator = NewsletterGenerator(llm_provider=provider)
        
        # Generate newsletter
        print(f"  🤖 Generating newsletter with {provider}...")
        newsletter = generator.generate_newsletter(items, length="medium")
        
        # Save with timestamp
        timestamp = datetime.now().strftime("%Y%m%d")
        week_num = datetime.now().strftime("%W")
        
        # Save as latest
        latest_path = Path(output_dir) / "latest_issue.md"
        generator.save_content(newsletter, str(latest_path))
        print(f"  💾 Saved to {latest_path}")
        
        # Save archive copy
        archive_path = Path(output_dir) / f"newsletter_{timestamp}_W{week_num}.md"
        generator.save_content(newsletter, str(archive_path))
        print(f"  📁 Archived to {archive_path}")
        
        # Also generate tweet thread
        print("  🐦 Generating tweet thread...")
        config = GenerationConfig(format=OutputFormat.TWEET_THREAD)
        tweet_thread = generator.generate(items, config)
        
        tweet_path = Path(output_dir) / f"tweets_{timestamp}.md"
        generator.save_content(tweet_thread, str(tweet_path))
        print(f"  💾 Saved tweets to {tweet_path}")
        
        # Mark items as used
        for item in items:
            cache.mark_item_used(item.url)
        
        print(f"\n✅ Weekly newsletter complete")
        return True
        
    except Exception as e:
        print(f"❌ Error generating newsletter: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_trend_analysis():
    """Run trend analysis and store results."""
    print(f"\n{'='*60}")
    print(f"📈 Trend Analysis - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    
    try:
        from content_cache import ContentCache
        from alerts import TrendDetector
        
        cache = ContentCache()
        trend_detector = TrendDetector()
        
        # Get this week's items
        items = cache.get_items(days=7)
        
        if not items:
            print("  ⚠️ No items found for trend analysis")
            return False
        
        # Record and analyze
        trend_detector.record_week(items)
        trends = trend_detector.detect_trends(items)
        
        print(f"\n  📊 Top Trends:")
        for trend in trends[:10]:
            direction = "📈" if trend.is_trending_up else "📉"
            print(f"    {direction} {trend.name}: {trend.change_percent:+.0f}%")
        
        print(f"\n✅ Trend analysis complete")
        return True
        
    except Exception as e:
        print(f"❌ Error in trend analysis: {e}")
        return False


def daemon_mode():
    """
    Run as a daemon with scheduled tasks.
    
    Schedule:
    - Daily at 8:00 AM: Content collection
    - Monday at 9:00 AM: Newsletter generation
    - Friday at 5:00 PM: Trend analysis
    """
    print(f"\n{'='*60}")
    print(f"🤖 Voice AI Newsletter Scheduler - Daemon Mode")
    print(f"{'='*60}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"\nScheduled tasks:")
    print(f"  📡 Daily collection: Every day at 08:00")
    print(f"  📝 Newsletter: Every Monday at 09:00")
    print(f"  📈 Trends: Every Friday at 17:00")
    print(f"\nPress Ctrl+C to stop\n")
    
    # Schedule tasks
    schedule.every().day.at("08:00").do(run_daily_collection)
    schedule.every().monday.at("09:00").do(run_weekly_newsletter)
    schedule.every().friday.at("17:00").do(run_trend_analysis)
    
    # Run the scheduler
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Voice AI Newsletter Scheduler",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scheduler.py --daily              # Run daily collection
  python scheduler.py --weekly             # Generate weekly newsletter
  python scheduler.py --trends             # Run trend analysis
  python scheduler.py --daemon             # Start daemon mode
  python scheduler.py --weekly --provider anthropic  # Use Claude
  
Cron examples:
  # Daily collection at 8 AM
  0 8 * * * cd /path/to/newsletter && python scheduler.py --daily
  
  # Weekly newsletter every Monday at 9 AM
  0 9 * * 1 cd /path/to/newsletter && python scheduler.py --weekly
"""
    )
    
    parser.add_argument("--daily", action="store_true", help="Run daily collection")
    parser.add_argument("--weekly", action="store_true", help="Generate weekly newsletter")
    parser.add_argument("--trends", action="store_true", help="Run trend analysis")
    parser.add_argument("--daemon", action="store_true", help="Run in daemon mode")
    parser.add_argument("--provider", default="openai", choices=["gemini", "anthropic", "openai"],
                       help="LLM provider for newsletter generation (default: openai/gpt-4o-mini)")
    parser.add_argument("--days", type=int, default=1, help="Days to look back for daily collection")
    parser.add_argument("--min-score", type=float, default=2.0, help="Minimum relevance score")
    
    args = parser.parse_args()
    
    if args.daemon:
        try:
            daemon_mode()
        except KeyboardInterrupt:
            print("\n👋 Scheduler stopped")
    elif args.daily:
        run_daily_collection(days=args.days, min_score=args.min_score)
    elif args.weekly:
        run_weekly_newsletter(provider=args.provider)
    elif args.trends:
        run_trend_analysis()
    else:
        parser.print_help()
        print("\n💡 Quick start: python scheduler.py --daily")


if __name__ == "__main__":
    main()
