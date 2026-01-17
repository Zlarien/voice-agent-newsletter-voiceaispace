"""
Voice AI Intelligence Engine
A Streamlit app for aggregating Voice AI content from multiple sources.
"""

import streamlit as st
import feedparser
import arxiv
from datetime import datetime, timedelta
from typing import List, Dict, Any
import json
from pathlib import Path

from curator import VoiceAICurator, ContentItem, ContentCategory, export_to_json, export_to_csv

try:
    from huggingface_hub import HfApi
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False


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
    
    def __init__(self):
        self.hf_api = HfApi() if HF_AVAILABLE else None
    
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
    
    def fetch_all(self, days_back: int = 7) -> List[ContentItem]:
        """
        Fetch content from all sources.
        
        Args:
            days_back: How many days back to fetch
            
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
        tab1, tab2, tab3 = st.tabs(["📊 Curated View", "📝 Deep Dive", "💾 Export"])
        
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
        
        with tab3:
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
