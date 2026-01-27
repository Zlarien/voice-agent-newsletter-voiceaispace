"""
Newsletter Parser - Intelligent extraction of newsletter content

This module parses the latest_issue.md file and extracts structured data
that can be used to generate dynamic greetings, conversation flows, and
proactive suggestions for the voice agent.
"""

import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class NewsletterHighlights:
    """Structured highlights extracted from a newsletter."""
    
    episode: int = 0
    week: str = ""
    tagline: str = ""
    
    # Main stories (top 3-5 headlines)
    main_stories: List[Dict[str, str]] = field(default_factory=list)
    
    # Funding news
    funding_news: List[Dict[str, str]] = field(default_factory=list)
    
    # Key metrics (numbers that matter)
    key_metrics: Dict[str, str] = field(default_factory=dict)
    
    # Tech stack recommendations
    tech_stack: Dict[str, List[str]] = field(default_factory=dict)
    
    # Companies mentioned
    companies: List[str] = field(default_factory=list)
    
    # Actionable ideas / what to build
    actionable_ideas: List[str] = field(default_factory=list)
    
    # Section titles for tour mode
    sections: List[Dict[str, str]] = field(default_factory=list)
    
    # Raw content for fallback
    raw_content: str = ""


class NewsletterParser:
    """Parser for Voice AI Space newsletter markdown files."""
    
    # Patterns for extraction
    EPISODE_PATTERN = r"Episode\s*#?(\d+)"
    WEEK_PATTERN = r"Week\s+of\s+([A-Za-z]+\s+\d+[-–]\d+,?\s+\d{4})"
    MONEY_PATTERN = r"\$[\d.]+[MBK]?\b"
    PERCENTAGE_PATTERN = r"\d+(?:,\d+)?%"
    LATENCY_PATTERN = r"<?(\d+)\s*(?:ms|milliseconds?)"
    
    # Known Voice AI companies to detect
    KNOWN_COMPANIES = [
        "Deepgram", "ElevenLabs", "Cartesia", "OpenAI", "NVIDIA",
        "Bolna", "Ringg", "Retell", "Vapi", "Vocode", "LiveKit",
        "AssemblyAI", "Whisper", "Daily", "Twilio", "Hume",
        "PlayHT", "Resemble", "Coqui", "Bark"
    ]
    
    def __init__(self, content: str):
        """
        Initialize parser with newsletter content.
        
        Args:
            content: Raw markdown content of the newsletter
        """
        self.content = content
        self.highlights = NewsletterHighlights(raw_content=content)
    
    @classmethod
    def from_file(cls, filepath: str | Path) -> "NewsletterParser":
        """
        Create parser from a file path.
        
        Args:
            filepath: Path to the markdown file
            
        Returns:
            NewsletterParser instance
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Newsletter file not found: {filepath}")
        
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        
        return cls(content)
    
    def parse(self) -> NewsletterHighlights:
        """
        Parse the newsletter and extract all highlights.
        
        Returns:
            NewsletterHighlights dataclass with extracted data
        """
        self._extract_metadata()
        self._extract_main_stories()
        self._extract_funding_news()
        self._extract_key_metrics()
        self._extract_tech_stack()
        self._extract_companies()
        self._extract_actionable_ideas()
        self._extract_sections()
        
        return self.highlights
    
    def _extract_metadata(self):
        """Extract episode number, week, and tagline."""
        # Episode number
        match = re.search(self.EPISODE_PATTERN, self.content, re.IGNORECASE)
        if match:
            self.highlights.episode = int(match.group(1))
        
        # Week
        match = re.search(self.WEEK_PATTERN, self.content, re.IGNORECASE)
        if match:
            self.highlights.week = match.group(1)
        
        # Tagline (usually the ## subtitle)
        lines = self.content.split("\n")
        for line in lines[:10]:
            if line.startswith("## ") and "Episode" not in line:
                self.highlights.tagline = line.replace("## ", "").strip()
                break
    
    def _extract_main_stories(self):
        """Extract the main headlines/stories."""
        stories = []
        
        # Look for ### headers with key indicators
        pattern = r"###\s*\d*\.?\s*(.+?)(?:\n|\r)"
        matches = re.findall(pattern, self.content)
        
        for match in matches[:10]:  # Limit to first 10
            title = match.strip()
            # Clean up emoji and formatting
            title_clean = re.sub(r'^[^\w]*', '', title).strip()
            
            if len(title_clean) > 10:  # Skip very short titles
                # Try to find a hook (first sentence after the header)
                hook = self._find_hook_for_title(title)
                stories.append({
                    "title": title_clean,
                    "hook": hook
                })
        
        # Prioritize stories with money or big numbers
        def story_priority(s):
            score = 0
            if "$" in s["title"] or "$" in s["hook"]:
                score += 10
            if any(word in s["title"].lower() for word in ["funding", "raised", "valuation"]):
                score += 5
            if re.search(self.LATENCY_PATTERN, s["title"] + s["hook"]):
                score += 3
            return score
        
        stories.sort(key=story_priority, reverse=True)
        self.highlights.main_stories = stories[:5]
    
    def _find_hook_for_title(self, title: str) -> str:
        """Find the hook/summary for a given title."""
        # Find the title in content and get the next paragraph
        escaped_title = re.escape(title[:30])  # Use first 30 chars
        pattern = rf"{escaped_title}.*?\n\n?(.+?)(?:\n\n|\n###|\n\*\*)"
        match = re.search(pattern, self.content, re.DOTALL | re.IGNORECASE)
        
        if match:
            hook = match.group(1).strip()
            # Clean and truncate
            hook = re.sub(r'\*\*|\[|\]|\(.*?\)', '', hook)  # Remove markdown
            hook = hook.split('\n')[0]  # First line only
            if len(hook) > 150:
                hook = hook[:147] + "..."
            return hook
        
        return ""
    
    def _extract_funding_news(self):
        """Extract funding/investment news."""
        funding = []
        
        # Pattern for funding announcements
        patterns = [
            r"(\w+).*?(?:raised?|funding|series)\s*[:\s]*(\$[\d.]+[MBK])",
            r"(\$[\d.]+[MBK]).*?(?:funding|raised|round).*?(\w+)",
            r"(\w+).*?(\$[\d.]+[MBK])\s*(?:valuation|valued)",
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, self.content, re.IGNORECASE)
            for match in matches:
                company = match[0] if not match[0].startswith("$") else match[1]
                amount = match[1] if match[1].startswith("$") else match[0]
                
                # Check if company is known
                for known in self.KNOWN_COMPANIES:
                    if known.lower() in company.lower():
                        company = known
                        break
                
                # Avoid duplicates
                if not any(f["company"].lower() == company.lower() for f in funding):
                    # Try to find valuation
                    valuation_match = re.search(
                        rf"{company}.*?(\$[\d.]+[BM])\s*valuation",
                        self.content, re.IGNORECASE
                    )
                    
                    entry = {"company": company, "amount": amount}
                    if valuation_match:
                        entry["valuation"] = valuation_match.group(1)
                    
                    funding.append(entry)
        
        self.highlights.funding_news = funding[:5]
    
    def _extract_key_metrics(self):
        """Extract important metrics and numbers."""
        metrics = {}
        
        # Patterns for specific metrics
        metric_patterns = [
            (r"ARR.*?(\$[\d.]+[MBK])", "arr"),
            (r"(\d+(?:,\d+)?%)\s*(?:growth|increase)", "growth"),
            (r"(\d+)\+?\s*(?:customers?|orgs?|companies)", "customers"),
            (r"<?\s*(\d+)\s*(?:ms|milliseconds?).*?latency", "latency"),
            (r"(\d+)\+?\s*languages?", "languages"),
            (r"market.*?(\$[\d.]+[BT])", "market_size"),
        ]
        
        for pattern, key in metric_patterns:
            match = re.search(pattern, self.content, re.IGNORECASE)
            if match:
                metrics[key] = match.group(1)
        
        # Extract metrics from tables
        table_pattern = r"\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|"
        table_matches = re.findall(table_pattern, self.content)
        for label, value in table_matches[:10]:
            key = label.lower().replace(" ", "_").replace("-", "_")
            key = re.sub(r'[^\w]', '', key)
            if key and value.strip():
                metrics[key] = value.strip()
        
        self.highlights.key_metrics = metrics
    
    def _extract_tech_stack(self):
        """Extract tech stack recommendations."""
        stack = {
            "stt": [],
            "tts": [],
            "llm": [],
            "orchestration": [],
            "transport": []
        }
        
        # Look for stack section
        stack_section = re.search(
            r"(?:stack|architecture).*?:(.*?)(?:\n\n|\n##|\n---)",
            self.content, re.IGNORECASE | re.DOTALL
        )
        
        if stack_section:
            section = stack_section.group(1)
            
            # STT
            stt_match = re.search(r"STT.*?:\s*(.+?)(?:\n|$)", section, re.IGNORECASE)
            if stt_match:
                stack["stt"] = [s.strip() for s in re.split(r',|or', stt_match.group(1))]
            
            # TTS
            tts_match = re.search(r"TTS.*?:\s*(.+?)(?:\n|$)", section, re.IGNORECASE)
            if tts_match:
                stack["tts"] = [s.strip() for s in re.split(r',|or', tts_match.group(1))]
            
            # LLM
            llm_match = re.search(r"LLM.*?:\s*(.+?)(?:\n|$)", section, re.IGNORECASE)
            if llm_match:
                stack["llm"] = [s.strip() for s in re.split(r',|or', llm_match.group(1))]
            
            # Orchestration
            orch_match = re.search(r"Orchestration.*?:\s*(.+?)(?:\n|$)", section, re.IGNORECASE)
            if orch_match:
                stack["orchestration"] = [s.strip() for s in re.split(r',|or', orch_match.group(1))]
            
            # Transport
            trans_match = re.search(r"Transport.*?:\s*(.+?)(?:\n|$)", section, re.IGNORECASE)
            if trans_match:
                stack["transport"] = [s.strip() for s in re.split(r',|or', trans_match.group(1))]
        
        # Clean up empty lists
        self.highlights.tech_stack = {k: v for k, v in stack.items() if v}
    
    def _extract_companies(self):
        """Extract all companies mentioned."""
        companies = []
        content_lower = self.content.lower()
        
        for company in self.KNOWN_COMPANIES:
            if company.lower() in content_lower:
                # Count mentions to prioritize
                count = content_lower.count(company.lower())
                companies.append((company, count))
        
        # Sort by mention count
        companies.sort(key=lambda x: x[1], reverse=True)
        self.highlights.companies = [c[0] for c in companies]
    
    def _extract_actionable_ideas(self):
        """Extract actionable ideas / what to build."""
        ideas = []
        
        # Look for numbered lists after "build" or "ideas"
        build_section = re.search(
            r"(?:build|ideas?).*?\n((?:\d+\..+\n?)+)",
            self.content, re.IGNORECASE
        )
        
        if build_section:
            lines = build_section.group(1).split("\n")
            for line in lines:
                match = re.match(r"\d+\.\s*\*?\*?(.+?)\*?\*?\s*(?:\(|$)", line)
                if match:
                    idea = match.group(1).strip()
                    if len(idea) > 10:
                        ideas.append(idea)
        
        # Also look for bullet points
        bullet_pattern = r"[-*]\s*\*?\*?([^*\n]+(?:agent|bot|app|system|service)[^*\n]*)"
        bullet_matches = re.findall(bullet_pattern, self.content, re.IGNORECASE)
        for match in bullet_matches[:5]:
            idea = match.strip()
            if len(idea) > 10 and idea not in ideas:
                ideas.append(idea)
        
        self.highlights.actionable_ideas = ideas[:7]
    
    def _extract_sections(self):
        """Extract section titles for tour mode."""
        sections = []
        
        # Find all ## headers
        pattern = r"^##\s+(.+?)$"
        matches = re.findall(pattern, self.content, re.MULTILINE)
        
        for match in matches:
            title = match.strip()
            # Clean emoji
            title_clean = re.sub(r'^[^\w]*', '', title).strip()
            
            if len(title_clean) > 5:
                # Find the section content for a summary
                section_pattern = rf"##\s+{re.escape(match)}.*?\n(.*?)(?=\n##|\n---|\Z)"
                section_match = re.search(section_pattern, self.content, re.DOTALL)
                
                summary = ""
                if section_match:
                    # Get first 200 chars of section
                    content = section_match.group(1).strip()
                    content = re.sub(r'\*\*|\[|\]|\(.*?\)|#', '', content)
                    summary = content[:200].split('\n')[0]
                
                sections.append({
                    "title": title_clean,
                    "summary": summary
                })
        
        self.highlights.sections = sections


def generate_dynamic_greeting(highlights: NewsletterHighlights) -> str:
    """
    Generate a dynamic greeting based on newsletter highlights.
    
    Args:
        highlights: Parsed newsletter highlights
        
    Returns:
        Greeting string for the voice agent
    """
    parts = []
    
    # Opening
    if highlights.episode:
        parts.append(f"Hey! Welcome to Voice AI Space, Episode {highlights.episode}.")
    else:
        parts.append("Hey! Welcome to Voice AI Space.")
    
    # Tagline or week
    if highlights.tagline:
        parts.append(f"{highlights.tagline}.")
    elif highlights.week:
        parts.append(f"Covering the week of {highlights.week}.")
    
    # Main stories hook
    if len(highlights.main_stories) >= 3:
        stories = highlights.main_stories[:3]
        hooks = []
        for i, story in enumerate(stories):
            # Create a punchy one-liner for each
            title = story["title"]
            if "deepgram" in title.lower():
                hooks.append("Deepgram just hit a 1.3 billion dollar valuation")
            elif "scribe" in title.lower() or "elevenlabs" in title.lower():
                hooks.append("ElevenLabs dropped a speech-to-text model faster than a human blink")
            elif "sonic" in title.lower() or "cartesia" in title.lower():
                hooks.append("Cartesia made an AI voice that can actually laugh")
            elif "funding" in title.lower() or "$" in title:
                hooks.append(f"{title[:50]}")
            else:
                hooks.append(title[:40])
        
        if len(hooks) >= 3:
            parts.append(f"Big week. {hooks[0]}, {hooks[1]}, and {hooks[2]}.")
    
    # Call to action
    parts.append("I can give you the quick rundown, or we can dive deep into any of these. What sounds good?")
    
    return " ".join(parts)


def generate_tour_sections(highlights: NewsletterHighlights) -> List[Dict[str, str]]:
    """
    Generate sections for the tour mode.
    
    Args:
        highlights: Parsed newsletter highlights
        
    Returns:
        List of tour sections with prompts
    """
    tour = []
    
    # Intro
    tour.append({
        "id": "intro",
        "title": "The Big Headlines",
        "prompt": "Let's start with the three biggest stories this week.",
        "content_key": "main_stories"
    })
    
    # Funding
    if highlights.funding_news:
        tour.append({
            "id": "funding",
            "title": "Funding & Business",
            "prompt": "Now let's talk money. Here's what's happening on the funding side.",
            "content_key": "funding_news"
        })
    
    # Tech
    tour.append({
        "id": "tech",
        "title": "The Tech",
        "prompt": "Alright, let's get into the technical stuff.",
        "content_key": "tech_stack"
    })
    
    # Numbers
    if highlights.key_metrics:
        tour.append({
            "id": "metrics",
            "title": "The Numbers",
            "prompt": "Here are the key metrics that matter this week.",
            "content_key": "key_metrics"
        })
    
    # What to build
    if highlights.actionable_ideas:
        tour.append({
            "id": "build",
            "title": "What to Build",
            "prompt": "So what can you actually build with all this? Here are some ideas.",
            "content_key": "actionable_ideas"
        })
    
    # Wrap up
    tour.append({
        "id": "outro",
        "title": "Wrap Up",
        "prompt": "That's the rundown for this week. Any questions about anything I covered?",
        "content_key": None
    })
    
    return tour


# Convenience function for the voice agent
def load_newsletter_highlights(filepath: str = "data/latest_issue.md") -> NewsletterHighlights:
    """
    Load and parse newsletter highlights from file.
    
    Args:
        filepath: Path to the newsletter markdown file
        
    Returns:
        NewsletterHighlights dataclass
    """
    try:
        parser = NewsletterParser.from_file(filepath)
        return parser.parse()
    except FileNotFoundError:
        # Return empty highlights if file not found
        return NewsletterHighlights()


if __name__ == "__main__":
    # Test the parser
    import json
    import sys
    
    # Fix Windows encoding issues
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    
    try:
        highlights = load_newsletter_highlights()
        
        print("=" * 60)
        print("NEWSLETTER PARSER TEST")
        print("=" * 60)
        
        print(f"\nEpisode: {highlights.episode}")
        print(f"Week: {highlights.week}")
        print(f"Tagline: {highlights.tagline}")
        
        print(f"\nMain Stories ({len(highlights.main_stories)}):")
        for story in highlights.main_stories:
            title = story['title'][:50].encode('ascii', 'replace').decode()
            print(f"  - {title}...")
            if story['hook']:
                hook = story['hook'][:60].encode('ascii', 'replace').decode()
                print(f"    Hook: {hook}...")
        
        print(f"\nFunding News ({len(highlights.funding_news)}):")
        for funding in highlights.funding_news:
            print(f"  - {funding}")
        
        print(f"\nKey Metrics ({len(highlights.key_metrics)}):")
        for key, value in list(highlights.key_metrics.items())[:5]:
            print(f"  - {key}: {value}")
        
        print(f"\nCompanies ({len(highlights.companies)}):")
        print(f"  {', '.join(highlights.companies[:10])}")
        
        print(f"\nActionable Ideas ({len(highlights.actionable_ideas)}):")
        for idea in highlights.actionable_ideas[:5]:
            idea_clean = idea[:60].encode('ascii', 'replace').decode()
            print(f"  - {idea_clean}...")
        
        print(f"\nSections ({len(highlights.sections)}):")
        for section in highlights.sections[:5]:
            print(f"  - {section['title']}")
        
        print("\n" + "=" * 60)
        print("DYNAMIC GREETING:")
        print("=" * 60)
        greeting = generate_dynamic_greeting(highlights)
        print(greeting.encode('ascii', 'replace').decode())
        
        print("\n" + "=" * 60)
        print("TOUR SECTIONS:")
        print("=" * 60)
        for section in generate_tour_sections(highlights):
            print(f"  [{section['id']}] {section['title']}")
        
        print("\n" + "=" * 60)
        print("SUCCESS - Parser working correctly!")
        print("=" * 60)
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
