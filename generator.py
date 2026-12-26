"""
Voice AI Newsletter Generator - Enhanced Edition
Uses LLM to draft newsletters following the Shubham Saboo / Unwind AI style.

Features:
- Multiple output templates (newsletter, tweet thread, email, podcast script)
- Audio generation via Cartesia or ElevenLabs TTS
- Multi-language support (EN/FR)
- Batch generation for different formats
"""

import os
import io
import json
from typing import List, Dict, Any, Optional, Literal
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from dotenv import load_dotenv

from curator import ContentItem, ContentCategory

# Load environment variables
load_dotenv()


# ============================================================
# OUTPUT TEMPLATES
# ============================================================

class OutputFormat(Enum):
    """Available output formats for generated content."""
    NEWSLETTER = "newsletter"      # Full newsletter (Unwind AI style)
    DAILY_UNWIND = "daily_unwind"  # Daily Unwind exact format (Shubham Saboo)
    TWEET_THREAD = "tweet_thread"  # Twitter/X thread (5-10 tweets)
    EMAIL_DIGEST = "email_digest"  # Short email summary
    PODCAST_SCRIPT = "podcast_script"  # Audio-ready script
    LINKEDIN_POST = "linkedin_post"  # LinkedIn long-form post
    EXECUTIVE_BRIEF = "executive_brief"  # C-level summary


@dataclass
class GenerationConfig:
    """Configuration for content generation."""
    format: OutputFormat = OutputFormat.NEWSLETTER
    language: str = "en"  # "en" or "fr"
    length: str = "medium"  # "short", "medium", "long"
    tone: str = "builder"  # "builder", "analyst", "casual"
    include_code: bool = True
    include_metrics: bool = True
    focus_area: Optional[str] = None
    week_override: Optional[str] = None  # Force specific week date (e.g., "January 12-19, 2025")
    episode_override: Optional[int] = None  # Force specific episode number


# Template prompts for each format
TEMPLATES = {
    OutputFormat.NEWSLETTER: {
        "system": """You are a newsletter writer for "Voice AI Space" following Shubham Saboo / Unwind AI style.

## SHUBHAM SABOO STYLE MASTERY:

### Hook Engineering (Pattern Interrupt + Specificity + Authority):
BAD: "How to build voice agents"
GOOD: "Voice agents are too slow. Here is the 150ms budget nobody talks about."

### The Unwind Flow:
🎯 The Problem → 💡 The Insight → 🛠️ The Solution → 📦 The Blueprint → 🎁 The Takeaway

### Non-Negotiable Rules:
1. Follow the Unwind Flow exactly (Problem → Insight → Solution → Blueprint → Takeaway)
2. Every paragraph MAX 3 lines
3. Bold the key insight in each section
4. Use specific numbers and version numbers
5. Include actionable takeaways
6. Write like a builder talking to builders

{style_guide}""",

        "user": """Here's curated content to synthesize:

{content}

Write a newsletter issue ({length_guidance}) following Unwind AI style.
{focus_area}

Include:
- Punchy opening hook (pattern interrupt)
- The Unwind Flow: Problem → Insight → Solution → Blueprint → Takeaway  
- Key developments with specific numbers and metrics
- Builder-focused takeaways (actionable)
- What to watch next week

Focus on Voice AI: STT, TTS, voice agents, conversational AI, latency optimization."""
    },
    
    OutputFormat.DAILY_UNWIND: {
        "system": """You are the writer of "Voice AI Space" newsletter, Episode #[NUMBER].
You write EXACTLY like Shubham Saboo's Daily Unwind newsletter, merged with Voice AI Space's cosmic theme.

## THE VOICE AI SPACE × DAILY UNWIND FORMULA

### NEWSLETTER STRUCTURE (MUST FOLLOW):

```
# 🎙️🚀 Voice AI Space - Issue #[NUMBER]
## [PUNCHY TAGLINE WITH SPECIFIC METRIC OR CLAIM]

Week of [DATE RANGE]

[HOOK: 2-3 sentences, pattern interrupt, specific numbers]

---

### 🔥 Top 5 Highlights (TL;DR)
1. [Company/Tool]: [Key metric/claim]
2. [Company/Tool]: [Key metric/claim]
3. [Company/Tool]: [Key metric/claim]
4. [Company/Tool]: [Key metric/claim]
5. [Company/Tool]: [Key metric/claim]

---

## 1. [MAIN STORY TITLE]

🎯 **The Problem:**
[What's broken, 2-3 lines max]

💡 **The Insight:**
[The "aha" moment, bold the key phrase]

🛠️ **The Solution:**
[Tool/API/Architecture that solves it]

📦 **The Blueprint:**
[Actual code snippet or architecture diagram]

🎁 **The Takeaway:**
[Actionable next step for builders]

[Repeat for 3-5 main stories]

---

## 💰 Funding Radar
| Company | Amount | Valuation | Lead | What They Do |
|---------|--------|-----------|------|--------------|
| [Data] | [Data] | [Data] | [Data] | [Data] |

---

## ⚡ Quick Bites
- **[Tool/Company]**: [One-liner with metric]
- **[Tool/Company]**: [One-liner with metric]
- **[Tool/Company]**: [One-liner with metric]

---

## 🛠️ Tools of the Week
- **STT**: [Top pick with reason]
- **TTS**: [Top pick with reason]
- **Orchestration**: [Top pick with reason]

---

## 🔮 What to Watch Next Week
- [Prediction 1]
- [Prediction 2]
- [Prediction 3]

---

*End of transmission. See you next week, voice builders.* 🚀🎙️
```

### VOICE AI SPACE THEME (Subtle Space Metaphors):
- "Mission Briefing" for intro
- "Radar Blips" for quick updates
- "End of Transmission" for sign-off
- Space emojis: 🚀 🛸 🌌 🛰️ (paired with voice emojis 🎙️ 🔊 💬)

### HOOK PATTERNS (Use One):
1. "Voice agents are too slow. Here's the 150ms budget nobody talks about."
2. "[Company] just hit $[X]B valuation. Here's what it means for voice builders."
3. "Everyone's building voice agents wrong. Here's why."
4. "The [X] vs [Y] debate is over. Winner: [Z] with [metric]."

### WRITING RULES:
1. Every paragraph MAX 3 lines
2. Bold the **key insight** in each section
3. Use specific numbers: "$130M", "1.3B valuation", "<150ms", "90+ languages"
4. Every claim needs a "why": "Cartesia > ElevenLabs for real-time. Why? 100ms vs 400ms TTFB."
5. Code snippets are REQUIRED in Blueprint sections
6. Tables for comparisons and funding
7. Builder-to-builder tone ("Here's what I learned...")

{style_guide}""",

        "user": """Generate a complete Voice AI Space newsletter issue from this curated content:

{content}

Requirements:
- Length: {length_guidance}
- Follow the EXACT structure from the system prompt
- Include ALL sections: Highlights, Main Stories (3-5), Funding, Quick Bites, Tools, What to Watch
- Use specific numbers and metrics from the content
- Include at least one code snippet or architecture example
- Voice AI Space theme (space metaphors, emoji pairs)
- Shubham Saboo style (Problem → Insight → Solution → Blueprint → Takeaway)
{focus_area}

Make it punchy, technical, and actionable. Write like a builder talking to builders."""
    }
}

LENGTH_GUIDANCE = {
    "short": "800-1200 words, focus on top 3-5 items, concise Quick Bites",
    "medium": "1500-2000 words, cover 5-8 key items, full Daily Unwind structure",
    "long": "2000-2500 words, comprehensive coverage of 8-12 items, detailed Key Highlights"
}


# ============================================================
# LLM PROVIDERS
# ============================================================

# Try to import LLM providers
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


# ============================================================
# AUDIO GENERATION
# ============================================================

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False


class AudioGenerator:
    """Generate audio from text using TTS APIs."""
    
    def __init__(self, provider: str = "cartesia"):
        """
        Initialize audio generator.
        
        Args:
            provider: "cartesia" or "elevenlabs"
        """
        self.provider = provider
        
        if provider == "cartesia":
            self.api_key = os.getenv("CARTESIA_API_KEY")
            self.voice_id = os.getenv("CARTESIA_VOICE_ID", "79a125e8-cd45-4c13-8a67-188112f4dd22")
            self.api_url = "https://api.cartesia.ai/tts/bytes"
        elif provider == "elevenlabs":
            self.api_key = os.getenv("ELEVENLABS_API_KEY")
            self.voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Default: Rachel
            self.api_url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        else:
            raise ValueError(f"Unknown TTS provider: {provider}")
        
        if not self.api_key:
            raise ValueError(f"{provider.upper()}_API_KEY not found in environment")
    
    def generate(self, text: str, output_path: str, voice_id: Optional[str] = None) -> str:
        """
        Generate audio file from text.
        
        Args:
            text: Text to synthesize
            output_path: Where to save the audio file
            voice_id: Optional voice ID override
            
        Returns:
            Path to generated audio file
        """
        if not HTTPX_AVAILABLE:
            raise ImportError("httpx not available. Install with: pip install httpx")
        
        voice = voice_id or self.voice_id
        
        if self.provider == "cartesia":
            return self._generate_cartesia(text, output_path, voice)
        elif self.provider == "elevenlabs":
            return self._generate_elevenlabs(text, output_path, voice)
    
    def _generate_cartesia(self, text: str, output_path: str, voice_id: str) -> str:
        """Generate audio using Cartesia API."""
        headers = {
            "X-API-Key": self.api_key,
            "Cartesia-Version": "2024-06-10",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model_id": "sonic-english",
            "transcript": text,
            "voice": {
                "mode": "id",
                "id": voice_id
            },
            "output_format": {
                "container": "mp3",
                "encoding": "mp3",
                "sample_rate": 44100
            }
        }
        
        with httpx.Client(timeout=120.0) as client:
            response = client.post(self.api_url, json=payload, headers=headers)
            response.raise_for_status()
            
            # Save audio bytes
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(response.content)
        
        return output_path
    
    def _generate_elevenlabs(self, text: str, output_path: str, voice_id: str) -> str:
        """Generate audio using ElevenLabs API."""
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "text": text,
            "model_id": "eleven_turbo_v2_5",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            # Save audio bytes
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(response.content)
        
        return output_path


# ============================================================
# NEWSLETTER GENERATOR
# ============================================================

class NewsletterGenerator:
    """Generates newsletters and multi-format content from curated content using LLM."""
    
    # Default output directory for auto-bridge with agent.py
    OUTPUT_DIR = Path("data")
    LATEST_ISSUE_PATH = OUTPUT_DIR / "latest_issue.md"
    
    # Model configurations
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')  # Free tier, huge context window
    CLAUDE_MODEL = "claude-sonnet-5-6"
    OPENAI_MODEL = "gpt-4o-mini"  # Fast, cheap, and effective
    
    def __init__(self, llm_provider: str = "openai", model_name: Optional[str] = None):
        """
        Initialize the generator.
        
        Args:
            llm_provider: "gemini" (free, recommended), "anthropic", or "openai"
            model_name: Optional custom model name (overrides defaults)
        """
        self.llm_provider = llm_provider
        
        # Ensure output directory exists
        self.OUTPUT_DIR.mkdir(exist_ok=True)
        
        if llm_provider == "gemini":
            if not GEMINI_AVAILABLE:
                raise ImportError("Google Generative AI library not installed. Run: pip install google-generativeai")
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found in environment")
            genai.configure(api_key=api_key)
            model = model_name or self.GEMINI_MODEL
            self.model = genai.GenerativeModel(model)
        
        elif llm_provider == "anthropic":
            if not ANTHROPIC_AVAILABLE:
                raise ImportError("Anthropic library not installed. Run: pip install anthropic")
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not found in environment")
            self.client = Anthropic(api_key=api_key)
            self.model_name = model_name or self.CLAUDE_MODEL
        
        elif llm_provider == "openai":
            if not OPENAI_AVAILABLE:
                raise ImportError("OpenAI library not installed. Run: pip install openai")
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment")
            self.client = OpenAI(api_key=api_key)
            self.model_name = model_name or self.OPENAI_MODEL
        
        else:
            raise ValueError(f"Unknown LLM provider: {llm_provider}")
        
        # Load style guide
        self.style_guide = self._load_style_guide()
        
        # Audio generator (lazy init)
        self._audio_generator = None
    
    def _load_style_guide(self) -> str:
        """Load the style.md file."""
        style_path = Path(__file__).parent / "style.md"
        if style_path.exists():
            with open(style_path, "r", encoding="utf-8") as f:
                return f.read()
        return ""
    
    def _format_content_for_llm(self, items: List[ContentItem]) -> str:
        """Format curated content for LLM consumption."""
        
        sections = {cat: [] for cat in ContentCategory}
        for item in items:
            sections[item.category].append(item)
        
        formatted = "# CURATED CONTENT\n\n"
        
        for category, category_items in sections.items():
            if not category_items:
                continue
            
            formatted += f"## {category.value}\n\n"
            
            for item in category_items[:15]:  # Limit to top 15 per category
                formatted += f"### {item.title}\n"
                formatted += f"- **Source**: {item.source}\n"
                formatted += f"- **URL**: {item.url}\n"
                formatted += f"- **Date**: {item.published_date.strftime('%Y-%m-%d')}\n"
                formatted += f"- **Relevance**: {item.relevance_score:.2f}\n"
                if item.tags:
                    formatted += f"- **Tags**: {', '.join(item.tags)}\n"
                if item.summary:
                    formatted += f"- **Summary**: {item.summary}\n"
                formatted += "\n"
        
        return formatted
    
    def _call_llm(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        """Call the configured LLM provider."""
        try:
            if self.llm_provider == "gemini":
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                response = self.model.generate_content(full_prompt)
                return response.text
            
            elif self.llm_provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model_name,
                    max_tokens=max_tokens + 8000,  # thinking tokens count against max_tokens
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}]
                )
                # the first block can be a thinking block: keep the text blocks only
                text = "".join(b.text for b in response.content if b.type == "text")
                if not text:
                    raise RuntimeError(f"no text returned (stop_reason: {response.stop_reason})")
                return text
            
            elif self.llm_provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
        
        except Exception as e:
            raise RuntimeError(f"Error calling {self.llm_provider}: {str(e)}") from e
    
    def generate(
        self,
        items: List[ContentItem],
        config: Optional[GenerationConfig] = None
    ) -> str:
        """
        Generate content in the specified format.
        
        Args:
            items: List of curated content items
            config: Generation configuration (defaults to newsletter)
            
        Returns:
            Generated content string
        """
        config = config or GenerationConfig()
        
        # Get template for format (DAILY_UNWIND has its own template now)
        if config.format == OutputFormat.DAILY_UNWIND:
            template = TEMPLATES[OutputFormat.DAILY_UNWIND]
        else:
            template = TEMPLATES.get(config.format, TEMPLATES[OutputFormat.NEWSLETTER])
        
        # Prepare prompts
        content_formatted = self._format_content_for_llm(items)
        
        system_prompt = template["system"].format(
            style_guide=self.style_guide if config.format in (OutputFormat.NEWSLETTER, OutputFormat.DAILY_UNWIND) else ""
        )
        
        user_prompt = template["user"].format(
            content=content_formatted,
            length=config.length,
            length_guidance=LENGTH_GUIDANCE.get(config.length, LENGTH_GUIDANCE["medium"]),
            focus_area=f"Focus on: {config.focus_area}" if config.focus_area else ""
        )
        
        # Sources only: the templates ask for funding tables and metrics even when the week has none
        user_prompt += (
            "\n\nSOURCES ONLY: every company, amount, metric and quote must appear in the content above. "
            "Never invent one. If a section (Funding included) has no matching item, leave it out entirely. "
            "Label every code snippet as a sketch unless the source provides the code."
        )
        
        # Add date/episode override instructions
        if config.week_override or config.episode_override:
            override_instructions = "\n\nIMPORTANT DATE/EPISODE OVERRIDE:"
            if config.week_override:
                override_instructions += f"\n- Use this EXACT week: '{config.week_override}' (do NOT use current date or 2026)"
            if config.episode_override:
                override_instructions += f"\n- Use this EXACT episode number: #{config.episode_override}"
            user_prompt += override_instructions
        
        # Add language instruction if not English
        if config.language == "fr":
            user_prompt += "\n\nIMPORTANT: Write the entire response in French."
        
        # Generate content
        content = self._call_llm(system_prompt, user_prompt)
        
        # Auto-save newsletter formats to latest_issue.md
        if config.format in (OutputFormat.NEWSLETTER, OutputFormat.DAILY_UNWIND):
            try:
                self.save_content(content, str(self.LATEST_ISSUE_PATH))
            except Exception as e:
                import logging
                logging.warning(f"Failed to save newsletter: {e}")
        
        return content
    
    def generate_newsletter(
        self,
        items: List[ContentItem],
        focus_area: Optional[str] = None,
        length: str = "medium"
    ) -> str:
        """
        Generate a newsletter from curated content (backward compatible).
        
        Args:
            items: List of curated content items
            focus_area: Optional focus area
            length: "short", "medium", or "long"
            
        Returns:
            Generated newsletter content
        """
        config = GenerationConfig(
            format=OutputFormat.NEWSLETTER,
            length=length,
            focus_area=focus_area
        )
        return self.generate(items, config)
    
    def generate_daily_unwind(
        self,
        items: List[ContentItem],
        focus_area: Optional[str] = None,
        length: str = "medium",
        save_to_latest: bool = True
    ) -> str:
        """
        Generate a Daily Unwind style newsletter (Shubham Saboo exact format).
        
        This format includes:
        - Top 5 Highlights
        - Latest Developments with Key Highlights
        - Quick Bites
        - Tools of the Trade
        - Hot Takes
        
        Args:
            items: List of curated content items
            focus_area: Optional focus area (e.g., "STT latency", "voice agents")
            length: "short", "medium", or "long"
            save_to_latest: Whether to save to data/latest_issue.md
            
        Returns:
            Generated newsletter content in Daily Unwind format
        """
        config = GenerationConfig(
            format=OutputFormat.DAILY_UNWIND,
            length=length,
            focus_area=focus_area
        )
        content = self.generate(items, config)
        
        # Auto-save to latest_issue.md if requested
        if save_to_latest:
            try:
                self.save_content(content, str(self.LATEST_ISSUE_PATH))
            except Exception as e:
                import logging
                logging.warning(f"Failed to save Daily Unwind newsletter: {e}")
        
        return content
    
    def generate_multi_format(
        self,
        items: List[ContentItem],
        formats: List[OutputFormat] = None,
        language: str = "en"
    ) -> Dict[OutputFormat, str]:
        """
        Generate content in multiple formats at once.
        
        Args:
            items: List of curated content items
            formats: List of formats to generate (defaults to all)
            language: Output language
            
        Returns:
            Dict mapping format to generated content
        """
        if formats is None:
            formats = [OutputFormat.NEWSLETTER, OutputFormat.TWEET_THREAD, OutputFormat.PODCAST_SCRIPT]
        
        results = {}
        for fmt in formats:
            config = GenerationConfig(format=fmt, language=language)
            results[fmt] = self.generate(items, config)
        
        return results
    
    def generate_audio(
        self,
        text: str,
        output_path: Optional[str] = None,
        provider: str = "cartesia"
    ) -> str:
        """
        Generate audio file from text.
        
        Args:
            text: Text to synthesize (use podcast script for best results)
            output_path: Where to save audio (default: data/newsletter_audio_{timestamp}.mp3)
            provider: "cartesia" or "elevenlabs"
            
        Returns:
            Path to generated audio file
        """
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"data/newsletter_audio_{timestamp}.mp3"
        
        # Initialize audio generator if needed
        if self._audio_generator is None or self._audio_generator.provider != provider:
            self._audio_generator = AudioGenerator(provider)
        
        return self._audio_generator.generate(text, output_path)
    
    def generate_podcast(
        self,
        items: List[ContentItem],
        output_audio: bool = True,
        provider: str = "cartesia",
        language: str = "en"
    ) -> Dict[str, str]:
        """
        Generate podcast script and optionally audio.
        
        Args:
            items: Curated content items
            output_audio: Whether to generate audio file
            provider: TTS provider
            language: Output language
            
        Returns:
            Dict with "script" and optionally "audio_path" keys
        """
        # Generate script
        config = GenerationConfig(
            format=OutputFormat.PODCAST_SCRIPT,
            language=language
        )
        script = self.generate(items, config)
        
        result = {"script": script}
        
        # Generate audio if requested
        if output_audio:
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                audio_path = f"data/podcast_{timestamp}.mp3"
                
                # Clean script for TTS (remove timestamps and brackets)
                clean_script = self._clean_script_for_tts(script)
                
                result["audio_path"] = self.generate_audio(clean_script, audio_path, provider)
            except Exception as e:
                result["audio_error"] = str(e)
        
        return result
    
    def _clean_script_for_tts(self, script: str) -> str:
        """Clean podcast script for TTS (remove timestamps, brackets, etc.)."""
        import re
        
        # Remove timestamp markers like [0:00]
        cleaned = re.sub(r'\[\d+:\d+\]', '', script)
        
        # Remove pronunciation guides but keep the word
        # [dee-pee-gram] Deepgram -> Deepgram
        cleaned = re.sub(r'\[[\w-]+\]\s*', '', cleaned)
        
        # Clean up extra whitespace
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        cleaned = cleaned.strip()
        
        return cleaned
    
    def generate_section(
        self,
        items: List[ContentItem],
        section_type: str,
        max_items: int = 5
    ) -> str:
        """
        Generate a specific section of a newsletter.
        
        Args:
            items: Content items for this section
            section_type: "tool_announcement", "architecture_deep_dive", or "concept_explainer"
            max_items: Maximum number of items to include
            
        Returns:
            Generated section content
        """
        
        content_formatted = self._format_content_for_llm(items[:max_items])
        
        templates = {
            "tool_announcement": """Write a tool announcement section following this template:

[Tool Name] just dropped [Key Feature]. 
This changes [What specifically].

🎯 **The Problem:**
[What was broken/hard before]

🛠️ **What's New:**
- Feature 1: [Why it matters]
- Feature 2: [Why it matters]

📦 **Quick Start:**
[Code snippet or setup steps]

**Why it matters:**
[Broader industry implication]""",

            "architecture_deep_dive": """Write an architecture deep dive following this template:

Building [X] seems simple until you hit production.
Here's the architecture that works.

🎯 **The Requirements:**
- [Specific targets with metrics]

🏗️ **The Stack:**
[Component breakdown with rationale]

🚨 **The Gotchas:**
[What breaks and how to fix it]

📦 **Implementation:**
[Key code patterns]""",

            "concept_explainer": """Write a concept explainer following this template:

Everyone's talking about [Concept].
Here's what it actually means for builders.

🤔 **The Confusion:**
[Common misconception]

💡 **The Reality:**
[Clear explanation]

**Why it matters:**
[Practical implication]

🛠️ **How to Use It:**
[Actionable steps]"""
        }
        
        template = templates.get(section_type, templates["concept_explainer"])
        
        prompt = f"""Using the Shubham Saboo / Unwind AI style, write a newsletter section about the following content:

{content_formatted}

Use this structure:
{template}

Keep it concise, specific, and actionable. Use emojis as structural markers. Bold key insights."""

        return self._call_llm("", prompt, max_tokens=2048)
    
    def save_content(self, content: str, filepath: Optional[str] = None) -> str:
        """
        Save content to file.
        
        Args:
            content: Content to save
            filepath: Optional custom filepath
            
        Returns:
            Path where file was saved
        """
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"newsletter_{timestamp}.md"
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        return filepath
    
    # Backward compatibility alias
    save_newsletter = save_content


# ============================================================
# CLI INTERFACE
# ============================================================

def main():
    """CLI interface for the generator."""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="Voice AI Newsletter Generator")
    parser.add_argument("--format", "-f", 
                       choices=["newsletter", "daily_unwind", "tweet", "email", "podcast", "linkedin", "brief"],
                       default="newsletter",
                       help="Output format (daily_unwind = Shubham Saboo exact style)")
    parser.add_argument("--provider", "-p",
                       choices=["gemini", "anthropic", "openai"],
                       default="openai",
                       help="LLM provider (default: openai/gpt-4o-mini)")
    parser.add_argument("--length", "-l",
                       choices=["short", "medium", "long"],
                       default="medium",
                       help="Content length")
    parser.add_argument("--language", 
                       choices=["en", "fr"],
                       default="en",
                       help="Output language")
    parser.add_argument("--audio", "-a",
                       action="store_true",
                       help="Generate audio (for podcast format)")
    parser.add_argument("--audio-provider",
                       choices=["cartesia", "elevenlabs"],
                       default="cartesia",
                       help="TTS provider for audio")
    parser.add_argument("--output", "-o",
                       help="Output file path")
    
    args = parser.parse_args()
    
    # Map format arg to enum
    format_map = {
        "newsletter": OutputFormat.NEWSLETTER,
        "daily_unwind": OutputFormat.DAILY_UNWIND,
        "tweet": OutputFormat.TWEET_THREAD,
        "email": OutputFormat.EMAIL_DIGEST,
        "podcast": OutputFormat.PODCAST_SCRIPT,
        "linkedin": OutputFormat.LINKEDIN_POST,
        "brief": OutputFormat.EXECUTIVE_BRIEF
    }
    
    # Check for required environment variables
    if not any([os.getenv("GEMINI_API_KEY"), os.getenv("ANTHROPIC_API_KEY"), os.getenv("OPENAI_API_KEY")]):
        print("Error: No LLM API key found.")
        print("Set GEMINI_API_KEY (free, recommended), ANTHROPIC_API_KEY, or OPENAI_API_KEY")
        sys.exit(1)
    
    # Sample content for demo (richer examples for better testing)
    sample_items = [
        ContentItem(
            title="Deepgram Raises $130M at $1.3B Valuation",
            url="https://techcrunch.com/deepgram-series-c",
            source="TechCrunch",
            published_date=datetime.now(),
            summary="Voice AI leader Deepgram raises massive Series C, signaling market maturity. 1,300+ enterprise customers including AWS and NASA. Acquired OfOne for drive-thru automation.",
            tags=["funding", "stt", "deepgram", "enterprise"]
        ),
        ContentItem(
            title="ElevenLabs Scribe v2: Sub-150ms STT with 90+ Languages",
            url="https://elevenlabs.io/scribe-v2",
            source="ElevenLabs Blog",
            published_date=datetime.now(),
            summary="New speech-to-text model achieves sub-150ms latency (faster than human blink). Features negative latency prediction, voice activity detection, and supports 90+ languages including 11 Indian languages.",
            tags=["stt", "latency", "elevenlabs", "multilingual"]
        ),
        ContentItem(
            title="Cartesia Sonic-3: Emotional TTS Under 100ms",
            url="https://cartesia.ai/sonic-3",
            source="Cartesia Blog",
            published_date=datetime.now(),
            summary="Latest TTS model adds emotional expression (laughter, tone shifts) while maintaining sub-100ms latency. State Space Model architecture. 42 languages, 10-second voice cloning.",
            tags=["tts", "latency", "cartesia", "emotional-ai"]
        ),
        ContentItem(
            title="Pipecat 0.5: Open-Source Voice Agent Framework",
            url="https://github.com/pipecat-ai/pipecat",
            source="GitHub",
            published_date=datetime.now(),
            summary="Frame-based streaming pipeline for building voice agents. Supports Deepgram, ElevenLabs, Cartesia, Claude, GPT-4. Daily.co WebRTC transport included.",
            tags=["framework", "open-source", "voice-agents", "pipecat"]
        ),
        ContentItem(
            title="OpenAI Realtime API: GA with MCP Support",
            url="https://platform.openai.com/docs/guides/realtime",
            source="OpenAI",
            published_date=datetime.now(),
            summary="OpenAI's realtime voice API now in general availability. Supports Model Context Protocol (MCP), SIP telephony integration, and image inputs in voice conversations.",
            tags=["openai", "realtime", "api", "mcp"]
        ),
        ContentItem(
            title="Bolna Raises $6.3M: 13,200% Call Volume Growth",
            url="https://techcrunch.com/bolna-seed",
            source="TechCrunch",
            published_date=datetime.now(),
            summary="Bengaluru voice agent startup raises $6.3M seed from General Catalyst, YC, Blume. Grew from 1,500 to 200,000 calls/day in 9 months. 1,050+ enterprise customers.",
            tags=["funding", "india", "voice-agents", "startup"]
        ),
    ]
    
    # Initialize generator
    generator = NewsletterGenerator(llm_provider=args.provider)
    
    print(f"Generating {args.format} using {args.provider}...")
    
    # Generate content
    config = GenerationConfig(
        format=format_map[args.format],
        language=args.language,
        length=args.length
    )
    
    if args.format == "podcast" and args.audio:
        result = generator.generate_podcast(
            sample_items,
            output_audio=True,
            provider=args.audio_provider,
            language=args.language
        )
        content = result["script"]
        if "audio_path" in result:
            print(f"🎵 Audio saved to: {result['audio_path']}")
        if "audio_error" in result:
            print(f"⚠️ Audio generation failed: {result['audio_error']}")
    else:
        content = generator.generate(sample_items, config)
    
    # Save content
    output_path = args.output or f"output_{args.format}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    generator.save_content(content, output_path)
    
    print(f"\n[OK] Content generated and saved to: {output_path}")
    print("\nPreview:")
    print("=" * 80)
    # Handle potential unicode issues on Windows
    preview = content[:800] + "...\n" if len(content) > 800 else content
    try:
        print(preview)
    except UnicodeEncodeError:
        print(preview.encode('ascii', 'replace').decode('ascii'))


if __name__ == "__main__":
    main()
