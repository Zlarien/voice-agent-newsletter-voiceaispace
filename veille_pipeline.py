#!/usr/bin/env python3
"""
Voice AI Veille Pipeline - Automated Newsletter Generation

This CLI script automates the entire pipeline:
1. Content collection (RSS, ArXiv, HuggingFace, GitHub, Product Hunt)
2. Manual content injection (for specific news items)
3. Curation (filtering by Voice AI relevance)
4. Alert detection (funding, acquisitions, product launches)
5. Newsletter generation (via LLM)
6. Multi-format export (newsletter, tweets, podcast, audio)
7. Output to data/latest_issue.md (for voice agent)

Usage:
    python veille_pipeline.py --days 7 --output data/latest_issue.md
    python veille_pipeline.py --dry-run  # Preview without generating
    python veille_pipeline.py --provider openai --days 14
    python veille_pipeline.py --format podcast --audio  # Generate audio
    python veille_pipeline.py --inject data/manual_content.json  # Inject manual news
"""

import argparse
import sys
import os
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def setup_logging():
    """Configure logging for CLI output."""
    import logging
    import sys
    
    # Configure UTF-8 for Windows
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except AttributeError:
            pass  # Python < 3.7
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    return logging.getLogger(__name__)


logger = setup_logging()


def load_manual_content(inject_path: str) -> List:
    """
    Load manually curated content from JSON file.
    
    This allows injecting specific news items that may not be captured
    by automated sources (e.g., breaking news, specific date ranges).
    
    Args:
        inject_path: Path to JSON file with manual content
        
    Returns:
        List of ContentItem objects
        
    JSON Format:
    {
        "items": [
            {
                "title": "Deepgram Raises $130M Series C",
                "url": "https://...",
                "source": "TechCrunch",
                "published_date": "2026-01-13",
                "summary": "...",
                "tags": ["funding", "stt", "deepgram"]
            }
        ]
    }
    """
    from curator import ContentItem
    
    logger.info(f"📥 Loading manual content from: {inject_path}")
    
    try:
        with open(inject_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        items = []
        for item_data in data.get("items", []):
            # Parse date
            pub_date_str = item_data.get("published_date", "")
            if pub_date_str:
                try:
                    pub_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00'))
                    if pub_date.tzinfo:
                        pub_date = pub_date.replace(tzinfo=None)
                except (ValueError, TypeError):
                    pub_date = datetime.now()
            else:
                pub_date = datetime.now()
            
            item = ContentItem(
                title=item_data.get("title", ""),
                url=item_data.get("url", ""),
                source=item_data.get("source", "Manual"),
                published_date=pub_date,
                summary=item_data.get("summary", ""),
                tags=item_data.get("tags", [])
            )
            items.append(item)
        
        logger.info(f"  ✓ Loaded {len(items)} manual items")
        return items
        
    except FileNotFoundError:
        logger.error(f"  ✗ File not found: {inject_path}")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"  ✗ Invalid JSON: {e}")
        return []
    except Exception as e:
        logger.error(f"  ✗ Error loading manual content: {e}")
        return []


def collect_content(days_back: int = 7, include_github: bool = True) -> List:
    """
    Collect content from all sources.
    
    Args:
        days_back: Number of days to look back
        include_github: Whether to include GitHub releases
        
    Returns:
        List of ContentItem objects
    """
    # Import here to avoid circular imports and allow CLI help without dependencies
    try:
        import feedparser
        import arxiv
        import requests
    except ImportError as e:
        logger.error(f"Missing dependency: {e}")
        logger.error("Run: pip install feedparser arxiv requests")
        sys.exit(1)
    
    from curator import ContentItem
    
    items = []
    cutoff_date = datetime.now() - timedelta(days=days_back)
    
    # =========================================
    # 1. RSS FEEDS
    # =========================================
    RSS_FEEDS = {
        "VentureBeat AI": "https://venturebeat.com/category/ai/feed/",
        "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "The Verge AI": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
        "Ars Technica AI": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "MIT Technology Review": "https://www.technologyreview.com/feed/",
    }
    
    logger.info("📡 Fetching RSS feeds...")
    for feed_name, feed_url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(feed_url)
            count = 0
            for entry in feed.entries:
                try:
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        pub_date = datetime(*entry.published_parsed[:6])
                    elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                        pub_date = datetime(*entry.updated_parsed[:6])
                    else:
                        pub_date = datetime.now()
                except (TypeError, ValueError):
                    pub_date = datetime.now()
                
                if pub_date < cutoff_date:
                    continue
                
                summary = ""
                if hasattr(entry, 'summary'):
                    summary = entry.summary[:300]
                elif hasattr(entry, 'description'):
                    summary = entry.description[:300]
                
                item = ContentItem(
                    title=entry.title,
                    url=entry.link,
                    source=feed_name,
                    published_date=pub_date,
                    summary=summary
                )
                items.append(item)
                count += 1
            
            logger.info(f"  ✓ {feed_name}: {count} items")
        except Exception as e:
            logger.warning(f"  ✗ {feed_name}: {e}")
    
    # =========================================
    # 2. ARXIV
    # =========================================
    logger.info("📚 Fetching ArXiv papers...")
    try:
        client = arxiv.Client()
        search = arxiv.Search(
            query="(voice OR speech OR audio) AND (synthesis OR recognition OR TTS OR ASR OR agent)",
            max_results=50,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending
        )
        
        arxiv_count = 0
        for result in client.results(search):
            pub_date = result.published.replace(tzinfo=None)
            if pub_date < cutoff_date:
                continue
            
            item = ContentItem(
                title=result.title,
                url=result.entry_id,
                source="ArXiv",
                published_date=pub_date,
                summary=result.summary[:500]
            )
            items.append(item)
            arxiv_count += 1
        
        logger.info(f"  ✓ ArXiv: {arxiv_count} papers")
    except Exception as e:
        logger.warning(f"  ✗ ArXiv: {e}")
    
    # =========================================
    # 3. HUGGING FACE
    # =========================================
    logger.info("🤗 Fetching HuggingFace models...")
    try:
        from huggingface_hub import HfApi
        hf_api = HfApi()
        
        hf_count = 0
        for tag in ["audio", "text-to-speech", "automatic-speech-recognition"]:
            try:
                models = hf_api.list_models(
                    filter=tag,
                    sort="lastModified",
                    direction=-1,
                    limit=20
                )
                
                for model in models:
                    try:
                        last_modified = model.lastModified
                        if isinstance(last_modified, str):
                            last_modified = datetime.fromisoformat(last_modified.replace('Z', '+00:00'))
                        
                        if last_modified.replace(tzinfo=None) < cutoff_date:
                            continue
                    except (TypeError, ValueError, AttributeError):
                        last_modified = datetime.now()
                    
                    item = ContentItem(
                        title=f"🤗 {model.modelId}",
                        url=f"https://huggingface.co/{model.modelId}",
                        source="Hugging Face",
                        published_date=last_modified.replace(tzinfo=None),
                        summary=f"Tags: {', '.join(model.tags[:5]) if model.tags else 'N/A'}"
                    )
                    items.append(item)
                    hf_count += 1
            except Exception as e:
                logger.warning(f"  ✗ HuggingFace tag '{tag}': {e}")
        
        logger.info(f"  ✓ HuggingFace: {hf_count} models")
    except ImportError:
        logger.warning("  ✗ HuggingFace: huggingface_hub not installed")
    except Exception as e:
        logger.warning(f"  ✗ HuggingFace: {e}")
    
    # =========================================
    # 4. GITHUB RELEASES
    # =========================================
    if include_github:
        logger.info("🚀 Fetching GitHub releases...")
        
        GITHUB_REPOS = [
            "pipecat-ai/pipecat",
            "livekit/agents",
            "vocodedev/vocode-python",
            "deepgram/deepgram-python-sdk",
            "elevenlabs/elevenlabs-python",
            "cartesia-ai/cartesia-python",
            "AssemblyAI/assemblyai-python-sdk",
            "daily-co/daily-python",
            "bolna-ai/bolna",
            "retellai/retell-python-sdk",
        ]
        
        headers = {"Accept": "application/vnd.github.v3+json"}
        github_token = os.getenv("GITHUB_TOKEN")
        if github_token:
            headers["Authorization"] = f"token {github_token}"
        
        github_count = 0
        for repo in GITHUB_REPOS:
            try:
                url = f"https://api.github.com/repos/{repo}/releases"
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    releases = response.json()
                    
                    for release in releases[:3]:  # Last 3 releases per repo
                        try:
                            pub_date_str = release.get("published_at") or release.get("created_at")
                            if pub_date_str:
                                pub_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00')).replace(tzinfo=None)
                            else:
                                continue
                            
                            if pub_date < cutoff_date:
                                continue
                            
                            tag_name = release.get("tag_name", "")
                            release_name = release.get("name", "") or tag_name
                            body = release.get("body", "")[:300] if release.get("body") else ""
                            
                            item = ContentItem(
                                title=f"🚀 {repo}: {release_name}",
                                url=release.get("html_url", f"https://github.com/{repo}/releases"),
                                source="GitHub Releases",
                                published_date=pub_date,
                                summary=f"Version {tag_name}. {body}"
                            )
                            items.append(item)
                            github_count += 1
                        except (TypeError, ValueError, KeyError):
                            continue
                
                elif response.status_code == 403:
                    logger.warning("  ⚠ GitHub rate limited. Set GITHUB_TOKEN for higher limits.")
                    break
                    
            except requests.RequestException as e:
                logger.warning(f"  ✗ GitHub {repo}: {e}")
        
        logger.info(f"  ✓ GitHub: {github_count} releases")
    
    logger.info(f"📦 Total collected: {len(items)} items")
    return items


def curate_content(items: List, min_score: float = 2.0) -> List:
    """
    Filter and curate content by Voice AI relevance.
    
    Args:
        items: Raw content items
        min_score: Minimum relevance score to include
        
    Returns:
        Curated list of ContentItem objects
    """
    from curator import VoiceAICurator
    
    logger.info(f"🧠 Curating content (min_score={min_score})...")
    
    curator = VoiceAICurator(min_relevance_score=min_score)
    curated = curator.curate(items)
    
    logger.info(f"  ✓ Curated: {len(curated)} items (from {len(items)})")
    
    # Show top items
    if curated:
        logger.info("  📊 Top 5 by relevance:")
        for item in curated[:5]:
            logger.info(f"     • [{item.relevance_score:.1f}] {item.title[:60]}...")
    
    return curated


def generate_newsletter(
    items: List,
    provider: str = "gemini",
    length: str = "medium",
    output_path: Optional[str] = None
) -> str:
    """
    Generate newsletter using LLM.
    
    Args:
        items: Curated content items
        provider: LLM provider (gemini, openai, anthropic)
        length: Newsletter length (short, medium, long)
        output_path: Optional output file path
        
    Returns:
        Generated newsletter content
    """
    from generator import NewsletterGenerator
    
    logger.info(f"✍️ Generating newsletter (provider={provider}, length={length})...")
    
    try:
        generator = NewsletterGenerator(llm_provider=provider)
        newsletter = generator.generate_newsletter(items, length=length)
        
        # Save to output path
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(newsletter)
            logger.info(f"  ✓ Saved to: {output_path}")
        
        logger.info(f"  ✓ Generated: {len(newsletter)} characters")
        return newsletter
        
    except Exception as e:
        logger.error(f"  ✗ Generation failed: {e}")
        raise


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Voice AI Veille Pipeline - Automated Newsletter Generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python veille_pipeline.py                           # Default: 7 days, gemini, data/latest_issue.md
  python veille_pipeline.py --days 14                 # Last 14 days
  python veille_pipeline.py --provider openai         # Use OpenAI instead of Gemini
  python veille_pipeline.py --dry-run                 # Collect & curate only, no generation
  python veille_pipeline.py --min-score 3.0           # Higher relevance threshold
  python veille_pipeline.py --output newsletter.md    # Custom output path
  python veille_pipeline.py --format podcast --audio  # Generate podcast with audio
  python veille_pipeline.py --format tweet            # Generate Twitter thread
  python veille_pipeline.py --alerts                  # Show breaking news alerts

Environment Variables:
  GEMINI_API_KEY      - Google Gemini API key (free, recommended)
  OPENAI_API_KEY      - OpenAI API key
  ANTHROPIC_API_KEY   - Anthropic API key  
  GITHUB_TOKEN        - GitHub token (optional, increases rate limit)
  CARTESIA_API_KEY    - Cartesia TTS (for audio generation)
        """
    )
    
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=7,
        help="Number of days to look back (default: 7)"
    )
    
    parser.add_argument(
        "--provider", "-p",
        type=str,
        choices=["gemini", "openai", "anthropic"],
        default="openai",
        help="LLM provider for generation (default: openai/gpt-4o-mini)"
    )
    
    parser.add_argument(
        "--length", "-l",
        type=str,
        choices=["short", "medium", "long"],
        default="medium",
        help="Newsletter length (default: medium)"
    )
    
    parser.add_argument(
        "--min-score", "-s",
        type=float,
        default=2.0,
        help="Minimum relevance score for curation (default: 2.0)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="data/latest_issue.md",
        help="Output file path (default: data/latest_issue.md)"
    )
    
    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["newsletter", "daily_unwind", "tweet", "podcast", "email", "linkedin", "brief"],
        default="daily_unwind",
        help="Output format (default: daily_unwind - Shubham Saboo exact style)"
    )
    
    parser.add_argument(
        "--audio",
        action="store_true",
        help="Generate audio file (for podcast format)"
    )
    
    parser.add_argument(
        "--alerts",
        action="store_true",
        help="Show breaking news alerts"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Collect and curate only, don't generate newsletter"
    )
    
    parser.add_argument(
        "--no-github",
        action="store_true",
        help="Skip GitHub releases (faster, no rate limits)"
    )
    
    parser.add_argument(
        "--json", "-j",
        type=str,
        help="Export curated items to JSON file"
    )
    
    parser.add_argument(
        "--inject", "-i",
        type=str,
        help="Inject manual content from JSON file (merged with automated collection)"
    )
    
    parser.add_argument(
        "--inject-only",
        action="store_true",
        help="Use ONLY injected content, skip automated collection"
    )
    
    parser.add_argument(
        "--week",
        type=str,
        help="Force specific week date range (e.g., 'January 12-19, 2025'). Overrides auto-detection."
    )
    
    parser.add_argument(
        "--episode",
        type=int,
        help="Force specific episode number (e.g., 42)"
    )
    
    parser.add_argument(
        "--all-formats",
        action="store_true",
        help="Generate all formats at once"
    )
    
    args = parser.parse_args()
    
    # Banner
    print("\n" + "=" * 60)
    print("[VOICE AI] VEILLE PIPELINE")
    print("=" * 60)
    print(f"Period: Last {args.days} days")
    print(f"Min relevance score: {args.min_score}")
    print(f"Format: {args.format}")
    print(f"Output: {args.output}")
    if args.inject:
        print(f"Manual injection: {args.inject}")
    if args.inject_only:
        print("[!] Using ONLY injected content (no automated collection)")
    if getattr(args, 'week', None):
        print(f"Week override: {args.week}")
    if getattr(args, 'episode', None):
        print(f"Episode override: #{args.episode}")
    if args.audio:
        print("Audio generation: enabled")
    if args.alerts:
        print("Alerts: enabled")
    if args.dry_run:
        print("[!] DRY RUN: No newsletter will be generated")
    print("=" * 60 + "\n")
    
    try:
        items = []
        
        # Step 0: Load manual content if specified
        if args.inject:
            manual_items = load_manual_content(args.inject)
            items.extend(manual_items)
            logger.info(f"📥 Injected {len(manual_items)} manual items")
        
        # Step 1: Collect (unless inject-only mode)
        if not args.inject_only:
            collected_items = collect_content(
                days_back=args.days,
                include_github=not args.no_github
            )
            items.extend(collected_items)
        
        if not items:
            logger.error("No content collected. Check your internet connection or inject file.")
            sys.exit(1)
        
        logger.info(f"📦 Total items: {len(items)}")
        
        # Step 2: Curate
        curated = curate_content(items, min_score=args.min_score)
        
        if not curated:
            logger.warning("No content passed curation. Try lowering --min-score")
            sys.exit(1)
        
        # Step 2.5: Alerts (if requested)
        if args.alerts:
            logger.info("🚨 Checking for alerts...")
            try:
                from alerts import AlertDetector, AlertNotifier, AlertPriority
                
                detector = AlertDetector()
                alerts = detector.detect_alerts(curated)
                
                if alerts:
                    high_priority = detector.get_high_alerts()
                    logger.info(f"  🚨 Found {len(alerts)} alerts ({len(high_priority)} high priority)")
                    
                    notifier = AlertNotifier()
                    notifier.notify(alerts, AlertPriority.MEDIUM)
                else:
                    logger.info("  ✓ No significant alerts")
            except ImportError:
                logger.warning("  ⚠️ Alerts module not available")
        
        # Export to JSON if requested
        if args.json:
            from curator import export_to_json
            export_to_json(curated, args.json)
            logger.info(f"📦 Exported to JSON: {args.json}")
        
        # Step 3: Generate (unless dry-run)
        if not args.dry_run:
            from generator import NewsletterGenerator, GenerationConfig, OutputFormat
            
            # Map format arg to enum
            format_map = {
                "newsletter": OutputFormat.NEWSLETTER,
                "daily_unwind": OutputFormat.DAILY_UNWIND,
                "tweet": OutputFormat.TWEET_THREAD,
                "podcast": OutputFormat.PODCAST_SCRIPT,
                "email": OutputFormat.EMAIL_DIGEST,
                "linkedin": OutputFormat.LINKEDIN_POST,
                "brief": OutputFormat.EXECUTIVE_BRIEF
            }
            
            generator = NewsletterGenerator(llm_provider=args.provider)
            
            if args.all_formats:
                # Generate all formats
                logger.info("✍️ Generating all formats...")
                results = generator.generate_multi_format(curated)
                
                for fmt, content in results.items():
                    output_path = f"data/{fmt.value}_{datetime.now().strftime('%Y%m%d')}.md"
                    generator.save_content(content, output_path)
                    logger.info(f"  ✓ {fmt.value}: {output_path}")
                
                print("\n" + "=" * 60)
                print("✅ ALL FORMATS GENERATED")
                print("=" * 60)
                
            elif args.format == "podcast" and args.audio:
                # Generate podcast with audio
                logger.info("✍️ Generating podcast with audio...")
                result = generator.generate_podcast(
                    curated,
                    output_audio=True,
                    provider="cartesia"
                )
                
                # Save script
                script_path = args.output.replace(".md", "_script.md")
                generator.save_content(result["script"], script_path)
                logger.info(f"  ✓ Script: {script_path}")
                
                if "audio_path" in result:
                    logger.info(f"  ✓ Audio: {result['audio_path']}")
                elif "audio_error" in result:
                    logger.warning(f"  ⚠️ Audio error: {result['audio_error']}")
                
                print("\n" + "=" * 60)
                print("✅ PODCAST GENERATED")
                print("=" * 60)
                
            else:
                # Standard generation
                # Check for week/episode override from args or inject file metadata
                week_override = getattr(args, 'week', None)
                episode_override = getattr(args, 'episode', None)
                
                # Try to get from inject file metadata if not provided in args
                if args.inject and (not week_override or not episode_override):
                    try:
                        with open(args.inject, 'r', encoding='utf-8') as f:
                            inject_data = json.load(f)
                            metadata = inject_data.get("metadata", {})
                            if not week_override:
                                week_override = metadata.get("week")
                            if not episode_override:
                                episode_override = metadata.get("episode")
                    except Exception:
                        pass
                
                config = GenerationConfig(
                    format=format_map[args.format],
                    length=args.length,
                    week_override=week_override,
                    episode_override=episode_override
                )
                
                content = generator.generate(curated, config)
                generator.save_content(content, args.output)
                
                print("\n" + "=" * 60)
                print("✅ PIPELINE COMPLETE")
                print("=" * 60)
                print(f"📄 {args.format.title()} saved to: {args.output}")
                print(f"📊 Items curated: {len(curated)}")
                print(f"📝 Characters generated: {len(content)}")
            
            print("\n🎙️  Test with CLI: python cli_agent.py")
            print("🎙️  Run voice agent: python voice_newsletter_agent.py")
            print("=" * 60 + "\n")
        else:
            print("\n" + "=" * 60)
            print("✅ DRY RUN COMPLETE")
            print("=" * 60)
            print(f"📊 Items collected: {len(items)}")
            print(f"📊 Items curated: {len(curated)}")
            print("\nRemove --dry-run to generate newsletter")
            print("=" * 60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
