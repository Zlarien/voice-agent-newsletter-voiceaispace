"""
Voice AI Newsletter Generator
Uses LLM to draft newsletters following the Shubham Saboo / Unwind AI style.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from curator import ContentItem, ContentCategory

# Load environment variables
load_dotenv()

# Try to import Anthropic, fallback to OpenAI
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


class NewsletterGenerator:
    """Generates newsletters from curated content using LLM."""
    
    def __init__(self, llm_provider: str = "anthropic"):
        """
        Initialize the generator.
        
        Args:
            llm_provider: "anthropic" or "openai"
        """
        self.llm_provider = llm_provider
        
        if llm_provider == "anthropic":
            if not ANTHROPIC_AVAILABLE:
                raise ImportError("Anthropic library not installed. Run: pip install anthropic")
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not found in environment")
            self.client = Anthropic(api_key=api_key)
            self.model = "claude-3-5-sonnet-20241022"
        
        elif llm_provider == "openai":
            if not OPENAI_AVAILABLE:
                raise ImportError("OpenAI library not installed. Run: pip install openai")
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment")
            self.client = OpenAI(api_key=api_key)
            self.model = "gpt-4-turbo-preview"
        
        else:
            raise ValueError(f"Unknown LLM provider: {llm_provider}")
        
        # Load style guide
        self.style_guide = self._load_style_guide()
    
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
    
    def generate_newsletter(
        self,
        items: List[ContentItem],
        focus_area: Optional[str] = None,
        length: str = "medium"
    ) -> str:
        """
        Generate a newsletter from curated content.
        
        Args:
            items: List of curated content items
            focus_area: Optional focus area (e.g., "latency optimization", "new tools")
            length: "short" (500 words), "medium" (1000 words), or "long" (1500+ words)
            
        Returns:
            Generated newsletter content
        """
        
        # Prepare the content
        content_formatted = self._format_content_for_llm(items)
        
        # Prepare the prompt
        length_guidance = {
            "short": "500-700 words, focus on top 3-5 items",
            "medium": "1000-1200 words, cover 5-8 key items",
            "long": "1500-2000 words, comprehensive coverage of 8-12 items"
        }
        
        system_prompt = f"""You are a newsletter writer for "Voice AI Space" following the Shubham Saboo / Unwind AI style.

STYLE GUIDE:
{self.style_guide}

YOUR TASK:
Write a newsletter issue synthesizing the curated content below. 

KEY REQUIREMENTS:
1. Follow the Unwind AI blueprint exactly (Hook → Problem → Insight → Solution → Blueprint → Takeaway)
2. Use emojis as structural markers (🎯, 💡, 🛠️, 📦, etc.)
3. Keep paragraphs to 2-3 lines maximum
4. Bold key insights
5. Be specific with metrics and version numbers
6. Include actionable takeaways
7. Write like a builder talking to builders
8. Target length: {length_guidance.get(length, length_guidance['medium'])}

{"FOCUS AREA: " + focus_area if focus_area else "FOCUS: Synthesize the most important patterns and insights across all content"}

Write the newsletter now."""

        user_prompt = f"""Here's the curated content to synthesize:

{content_formatted}

Write a newsletter issue following the Shubham Saboo / Unwind AI style guide."""

        # Generate using appropriate provider
        if self.llm_provider == "anthropic":
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            newsletter = response.content[0].text
        
        elif self.llm_provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=4096
            )
            newsletter = response.choices[0].message.content
        
        return newsletter
    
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

        if self.llm_provider == "anthropic":
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            section = response.content[0].text
        
        elif self.llm_provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2048
            )
            section = response.choices[0].message.content
        
        return section
    
    def save_newsletter(self, content: str, filepath: Optional[str] = None) -> str:
        """
        Save newsletter to file.
        
        Args:
            content: Newsletter content
            filepath: Optional custom filepath
            
        Returns:
            Path where file was saved
        """
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"newsletter_{timestamp}.md"
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        return filepath


def main():
    """Example usage."""
    import sys
    
    # Check for required environment variables
    if not os.getenv("ANTHROPIC_API_KEY") and not os.getenv("OPENAI_API_KEY"):
        print("Error: No LLM API key found.")
        print("Set either ANTHROPIC_API_KEY or OPENAI_API_KEY in your .env file")
        sys.exit(1)
    
    # Example: Generate from sample content
    sample_items = [
        ContentItem(
            title="Cartesia Releases Sonic 3: Ultra-Low Latency TTS",
            url="https://example.com/cartesia-sonic-3",
            source="TechCrunch",
            published_date=datetime.now(),
            summary="New TTS model achieves 120ms first-byte latency, setting new industry standard for real-time voice applications.",
            tags=["tts", "latency", "cartesia"]
        ),
        ContentItem(
            title="Building Production Voice Agents: A Complete Guide",
            url="https://example.com/voice-agents-guide",
            source="ArXiv",
            published_date=datetime.now(),
            summary="Comprehensive analysis of voice agent architectures with benchmarks across multiple stacks.",
            tags=["voice agent", "architecture", "production"]
        ),
    ]
    
    # Initialize generator (prefers Anthropic if available)
    provider = "anthropic" if os.getenv("ANTHROPIC_API_KEY") else "openai"
    generator = NewsletterGenerator(llm_provider=provider)
    
    print(f"Generating newsletter using {provider}...")
    
    # Generate newsletter
    newsletter = generator.generate_newsletter(
        items=sample_items,
        length="medium"
    )
    
    # Save to file
    filepath = generator.save_newsletter(newsletter)
    
    print(f"\n✅ Newsletter generated and saved to: {filepath}")
    print("\nPreview:")
    print("=" * 80)
    print(newsletter[:500] + "...\n")


if __name__ == "__main__":
    main()
