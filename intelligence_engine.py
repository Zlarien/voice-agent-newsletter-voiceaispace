"""
Voice AI Intelligence Engine
A Streamlit app for aggregating Voice AI content from multiple sources.

Features:
- RSS feeds (TechCrunch, VentureBeat, MIT Tech Review)
- ArXiv papers
- HuggingFace models
- GitHub releases
- Product Hunt (new tools)
- Alert detection & trend analysis
"""

import streamlit as st
import feedparser
import arxiv
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import json
import os
from pathlib import Path
import re

from curator import VoiceAICurator, ContentItem, ContentCategory, export_to_json, export_to_csv

# Import alerts system
try:
    from alerts import AlertDetector, TrendDetector, AlertNotifier, AlertPriority
    ALERTS_AVAILABLE = True
except ImportError:
    ALERTS_AVAILABLE = False

try:
    from huggingface_hub import HfApi
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False

# API configuration
GITHUB_API_BASE = "https://api.github.com"
PRODUCTHUNT_API_URL = "https://api.producthunt.com/v2/api/graphql"


class SourceAggregator:
    """Aggregates content from multiple sources."""
    
    # Curated RSS feeds for AI/Tech news
    RSS_FEEDS = {
        "VentureBeat AI": "https://venturebeat.com/category/ai/feed/",
        "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "The Verge AI": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
        "Ars Technica AI": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "MIT Technology Review": "https://www.technologyreview.com/feed/",
    }
    
    # Voice AI related GitHub repositories to track
    GITHUB_REPOS = [
        "pipecat-ai/pipecat",
        "livekit/agents",
        "vocodedev/vocode-python",
        "deepgram/deepgram-python-sdk",
        "elevenlabs/elevenlabs-python",
        "cartesia-ai/cartesia-python",
        "AssemblyAI/assemblyai-python-sdk",
        "openai/openai-python",
        "daily-co/daily-python",
        "bolna-ai/bolna",
        "retellai/retell-python-sdk",
        # NEW 2025-2026 repos
        "fixie-ai/ultravox",
        "kyutai/moshi",
        "fishaudio/fish-speech",
        "myshell-ai/OpenVoice",
        "Plachtaa/VALL-E-X",
        "coqui-ai/TTS",
        "suno-ai/bark",
    ]
    
    # Voice AI keywords for Product Hunt filtering
    VOICE_AI_KEYWORDS = [
        "voice", "speech", "audio", "tts", "stt", "transcription",
        "voice agent", "voice assistant", "voice ai", "speech to text",
        "text to speech", "voice recognition", "speech recognition",
        "conversational ai", "voice bot", "audio ai"
    ]
    
    def __init__(self):
        self.hf_api = HfApi() if HF_AVAILABLE else None
        self.github_token = os.getenv("GITHUB_TOKEN")  # Optional, increases rate limit
        self.ph_token = os.getenv("PRODUCTHUNT_TOKEN")  # Product Hunt API token
    
    def fetch_arxiv(self, query: str, max_results: int = 50, days_back: int = 7) -> List[ContentItem]:
        """
        Fetch papers from ArXiv.
        
        Args:
            query: Search query
            max_results: Maximum number of results
            days_back: How many days back to search
            
        Returns:
            List of ContentItem objects
        """
        items = []
        
        try:
            client = arxiv.Client()
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )
            
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            for result in client.results(search):
                # Check if within date range
                pub_date = result.published.replace(tzinfo=None)
                if pub_date < cutoff_date:
                    continue
                
                item = ContentItem(
                    title=result.title,
                    url=result.entry_id,
                    source="ArXiv",
                    published_date=pub_date,
                    summary=result.summary[:500],  # Truncate long abstracts
                )
                items.append(item)
        
        except Exception as e:
            st.error(f"Error fetching from ArXiv: {e}")
        
        return items
    
    def fetch_huggingface(self, tags: List[str], days_back: int = 7, limit: int = 20) -> List[ContentItem]:
        """
        Fetch trending models from Hugging Face.
        
        Args:
            tags: List of tags to filter by (e.g., ["audio", "text-to-speech"])
            days_back: How many days back to search
            limit: Maximum number of results
            
        Returns:
            List of ContentItem objects
        """
        items = []
        
        if not HF_AVAILABLE or not self.hf_api:
            st.warning("Hugging Face Hub not available. Install with: pip install huggingface_hub")
            return items
        
        try:
            # Fetch models with specified tags
            for tag in tags:
                models = self.hf_api.list_models(
                    filter=tag,
                    sort="lastModified",
                    direction=-1,
                    limit=limit
                )
                
                cutoff_date = datetime.now() - timedelta(days=days_back)
                
                for model in models:
                    # Try to get last modified date
                    try:
                        last_modified = model.lastModified
                        if isinstance(last_modified, str):
                            last_modified = datetime.fromisoformat(last_modified.replace('Z', '+00:00'))
                        
                        if last_modified.replace(tzinfo=None) < cutoff_date:
                            continue
                    except (TypeError, ValueError, AttributeError):
                        # If we can't parse the date, include it anyway
                        last_modified = datetime.now()
                    
                    item = ContentItem(
                        title=f"🤗 {model.modelId}",
                        url=f"https://huggingface.co/{model.modelId}",
                        source="Hugging Face",
                        published_date=last_modified.replace(tzinfo=None),
                        summary=f"Tags: {', '.join(model.tags[:5]) if model.tags else 'N/A'}"
                    )
                    items.append(item)
        
        except Exception as e:
            st.error(f"Error fetching from Hugging Face: {e}")
        
        return items
    
    def fetch_github_releases(self, days_back: int = 7, repos: Optional[List[str]] = None) -> List[ContentItem]:
        """
        Fetch recent releases from Voice AI GitHub repositories.
        
        Args:
            days_back: How many days back to fetch
            repos: Optional list of repos (owner/name format), defaults to GITHUB_REPOS
            
        Returns:
            List of ContentItem objects
        """
        items = []
        repos_to_check = repos or self.GITHUB_REPOS
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        headers = {"Accept": "application/vnd.github.v3+json"}
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"
        
        for repo in repos_to_check:
            try:
                # Fetch releases
                url = f"{GITHUB_API_BASE}/repos/{repo}/releases"
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    releases = response.json()
                    
                    for release in releases[:5]:  # Check last 5 releases per repo
                        try:
                            pub_date_str = release.get("published_at") or release.get("created_at")
                            if pub_date_str:
                                pub_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00')).replace(tzinfo=None)
                            else:
                                continue
                            
                            if pub_date < cutoff_date:
                                continue
                            
                            # Extract release info
                            tag_name = release.get("tag_name", "")
                            release_name = release.get("name", "") or tag_name
                            body = release.get("body", "")[:500] if release.get("body") else ""
                            
                            item = ContentItem(
                                title=f"🚀 {repo}: {release_name}",
                                url=release.get("html_url", f"https://github.com/{repo}/releases"),
                                source="GitHub Releases",
                                published_date=pub_date,
                                summary=f"Version {tag_name}. {body[:300]}..." if len(body) > 300 else f"Version {tag_name}. {body}"
                            )
                            items.append(item)
                        
                        except (TypeError, ValueError, KeyError) as e:
                            continue
                
                elif response.status_code == 403:
                    # Rate limited
                    st.warning(f"GitHub API rate limited. Set GITHUB_TOKEN env var for higher limits.")
                    break
                    
            except requests.RequestException as e:
                st.warning(f"Error fetching GitHub releases for {repo}: {e}")
        
        return items
    
    def fetch_producthunt(self, days_back: int = 7, limit: int = 50) -> List[ContentItem]:
        """
        Fetch Voice AI related products from Product Hunt.
        
        Args:
            days_back: How many days back to fetch
            limit: Maximum number of products to fetch
            
        Returns:
            List of ContentItem objects
        """
        items = []
        
        if not self.ph_token:
            # Try scraping the public feed instead
            return self._fetch_producthunt_public(days_back)
        
        # GraphQL query for recent products
        query = """
        query GetPosts($first: Int!, $postedAfter: DateTime) {
            posts(first: $first, postedAfter: $postedAfter) {
                edges {
                    node {
                        id
                        name
                        tagline
                        description
                        url
                        createdAt
                        votesCount
                        topics {
                            edges {
                                node {
                                    name
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        headers = {
            "Authorization": f"Bearer {self.ph_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "query": query,
            "variables": {
                "first": limit,
                "postedAfter": cutoff_date.isoformat()
            }
        }
        
        try:
            response = requests.post(PRODUCTHUNT_API_URL, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                posts = data.get("data", {}).get("posts", {}).get("edges", [])
                
                for edge in posts:
                    post = edge.get("node", {})
                    
                    # Check if Voice AI related
                    text = f"{post.get('name', '')} {post.get('tagline', '')} {post.get('description', '')}".lower()
                    
                    if not any(kw in text for kw in self.VOICE_AI_KEYWORDS):
                        continue
                    
                    # Parse date
                    try:
                        created_at = datetime.fromisoformat(post.get("createdAt", "").replace('Z', '+00:00'))
                        pub_date = created_at.replace(tzinfo=None)
                    except (ValueError, TypeError):
                        pub_date = datetime.now()
                    
                    # Get topics
                    topics = []
                    for topic_edge in post.get("topics", {}).get("edges", []):
                        topics.append(topic_edge.get("node", {}).get("name", ""))
                    
                    item = ContentItem(
                        title=f"🚀 PH: {post.get('name', 'Unknown')}",
                        url=post.get("url", ""),
                        source="Product Hunt",
                        published_date=pub_date,
                        summary=f"{post.get('tagline', '')}. {post.get('description', '')[:200]}",
                        tags=topics[:5]
                    )
                    items.append(item)
            else:
                st.warning(f"Product Hunt API error: {response.status_code}")
        
        except requests.RequestException as e:
            st.warning(f"Error fetching from Product Hunt: {e}")
        
        return items
    
    def _fetch_producthunt_public(self, days_back: int = 7) -> List[ContentItem]:
        """
        Fetch from Product Hunt without API token (limited).
        Uses the public RSS-like feed.
        """
        items = []
        
        # Product Hunt doesn't have a public RSS, but we can try the homepage
        # This is a fallback - for production, use the API token
        try:
            # Try fetching the AI topic page
            url = "https://www.producthunt.com/topics/artificial-intelligence"
            response = requests.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (compatible; VoiceAIBot/1.0)"
            })
            
            if response.status_code == 200:
                # Basic parsing - in production, this should use proper HTML parsing
                st.info("Product Hunt: Using limited public access. Set PRODUCTHUNT_TOKEN for full access.")
        
        except Exception as e:
            st.warning(f"Could not access Product Hunt: {e}")
        
        return items
    
    def fetch_rss_feeds(self, days_back: int = 7) -> List[ContentItem]:
        """
        Fetch articles from RSS feeds.
        
        Args:
            days_back: How many days back to fetch
            
        Returns:
            List of ContentItem objects
        """
        items = []
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        for feed_name, feed_url in self.RSS_FEEDS.items():
            try:
                feed = feedparser.parse(feed_url)
                
                for entry in feed.entries:
                    # Parse published date
                    try:
                        if hasattr(entry, 'published_parsed'):
                            pub_date = datetime(*entry.published_parsed[:6])
                        elif hasattr(entry, 'updated_parsed'):
                            pub_date = datetime(*entry.updated_parsed[:6])
                        else:
                            pub_date = datetime.now()
                    except (TypeError, ValueError):
                        pub_date = datetime.now()
                    
                    # Check date range
                    if pub_date < cutoff_date:
                        continue
                    
                    # Get summary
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
            
            except Exception as e:
                st.warning(f"Error fetching {feed_name}: {e}")
        
        return items
    
    def fetch_all(self, days_back: int = 7, include_github: bool = True, include_producthunt: bool = True) -> List[ContentItem]:
        """
        Fetch content from all sources.
        
        Args:
            days_back: How many days back to fetch
            include_github: Whether to include GitHub releases
            include_producthunt: Whether to include Product Hunt
            
        Returns:
            Combined list of ContentItem objects
        """
        all_items = []
        
        with st.spinner("Fetching from RSS feeds..."):
            all_items.extend(self.fetch_rss_feeds(days_back))
        
        with st.spinner("Fetching from ArXiv..."):
            arxiv_items = self.fetch_arxiv(
                query="(voice OR speech OR audio) AND (synthesis OR recognition OR TTS OR ASR OR agent)",
                max_results=50,
                days_back=days_back
            )
            all_items.extend(arxiv_items)
        
        with st.spinner("Fetching from Hugging Face..."):
            hf_items = self.fetch_huggingface(
                tags=["audio", "text-to-speech", "automatic-speech-recognition"],
                days_back=days_back
            )
            all_items.extend(hf_items)
        
        if include_github:
            with st.spinner("Fetching from GitHub releases..."):
                github_items = self.fetch_github_releases(days_back=days_back)
                all_items.extend(github_items)
        
        if include_producthunt:
            with st.spinner("Fetching from Product Hunt..."):
                ph_items = self.fetch_producthunt(days_back=days_back)
                all_items.extend(ph_items)
        
        return all_items


def main():
    """Main Streamlit app."""
    
    st.set_page_config(
        page_title="Voice AI Intelligence Engine",
        page_icon="🎙️",
        layout="wide"
    )
    
    st.title("🎙️ Voice AI Intelligence Engine")
    st.markdown("**Surveillance Engine for Voice AI Content** - Track papers, models, and news")
    
    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")
    
    # Date range selector
    date_option = st.sidebar.selectbox(
        "Date Range",
        ["Last 3 days", "Last 7 days", "Last 14 days", "Last 30 days", "Custom Range"]
    )
    
    days_back = {
        "Last 3 days": 3,
        "Last 7 days": 7,
        "Last 14 days": 14,
        "Last 30 days": 30,
    }.get(date_option, 7)
    
    if date_option == "Custom Range":
        col1, col2 = st.sidebar.columns(2)
        start_date = col1.date_input("Start Date")
        end_date = col2.date_input("End Date")
        days_back = (datetime.now().date() - start_date).days
    
    # Relevance threshold
    min_relevance = st.sidebar.slider(
        "Minimum Relevance Score",
        min_value=0.0,
        max_value=5.0,
        value=2.0,
        step=0.5,
        help="Higher score = more strictly Voice AI related"
    )
    
    # Manual input section
    st.sidebar.header("📝 Manual Input")
    manual_text = st.sidebar.text_area(
        "Paste LinkedIn/X content",
        height=150,
        help="Paste raw text from social media posts"
    )
    
    if manual_text and st.sidebar.button("Add Manual Content"):
        # Parse manual input (simple implementation)
        lines = [l.strip() for l in manual_text.split('\n') if l.strip()]
        if lines:
            manual_item = ContentItem(
                title=lines[0],
                url="N/A",
                source="Manual Input",
                published_date=datetime.now(),
                summary="\n".join(lines[1:])[:500] if len(lines) > 1 else ""
            )
            if 'manual_items' not in st.session_state:
                st.session_state.manual_items = []
            st.session_state.manual_items.append(manual_item)
            st.sidebar.success("✅ Added to collection")
    
    # Fetch button
    if st.sidebar.button("🔍 Fetch Content", type="primary"):
        st.session_state.fetching = True
    
    # Main content area
    if st.session_state.get('fetching', False):
        aggregator = SourceAggregator()
        curator = VoiceAICurator(min_relevance_score=min_relevance)
        
        # Fetch all content
        st.info(f"📡 Fetching content from the last {days_back} days...")
        raw_items = aggregator.fetch_all(days_back)
        
        # Add manual items if any
        if 'manual_items' in st.session_state:
            raw_items.extend(st.session_state.manual_items)
        
        # Curate content
        with st.spinner("🧠 Curating content..."):
            curated_items = curator.curate(raw_items)
        
        st.session_state.curated_items = curated_items
        st.session_state.curator = curator
        st.session_state.fetching = False
        st.success(f"✅ Found {len(raw_items)} items, curated to {len(curated_items)} relevant items")
    
    # Display results
    if 'curated_items' in st.session_state:
        items = st.session_state.curated_items
        curator = st.session_state.curator
        
        # Summary statistics
        summary = curator.generate_summary(items)
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Items", summary["total_items"])
        col2.metric("Avg Relevance", f"{summary['avg_relevance']:.2f}")
        col3.metric("Date Range", f"{days_back} days")
        col4.metric("Categories", len(summary["by_category"]))
        
        # Display mode tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Curated View", "🚨 Alerts", "📈 Trends", "📝 Deep Dive", "💾 Export"])
        
        with tab1:
            st.subheader("Curated Synthesis")
            
            # Group by category
            for category in ContentCategory:
                category_items = [item for item in items if item.category == category]
                if not category_items:
                    continue
                
                with st.expander(f"{category.value} ({len(category_items)} items)", expanded=True):
                    for item in category_items[:10]:  # Show top 10 per category
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.markdown(f"**[{item.title}]({item.url})**")
                            st.caption(f"📅 {item.published_date.strftime('%Y-%m-%d')} | 📰 {item.source}")
                            if item.summary:
                                st.text(item.summary[:200] + "..." if len(item.summary) > 200 else item.summary)
                            if item.tags:
                                st.markdown(f"🏷️ {', '.join(item.tags[:3])}")
                        with col2:
                            st.metric("Relevance", f"{item.relevance_score:.1f}")
                        st.divider()
        
        with tab2:
            st.subheader("🚨 Breaking News & Alerts")
            
            if ALERTS_AVAILABLE:
                # Run alert detection
                detector = AlertDetector()
                alerts = detector.detect_alerts(items)
                
                if alerts:
                    # Show critical/high alerts prominently
                    critical_high = [a for a in alerts if a.priority in [AlertPriority.CRITICAL, AlertPriority.HIGH]]
                    
                    if critical_high:
                        st.error(f"🚨 {len(critical_high)} High-Priority Alerts!")
                        
                        for alert in critical_high:
                            emoji = "🚨" if alert.priority == AlertPriority.CRITICAL else "⚠️"
                            with st.container():
                                st.markdown(f"### {emoji} {alert.title}")
                                st.markdown(f"**Type:** {alert.type.value} | **Company:** {alert.company or 'N/A'}")
                                st.markdown(alert.description[:300])
                                if alert.metrics:
                                    st.json(alert.metrics)
                                st.markdown(f"[Source]({alert.source_url})")
                                st.divider()
                    
                    # Show other alerts
                    other_alerts = [a for a in alerts if a.priority not in [AlertPriority.CRITICAL, AlertPriority.HIGH]]
                    if other_alerts:
                        with st.expander(f"📢 {len(other_alerts)} Other Alerts"):
                            for alert in other_alerts:
                                st.markdown(f"- **{alert.title}** ({alert.type.value})")
                else:
                    st.info("No significant alerts detected this period.")
            else:
                st.warning("Alert system not available. Import error.")
        
        with tab3:
            st.subheader("📈 Trend Analysis")
            
            if ALERTS_AVAILABLE:
                # Run trend detection
                trend_detector = TrendDetector()
                trend_detector.record_week(items)
                trends = trend_detector.detect_trends(items)
                
                if trends:
                    # Create columns for trending up/down
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("### 📈 Trending Up")
                        trending_up = [t for t in trends if t.is_trending_up][:10]
                        for trend in trending_up:
                            st.metric(
                                label=trend.name.title(),
                                value=trend.current_count,
                                delta=f"+{trend.change_percent:.0f}%"
                            )
                    
                    with col2:
                        st.markdown("### 📉 Trending Down")
                        trending_down = [t for t in trends if not t.is_trending_up][:10]
                        for trend in trending_down:
                            st.metric(
                                label=trend.name.title(),
                                value=trend.current_count,
                                delta=f"{trend.change_percent:.0f}%"
                            )
                    
                    # Show trend details
                    with st.expander("Trend Details"):
                        for trend in trends[:20]:
                            direction = "📈" if trend.is_trending_up else "📉"
                            st.markdown(f"**{direction} {trend.name.title()}**: {trend.previous_count} → {trend.current_count} ({trend.change_percent:+.0f}%)")
                            if trend.examples:
                                st.caption(f"Examples: {', '.join(trend.examples[:2])}")
                else:
                    st.info("Not enough historical data for trend analysis. Run again next week!")
            else:
                st.warning("Trend system not available. Import error.")
        
        with tab4:
            st.subheader("Deep Dive Log")
            st.markdown("**All curated items with full details**")
            
            # Display as expandable cards
            for idx, item in enumerate(items, 1):
                with st.expander(f"{idx}. {item.title} (Score: {item.relevance_score:.2f})"):
                    st.markdown(f"**URL:** {item.url}")
                    st.markdown(f"**Source:** {item.source}")
                    st.markdown(f"**Published:** {item.published_date}")
                    st.markdown(f"**Category:** {item.category.value}")
                    st.markdown(f"**Tags:** {', '.join(item.tags) if item.tags else 'None'}")
                    if item.summary:
                        st.markdown(f"**Summary:**\n{item.summary}")
        
        with tab5:
            st.subheader("Export Options")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("📥 Export to JSON"):
                    filepath = f"voice_ai_intel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                    export_to_json(items, filepath)
                    with open(filepath, "r") as f:
                        st.download_button(
                            "Download JSON",
                            f.read(),
                            file_name=filepath,
                            mime="application/json"
                        )
            
            with col2:
                if st.button("📥 Export to CSV"):
                    filepath = f"voice_ai_intel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    export_to_csv(items, filepath)
                    with open(filepath, "r") as f:
                        st.download_button(
                            "Download CSV",
                            f.read(),
                            file_name=filepath,
                            mime="text/csv"
                        )
            
            # Show JSON preview
            st.subheader("JSON Preview")
            st.json(summary)


if __name__ == "__main__":
    main()
