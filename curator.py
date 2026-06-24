"""
Voice AI Content Curator - Enhanced Version
Advanced filtering, categorization, and scoring for Voice AI content.

Features:
- Fine-grained categories (STT, TTS, Platforms, Research, etc.)
- Multi-factor relevance scoring
- Trend detection
- Competitive intelligence extraction
- Automatic tagging with confidence scores
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import Counter


class ContentCategory(Enum):
    """Fine-grained categories for Voice AI content."""
    # Core Voice AI
    STT = "Speech-to-Text"
    TTS = "Text-to-Speech"
    VOICE_AGENTS = "Voice Agents/Assistants"
    
    # Business
    FUNDING = "Funding/Investment"
    ACQUISITION = "Acquisition/M&A"
    PARTNERSHIP = "Partnership/Integration"
    
    # Technical
    RESEARCH = "Research/Papers"
    BENCHMARK = "Benchmarks/Comparisons"
    ARCHITECTURE = "Architecture/Infrastructure"
    
    # Product
    PRODUCT_LAUNCH = "Product Launch"
    OPEN_SOURCE = "Open Source Release"
    API_UPDATE = "API/SDK Update"
    
    # Market
    MARKET_ANALYSIS = "Market Analysis"
    USE_CASE = "Use Case/Case Study"
    
    # Other
    TUTORIAL = "Tutorial/Guide"
    OPINION = "Opinion/Analysis"
    UNCATEGORIZED = "Uncategorized"


class ContentPriority(Enum):
    """Priority levels for content."""
    BREAKING = 5      # Major news (funding, acquisition, major launch)
    HIGH = 4          # Important updates (new models, significant features)
    MEDIUM = 3        # Regular updates (minor releases, tutorials)
    LOW = 2           # Background content (opinion pieces, old news)
    NOISE = 1         # Likely irrelevant


@dataclass
class ContentItem:
    """Enhanced content item with richer metadata."""
    title: str
    url: str
    source: str
    published_date: datetime
    summary: str = ""
    category: ContentCategory = ContentCategory.UNCATEGORIZED
    secondary_categories: List[ContentCategory] = field(default_factory=list)
    relevance_score: float = 0.0
    priority: ContentPriority = ContentPriority.MEDIUM
    tags: List[str] = field(default_factory=list)
    
    # Enhanced metadata
    companies_mentioned: List[str] = field(default_factory=list)
    metrics_extracted: Dict[str, str] = field(default_factory=dict)
    sentiment: str = "neutral"  # positive, negative, neutral
    is_breaking_news: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "published_date": self.published_date.isoformat(),
            "summary": self.summary,
            "category": self.category.value,
            "secondary_categories": [c.value for c in self.secondary_categories],
            "relevance_score": self.relevance_score,
            "priority": self.priority.value,
            "tags": self.tags,
            "companies_mentioned": self.companies_mentioned,
            "metrics_extracted": self.metrics_extracted,
            "sentiment": self.sentiment,
            "is_breaking_news": self.is_breaking_news,
        }


class VoiceAICurator:
    """
    Enhanced curator for Voice AI content with multi-factor analysis.
    """
    
    # =========================================
    # KEYWORD DICTIONARIES
    # =========================================
    
    # Core Voice AI keywords with weights
    VOICE_AI_KEYWORDS = {
        # Core terms (highest weight)
        "voice ai": 4.0,
        "voice agent": 4.0,
        "voice agents": 4.0,
        "conversational ai": 3.5,
        "voice assistant": 3.0,
        "speech ai": 3.5,
        "audio ai": 3.5,
        
        # STT specific
        "speech-to-text": 3.5,
        "speech to text": 3.5,
        "stt": 2.5,
        "asr": 2.5,
        "automatic speech recognition": 3.5,
        "transcription": 2.0,
        "voice recognition": 2.5,
        "speech recognition": 3.0,
        "real-time transcription": 3.5,
        "streaming transcription": 3.0,
        
        # TTS specific
        "text-to-speech": 3.5,
        "text to speech": 3.5,
        "tts": 2.5,
        "speech synthesis": 3.5,
        "voice synthesis": 3.0,
        "voice generation": 3.0,
        "neural tts": 3.0,
        "zero-shot tts": 3.5,
        "zero shot tts": 3.5,
        
        # Major STT providers
        "deepgram": 3.5,
        "whisper": 3.0,
        "assemblyai": 3.0,
        "speechmatics": 3.0,
        "rev.ai": 2.5,
        "google speech": 2.5,
        "azure speech": 2.5,
        "gladia": 3.0,
        "soniox": 3.0,
        
        # Major TTS providers
        "elevenlabs": 3.5,
        "cartesia": 3.5,
        "playht": 3.0,
        "play.ht": 3.0,
        "resemble": 3.0,
        "murf": 2.5,
        "wellsaid": 2.5,
        "lovo": 2.5,
        "neets.ai": 3.0,
        "rime": 2.5,
        
        # Voice AI platforms/startups (EXPANDED)
        "pipecat": 3.5,
        "livekit": 3.5,
        "vocode": 3.5,
        "vapi": 3.5,
        "vapi.ai": 3.5,
        "retell": 3.5,
        "retell ai": 3.5,
        "retell.ai": 3.5,
        "bolna": 3.5,
        "ringg": 3.5,
        "hume ai": 3.5,
        "hume.ai": 3.5,
        "bland ai": 3.0,
        "bland.ai": 3.0,
        "synthflow": 3.0,
        "hamming": 3.5,
        "hamming.ai": 3.5,
        "voiceflow": 3.0,
        "voiceglow": 3.0,
        "play.ai": 3.0,
        "sarvam": 3.5,
        "sarvam ai": 3.5,
        "smallest.ai": 3.5,
        "smallest ai": 3.5,
        "sindarin": 3.0,
        "parloa": 3.0,
        "cognigy": 2.5,
        "kore.ai": 2.5,
        "soundhound": 3.0,
        "cerence": 2.5,
        
        # Models (EXPANDED)
        "scribe": 3.0,           # ElevenLabs STT
        "sonic": 3.0,            # Cartesia TTS
        "sonic-2": 3.5,          # Cartesia
        "nemotron": 3.0,         # NVIDIA
        "nova-3": 3.0,           # Deepgram
        "nova-2": 2.5,           # Deepgram
        "nova 3": 3.0,
        "nova 2": 2.5,
        "aura": 2.5,             # Deepgram TTS
        "aura-2": 3.0,           # Deepgram TTS
        "flux": 2.5,             # Deepgram conversational STT
        "xtts": 2.5,
        "xtts-v2": 3.0,
        "bark": 2.5,
        "tortoise": 2.5,
        "coqui": 2.5,
        "parler-tts": 2.5,
        "fish speech": 3.0,
        "fish-speech": 3.0,
        "sesame": 3.0,
        "sesame csm": 3.5,       # NEW: Character voice model
        "moshi": 3.0,
        "kokoro": 3.0,
        "pheme": 2.0,
        "metavoice": 2.5,
        "styletts": 2.5,
        "styletts2": 3.0,
        "valle": 2.5,
        "valle-x": 3.0,
        "naturalspeech": 2.5,
        "naturalspeech3": 3.0,
        "cosyvoice": 3.0,        # NEW: Alibaba
        "f5-tts": 3.0,           # NEW
        "maskgct": 3.0,          # NEW
        "e2 tts": 3.0,           # NEW
        "voicecraft": 3.0,       # NEW
        "mars5": 3.0,            # NEW: Camb AI
        
        # Audio LLMs (NEW CATEGORY)
        "qwen2-audio": 3.5,
        "qwen-audio": 3.0,
        "qwen3-audio": 3.5,       # NEW 2026
        "salmonn": 3.0,
        "wavllm": 3.0,
        "audiogpt": 3.0,
        "speechgpt": 3.0,
        "llama-omni": 3.5,
        "mini-omni": 3.0,
        "mini-omni2": 3.5,        # NEW 2026
        "audio flamingo": 2.5,
        "pengi": 2.5,
        "ultravox": 3.5,          # NEW: Fixie AI
        "moshi": 3.5,             # Kyutai
        "hertz-dev": 3.0,         # NEW 2026
        
        # Speech-to-Speech / Realtime (NEW 2025-2026)
        "speech-to-speech": 3.5,
        "s2s": 2.5,
        "grok realtime": 3.5,
        "grok voice": 3.5,
        "gemini live": 3.5,
        "gemini realtime": 3.5,
        
        # Technical terms
        "latency": 2.0,
        "real-time": 2.0,
        "realtime": 2.0,
        "streaming": 1.8,
        "webrtc": 2.5,
        "sip": 2.0,
        "sip trunking": 2.5,
        "telephony": 2.0,
        "voice pipeline": 3.0,
        "voice activity detection": 2.5,
        "vad": 2.0,
        "turn-taking": 2.5,
        "interruption handling": 3.0,
        "interruption": 2.0,
        "barge-in": 2.5,
        "voice cloning": 3.0,
        "voice clone": 3.0,
        "emotional tts": 3.0,
        "expressive tts": 3.0,
        "prosody": 2.5,
        "prosody control": 3.0,
        "state space model": 2.0,
        "ssm": 1.5,
        "mamba": 2.0,            # SSM architecture
        "end-to-end": 2.0,
        "e2e": 1.5,
        "wer": 2.0,              # Word Error Rate
        "word error rate": 2.5,
        "first byte latency": 3.0,
        "time to first byte": 2.5,
        "ttfb": 2.0,
        "p95 latency": 2.5,
        "mos score": 2.0,        # Mean Opinion Score
        "diarization": 2.5,
        "speaker diarization": 3.0,
        "speaker identification": 2.5,
        "endpointing": 2.5,
        
        # Infrastructure
        "daily.co": 2.5,
        "daily": 2.0,
        "twilio": 2.0,
        "vonage": 2.0,
        "agora": 2.0,
        "100ms": 2.5,
        "signalwire": 2.5,
        "telnyx": 2.5,
        
        # Related AI (EXPANDED)
        "multimodal": 1.5,
        "omni model": 2.5,
        "audio llm": 2.5,
        "speech llm": 2.5,
        "gpt-4o": 2.0,
        "gpt-4o audio": 3.0,
        "gpt-4o-audio": 3.0,
        "gemini audio": 2.5,
        "gemini 2.0": 2.0,
        "openai realtime": 3.5,
        "openai realtime api": 4.0,
        "realtime api": 3.0,
        "advanced voice mode": 3.0,
        "native audio": 2.5,
        "audio turing test": 3.0,
        
        # Business/Market terms
        "contact center": 2.5,
        "call center": 2.5,
        "ivr": 2.0,
        "interactive voice": 2.5,
        "voice commerce": 3.0,
        "voice search": 2.0,
        "voice interface": 2.5,
        "voice-first": 3.0,
        "voice ux": 2.5,
        "conversational ux": 2.5,
        "voice automation": 3.0,
        "phone agent": 3.0,
        "ai calling": 3.0,
        "ai phone": 3.0,
        "outbound calling": 2.5,
        "inbound calling": 2.5,
    }
    
    # Noise keywords (negative weights)
    NOISE_KEYWORDS = {
        "cryptocurrency": -3.0,
        "blockchain": -3.0,
        "nft": -3.0,
        "web3": -2.0,
        "metaverse": -2.0,
        "gaming console": -2.0,
        "playstation": -3.0,
        "xbox": -3.0,
        "nintendo": -3.0,
    }
    
    # Category detection patterns
    CATEGORY_PATTERNS = {
        ContentCategory.FUNDING: [
            r"\$\d+[MBK]?\s*(million|billion)?",
            r"raised", r"funding", r"series [a-z]", r"seed round",
            r"valuation", r"investment", r"venture", r"investors",
        ],
        ContentCategory.ACQUISITION: [
            r"acquir", r"acquisition", r"bought", r"merger", r"m&a",
        ],
        ContentCategory.PARTNERSHIP: [
            r"partner", r"integrat", r"collaborat", r"joins forces",
        ],
        ContentCategory.PRODUCT_LAUNCH: [
            r"launch", r"announc", r"introduc", r"releas", r"unveil",
            r"now available", r"just dropped", r"ships",
        ],
        ContentCategory.OPEN_SOURCE: [
            r"open.?source", r"github", r"apache", r"mit license",
            r"hugging.?face", r"weights", r"checkpoint",
        ],
        ContentCategory.RESEARCH: [
            r"paper", r"arxiv", r"research", r"study", r"findings",
            r"experiment", r"evaluation", r"ablation",
        ],
        ContentCategory.BENCHMARK: [
            r"benchmark", r"comparison", r"vs\.?", r"versus",
            r"outperform", r"state.?of.?the.?art", r"sota",
        ],
        ContentCategory.TUTORIAL: [
            r"tutorial", r"guide", r"how to", r"step.?by.?step",
            r"getting started", r"walkthrough",
        ],
        ContentCategory.USE_CASE: [
            r"use case", r"case study", r"implementation",
            r"production", r"deployed", r"in production",
        ],
    }
    
    # Companies to track for competitive intelligence
    TRACKED_COMPANIES = {
        # STT
        "deepgram": "STT",
        "assemblyai": "STT",
        "speechmatics": "STT",
        "rev.ai": "STT",
        "gladia": "STT",
        "soniox": "STT",
        
        # TTS
        "elevenlabs": "TTS",
        "cartesia": "TTS",
        "playht": "TTS",
        "play.ht": "TTS",
        "resemble": "TTS",
        "coqui": "TTS",
        "neets": "TTS",
        "rime": "TTS",
        
        # Voice Agent Platforms
        "pipecat": "Platform",
        "livekit": "Platform",
        "vocode": "Platform",
        "vapi": "Platform",
        "retell": "Platform",
        "bolna": "Platform",
        "ringg": "Platform",
        "hume": "Platform",
        "bland": "Platform",
        "synthflow": "Platform",
        "hamming": "Platform",
        "voiceflow": "Platform",
        "voiceglow": "Platform",
        "sindarin": "Platform",
        "parloa": "Platform",
        
        # India Voice AI (hot market)
        "sarvam": "India",
        "smallest": "India",
        "krutrim": "India",
        "bhashini": "India",      # NEW: Indian govt voice AI
        
        # China Voice AI (emerging)
        "minimax": "China",       # NEW
        "zhipu": "China",         # NEW
        "stepfun": "China",       # NEW
        
        # Europe Voice AI
        "mistral": "Europe",      # NEW: French AI
        "kyutai": "Europe",       # NEW: French (Moshi)
        "synthesia": "Europe",    # NEW: UK
        
        # Communication Infra
        "daily": "Infrastructure",
        "twilio": "Infrastructure",
        "vonage": "Infrastructure",
        "agora": "Infrastructure",
        "signalwire": "Infrastructure",
        "telnyx": "Infrastructure",
        
        # Big Tech
        "openai": "Big Tech",
        "google": "Big Tech",
        "microsoft": "Big Tech",
        "amazon": "Big Tech",
        "nvidia": "Big Tech",
        "meta": "Big Tech",
        "apple": "Big Tech",
        "anthropic": "Big Tech",
        "alibaba": "Big Tech",
        "baidu": "Big Tech",
        
        # Hardware/Edge
        "soundhound": "Hardware",
        "cerence": "Hardware",
        "nuance": "Hardware",
    }
    
    # Breaking news indicators
    BREAKING_INDICATORS = [
        r"breaking", r"just (announced|released|dropped|raised)",
        r"exclusive", r"\$\d+[MB]", r"billion", r"acquired",
        r"shuts down", r"pivots", r"lays off",
    ]
    
    # =========================================
    # INITIALIZATION
    # =========================================
    
    def __init__(
        self,
        min_relevance_score: float = 2.0,
        enable_sentiment: bool = True,
        enable_metrics_extraction: bool = True
    ):
        """
        Initialize the curator.
        
        Args:
            min_relevance_score: Minimum relevance score to include
            enable_sentiment: Enable sentiment analysis
            enable_metrics_extraction: Enable metric extraction
        """
        self.min_relevance_score = min_relevance_score
        self.enable_sentiment = enable_sentiment
        self.enable_metrics_extraction = enable_metrics_extraction
    
    # =========================================
    # SCORING
    # =========================================
    
    def calculate_relevance_score(self, text: str) -> Tuple[float, List[str]]:
        """
        Calculate relevance score with matched keywords.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (score, matched_keywords)
        """
        text_lower = text.lower()
        score = 0.0
        matched = []
        
        # Keyword matching
        for keyword, weight in self.VOICE_AI_KEYWORDS.items():
            if keyword in text_lower:
                score += weight
                matched.append(keyword)
        
        # Noise penalty
        for keyword, weight in self.NOISE_KEYWORDS.items():
            if keyword in text_lower:
                score += weight  # negative
        
        # Boost for multiple Voice AI terms
        if len(matched) >= 3:
            score *= 1.2
        if len(matched) >= 5:
            score *= 1.3
        
        return (round(score, 2), matched)
    
    def determine_priority(self, item: ContentItem) -> ContentPriority:
        """Determine content priority based on multiple factors."""
        text = f"{item.title} {item.summary}".lower()
        
        # Check for breaking news indicators
        for pattern in self.BREAKING_INDICATORS:
            if re.search(pattern, text, re.IGNORECASE):
                item.is_breaking_news = True
                return ContentPriority.BREAKING
        
        # Funding/acquisition = high priority
        if item.category in [ContentCategory.FUNDING, ContentCategory.ACQUISITION]:
            return ContentPriority.HIGH
        
        # Product launches from major companies
        if item.category == ContentCategory.PRODUCT_LAUNCH:
            major_companies = ["openai", "google", "elevenlabs", "deepgram", "cartesia"]
            if any(c in text for c in major_companies):
                return ContentPriority.HIGH
        
        # High relevance score
        if item.relevance_score >= 8:
            return ContentPriority.HIGH
        elif item.relevance_score >= 5:
            return ContentPriority.MEDIUM
        else:
            return ContentPriority.LOW
    
    # =========================================
    # CATEGORIZATION
    # =========================================
    
    def categorize_content(self, item: ContentItem) -> Tuple[ContentCategory, List[ContentCategory]]:
        """
        Categorize content with primary and secondary categories.
        
        Returns:
            Tuple of (primary_category, secondary_categories)
        """
        text = f"{item.title} {item.summary}".lower()
        category_scores = Counter()
        
        # Pattern matching
        for category, patterns in self.CATEGORY_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    category_scores[category] += 1
        
        # STT vs TTS detection
        stt_terms = ["stt", "speech-to-text", "transcription", "asr", "recognition"]
        tts_terms = ["tts", "text-to-speech", "synthesis", "voice generation", "voice clone"]
        
        stt_count = sum(1 for t in stt_terms if t in text)
        tts_count = sum(1 for t in tts_terms if t in text)
        
        if stt_count > tts_count and stt_count > 0:
            category_scores[ContentCategory.STT] += stt_count * 2
        elif tts_count > stt_count and tts_count > 0:
            category_scores[ContentCategory.TTS] += tts_count * 2
        
        # Voice agent detection
        agent_terms = ["voice agent", "voice assistant", "conversational", "voice bot"]
        if any(t in text for t in agent_terms):
            category_scores[ContentCategory.VOICE_AGENTS] += 3
        
        # Determine primary and secondary categories
        if not category_scores:
            return (ContentCategory.UNCATEGORIZED, [])
        
        sorted_categories = category_scores.most_common()
        primary = sorted_categories[0][0]
        secondary = [cat for cat, _ in sorted_categories[1:3] if _ > 0]
        
        return (primary, secondary)
    
    # =========================================
    # EXTRACTION
    # =========================================
    
    def extract_companies(self, text: str) -> List[str]:
        """Extract mentioned companies from text."""
        text_lower = text.lower()
        found = []
        
        for company in self.TRACKED_COMPANIES.keys():
            if company in text_lower:
                found.append(company.title())
        
        return list(set(found))
    
    def extract_metrics(self, text: str) -> Dict[str, str]:
        """Extract key metrics from text."""
        metrics = {}
        
        # Money amounts
        money_match = re.search(r"\$(\d+(?:\.\d+)?)\s*(million|billion|M|B|K)?", text, re.IGNORECASE)
        if money_match:
            amount = money_match.group(1)
            unit = money_match.group(2) or ""
            metrics["funding"] = f"${amount}{unit.upper() if unit else ''}"
        
        # Latency
        latency_match = re.search(r"(\d+)\s*(?:ms|milliseconds?)", text, re.IGNORECASE)
        if latency_match:
            metrics["latency"] = f"{latency_match.group(1)}ms"
        
        # Percentages
        percent_match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
        if percent_match:
            metrics["percentage"] = f"{percent_match.group(1)}%"
        
        # Languages
        lang_match = re.search(r"(\d+)\+?\s*languages?", text, re.IGNORECASE)
        if lang_match:
            metrics["languages"] = lang_match.group(1)
        
        # Accuracy/WER
        accuracy_match = re.search(r"(\d+(?:\.\d+)?)\s*%?\s*(?:accuracy|wer)", text, re.IGNORECASE)
        if accuracy_match:
            metrics["accuracy"] = f"{accuracy_match.group(1)}%"
        
        return metrics
    
    def analyze_sentiment(self, text: str) -> str:
        """Simple sentiment analysis based on keywords."""
        text_lower = text.lower()
        
        positive_words = [
            "breakthrough", "revolutionary", "impressive", "amazing",
            "fastest", "best", "leading", "innovative", "growth",
            "success", "milestone", "achievement", "record",
        ]
        
        negative_words = [
            "shutdown", "layoff", "fails", "problem", "issue",
            "concern", "decline", "struggle", "controversy",
            "lawsuit", "breach", "hack",
        ]
        
        positive_count = sum(1 for w in positive_words if w in text_lower)
        negative_count = sum(1 for w in negative_words if w in text_lower)
        
        if positive_count > negative_count + 1:
            return "positive"
        elif negative_count > positive_count + 1:
            return "negative"
        return "neutral"
    
    def extract_tags(self, text: str, matched_keywords: List[str]) -> List[str]:
        """Generate tags from matched keywords."""
        # Use matched keywords as base
        tags = [kw for kw in matched_keywords if len(kw) > 3]
        
        # Add company tags
        for company in self.TRACKED_COMPANIES.keys():
            if company in text.lower() and company not in tags:
                tags.append(company)
        
        # Deduplicate and limit
        return list(set(tags))[:8]
    
    # =========================================
    # MAIN CURATION
    # =========================================
    
    def curate(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Curate a list of content items with full analysis.
        
        Args:
            items: Raw list of content items
            
        Returns:
            Curated and enriched list of items
        """
        curated_items = []
        
        for item in items:
            text = f"{item.title} {item.summary}"
            
            # Calculate relevance
            score, matched_keywords = self.calculate_relevance_score(text)
            item.relevance_score = score
            
            # Skip if not relevant enough
            if item.relevance_score < self.min_relevance_score:
                continue
            
            # Categorize
            primary_cat, secondary_cats = self.categorize_content(item)
            item.category = primary_cat
            item.secondary_categories = secondary_cats
            
            # Extract tags
            item.tags = self.extract_tags(text, matched_keywords)
            
            # Extract companies
            item.companies_mentioned = self.extract_companies(text)
            
            # Extract metrics
            if self.enable_metrics_extraction:
                item.metrics_extracted = self.extract_metrics(text)
            
            # Analyze sentiment
            if self.enable_sentiment:
                item.sentiment = self.analyze_sentiment(text)
            
            # Determine priority
            item.priority = self.determine_priority(item)
            
            curated_items.append(item)
        
        # Sort by priority first, then relevance
        curated_items.sort(
            key=lambda x: (x.priority.value, x.relevance_score),
            reverse=True
        )
        
        return curated_items
    
    def filter_by_date(
        self,
        items: List[ContentItem],
        days: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[ContentItem]:
        """Filter items by date range."""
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
    
    def generate_summary(self, items: List[ContentItem]) -> Dict[str, Any]:
        """Generate a comprehensive summary of curated content."""
        if not items:
            return {"total_items": 0}
        
        by_category = {}
        by_priority = {}
        all_companies = []
        all_metrics = {}
        
        for item in items:
            # Category counts
            cat_name = item.category.value
            by_category[cat_name] = by_category.get(cat_name, 0) + 1
            
            # Priority counts
            pri_name = item.priority.name
            by_priority[pri_name] = by_priority.get(pri_name, 0) + 1
            
            # Companies
            all_companies.extend(item.companies_mentioned)
            
            # Metrics
            all_metrics.update(item.metrics_extracted)
        
        return {
            "total_items": len(items),
            "by_category": by_category,
            "by_priority": by_priority,
            "date_range": {
                "earliest": min(item.published_date for item in items).isoformat(),
                "latest": max(item.published_date for item in items).isoformat(),
            },
            "top_companies": Counter(all_companies).most_common(10),
            "top_tags": self._get_top_tags(items, top_n=15),
            "metrics_found": all_metrics,
            "avg_relevance": round(sum(item.relevance_score for item in items) / len(items), 2),
            "breaking_news_count": sum(1 for item in items if item.is_breaking_news),
            "sentiment_breakdown": {
                "positive": sum(1 for item in items if item.sentiment == "positive"),
                "negative": sum(1 for item in items if item.sentiment == "negative"),
                "neutral": sum(1 for item in items if item.sentiment == "neutral"),
            }
        }
    
    def _get_top_tags(self, items: List[ContentItem], top_n: int = 10) -> List[Dict[str, Any]]:
        """Get most common tags across all items."""
        tag_counts = Counter()
        for item in items:
            tag_counts.update(item.tags)
        
        return [{"tag": tag, "count": count} for tag, count in tag_counts.most_common(top_n)]


# =========================================
# EXPORT FUNCTIONS
# =========================================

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
            "priority", "relevance_score", "tags", "companies_mentioned",
            "sentiment", "summary"
        ])
        writer.writeheader()
        
        for item in items:
            row = item.to_dict().copy()
            row["tags"] = ", ".join(row["tags"])
            row["companies_mentioned"] = ", ".join(row["companies_mentioned"])
            row["priority"] = item.priority.name
            del row["secondary_categories"]
            del row["metrics_extracted"]
            del row["is_breaking_news"]
            writer.writerow(row)


def export_for_newsletter(items: List[ContentItem], filepath: str):
    """Export items in a format optimized for newsletter generation."""
    import json
    
    # Group by category
    by_category = {}
    for item in items:
        cat = item.category.value
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append({
            "title": item.title,
            "url": item.url,
            "summary": item.summary[:300],
            "companies": item.companies_mentioned,
            "metrics": item.metrics_extracted,
            "priority": item.priority.name,
        })
    
    output = {
        "generated_at": datetime.now().isoformat(),
        "total_items": len(items),
        "breaking_news": [
            item.to_dict() for item in items if item.is_breaking_news
        ][:5],
        "by_category": by_category,
        "top_companies": list(set(
            company for item in items for company in item.companies_mentioned
        ))[:15],
    }
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
