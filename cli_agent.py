#!/usr/bin/env python3
"""
Voice AI Newsletter Agent - CLI Interactive Mode

Test the newsletter agent without Daily.co WebRTC.
Uses text input/output for testing the conversation flow.

Usage:
    python cli_agent.py                    # Interactive mode
    python cli_agent.py --quick-test       # Auto-test with sample questions
    python cli_agent.py --audio            # With TTS audio output
"""

import os
import sys
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

# Fix Windows console encoding for emojis
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass  # Python < 3.7

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))


def print_banner():
    """Print welcome banner."""
    print("\n" + "═" * 60)
    print("  🎙️  VOICE AI NEWSLETTER AGENT - CLI Mode")
    print("═" * 60)
    print("  Test the newsletter conversation without WebRTC")
    print("  Type 'quit' to exit, 'help' for commands")
    print("═" * 60 + "\n")


def load_newsletter_context():
    """Load newsletter content and build context."""
    try:
        from newsletter_parser import load_newsletter_highlights, generate_dynamic_greeting
        
        highlights = load_newsletter_highlights()
        greeting = generate_dynamic_greeting(highlights)
        
        # Build context string
        context = f"""You are the Voice AI Newsletter host for Episode {highlights.episode or 'latest'}.

NEWSLETTER CONTENT:
- Episode: {highlights.episode}
- Week: {highlights.week}
- Tagline: {highlights.tagline}

MAIN STORIES:
"""
        for story in highlights.main_stories[:5]:
            context += f"- {story['title']}: {story.get('hook', '')[:100]}\n"
        
        if highlights.funding_news:
            context += "\nFUNDING NEWS:\n"
            for f in highlights.funding_news[:3]:
                context += f"- {f['company']}: {f['amount']}\n"
        
        if highlights.key_metrics:
            context += "\nKEY METRICS:\n"
            for k, v in list(highlights.key_metrics.items())[:5]:
                context += f"- {k}: {v}\n"
        
        context += """
CONVERSATION STYLE:
- Be conversational and engaging
- Keep responses SHORT (2-3 sentences)
- Always suggest a follow-up topic
- Use specific numbers and names from the newsletter
"""
        
        return context, greeting, highlights
        
    except Exception as e:
        print(f"⚠️ Could not load newsletter: {e}")
        return None, "Welcome to Voice AI Space! What would you like to know about Voice AI?", None


class CLIAgent:
    """Interactive CLI agent for testing newsletter conversations."""
    
    def __init__(self, use_audio: bool = False):
        """
        Initialize CLI agent.
        
        Args:
            use_audio: Whether to output TTS audio
        """
        self.use_audio = use_audio
        self.conversation_history = []
        self.context, self.greeting, self.highlights = load_newsletter_context()
        
        # Initialize LLM
        self.llm_provider = self._detect_llm_provider()
        self.llm_client = None
        self._init_llm()
        
        # Initialize TTS if audio enabled
        self.tts = None
        if use_audio:
            self._init_tts()
    
    def _detect_llm_provider(self) -> str:
        """Detect available LLM provider. Prefer OpenAI GPT-4o-mini."""
        # Prefer OpenAI GPT-4o-mini as default
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        elif os.getenv("GEMINI_API_KEY"):
            return "gemini"
        elif os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        else:
            print("Warning: No LLM API key found. Set OPENAI_API_KEY, GEMINI_API_KEY, or ANTHROPIC_API_KEY")
            sys.exit(1)
    
    def _init_llm(self):
        """Initialize LLM client."""
        try:
            if self.llm_provider == "openai":
                from openai import OpenAI
                self.llm_client = OpenAI()
                print(f"✅ Using OpenAI GPT-4o-mini")
            elif self.llm_provider == "gemini":
                import google.generativeai as genai
                genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
                # Use gemini-2.0-flash (current free model)
                self.llm_client = genai.GenerativeModel(os.getenv('GEMINI_MODEL', 'gemini-3.8-flash'))
                print(f"✅ Using {self.llm_client.model_name}")
            elif self.llm_provider == "anthropic":
                from anthropic import Anthropic
                self.llm_client = Anthropic()
                print(f"✅ Using Anthropic Claude")
        except ImportError as e:
            print(f"❌ Could not import LLM library: {e}")
            sys.exit(1)
    
    def _init_tts(self):
        """Initialize TTS for audio output."""
        try:
            api_key = os.getenv("CARTESIA_API_KEY") or os.getenv("ELEVENLABS_API_KEY")
            if not api_key:
                print("⚠️ No TTS API key found. Audio disabled.")
                self.use_audio = False
                return
            
            from generator import AudioGenerator
            provider = "cartesia" if os.getenv("CARTESIA_API_KEY") else "elevenlabs"
            self.tts = AudioGenerator(provider)
            print(f"✅ TTS enabled ({provider})")
        except Exception as e:
            print(f"⚠️ Could not initialize TTS: {e}")
            self.use_audio = False
    
    def _call_llm(self, user_message: str) -> str:
        """Call LLM with conversation history. Falls back to Gemini if OpenAI fails."""
        # Build messages
        messages = [{"role": "system", "content": self.context}] if self.context else []
        messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": user_message})
        
        try:
            if self.llm_provider == "openai":
                response = self.llm_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    max_tokens=300
                )
                return response.choices[0].message.content
            
            elif self.llm_provider == "gemini":
                # Gemini uses different format
                full_prompt = self.context + "\n\n"
                for msg in self.conversation_history:
                    role = "User" if msg["role"] == "user" else "Assistant"
                    full_prompt += f"{role}: {msg['content']}\n"
                full_prompt += f"User: {user_message}\nAssistant:"
                
                response = self.llm_client.generate_content(full_prompt)
                return response.text
            
            elif self.llm_provider == "anthropic":
                response = self.llm_client.messages.create(
                    model="claude-sonnet-5-6",
                    max_tokens=4000,  # thinking tokens count against max_tokens
                    system=self.context or "",
                    messages=self.conversation_history + [{"role": "user", "content": user_message}]
                )
                return "".join(b.text for b in response.content if b.type == "text")
                
        except Exception as e:
            error_str = str(e)
            # Auto-fallback to Gemini if OpenAI quota exceeded
            if "429" in error_str and self.llm_provider == "openai" and os.getenv("GEMINI_API_KEY"):
                print("  [Fallback to Gemini - OpenAI quota exceeded]")
                self.llm_provider = "gemini"
                self._init_llm()
                return self._call_llm(user_message)  # Retry with Gemini
            return f"Error: {e}"
    
    def _speak(self, text: str):
        """Output text as speech if audio enabled."""
        if not self.use_audio or not self.tts:
            return
        
        try:
            import tempfile
            import subprocess
            
            # Generate audio to temp file
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_path = f.name
            
            self.tts.generate(text, temp_path)
            
            # Play audio (platform-specific)
            if sys.platform == "darwin":
                subprocess.run(["afplay", temp_path], capture_output=True)
            elif sys.platform == "win32":
                subprocess.run(["start", "", temp_path], shell=True, capture_output=True)
            else:
                # Linux - try mpv or ffplay
                try:
                    subprocess.run(["mpv", "--no-video", temp_path], capture_output=True)
                except FileNotFoundError:
                    subprocess.run(["ffplay", "-nodisp", "-autoexit", temp_path], capture_output=True)
            
            # Cleanup
            os.unlink(temp_path)
            
        except Exception as e:
            print(f"  [Audio error: {e}]")
    
    def chat(self, user_input: str) -> str:
        """
        Process user input and generate response.
        
        Args:
            user_input: User's message
            
        Returns:
            Agent's response
        """
        # Handle special commands
        if user_input.lower() in ['help', '?']:
            return self._help_text()
        
        if user_input.lower() == 'summary':
            user_input = "Give me a quick summary of this week's Voice AI news"
        elif user_input.lower() == 'tour':
            user_input = "Start a guided tour through the newsletter"
        elif user_input.lower() == 'funding':
            user_input = "What's the funding news this week?"
        elif user_input.lower() == 'tech':
            user_input = "What are the technical developments?"
        
        # Get response
        response = self._call_llm(user_input)
        
        # Update history
        self.conversation_history.append({"role": "user", "content": user_input})
        self.conversation_history.append({"role": "assistant", "content": response})
        
        # Keep history reasonable
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
        
        # Speak if audio enabled
        self._speak(response)
        
        return response
    
    def _help_text(self) -> str:
        """Return help text."""
        return """
📖 COMMANDS:
  summary   - Get a quick rundown of the newsletter
  tour      - Start a guided tour
  funding   - Focus on funding news
  tech      - Focus on technical developments
  help      - Show this help
  quit      - Exit the agent

💡 TIPS:
  - Ask about specific companies: "What's new with Deepgram?"
  - Ask for opinions: "Which TTS should I use?"
  - Ask about trends: "What's hot in Voice AI?"
  - Just chat naturally!
"""
    
    def run_interactive(self):
        """Run interactive conversation loop."""
        print_banner()
        
        # Show greeting
        print(f"🤖 Agent: {self.greeting}\n")
        self._speak(self.greeting)
        
        while True:
            try:
                user_input = input("👤 You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit', 'bye', 'q']:
                    print("\n👋 Thanks for chatting! See you next week!\n")
                    break
                
                response = self.chat(user_input)
                print(f"\n🤖 Agent: {response}\n")
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!\n")
                break
            except EOFError:
                break
    
    def run_quick_test(self):
        """Run automated test with sample questions."""
        print_banner()
        print("🧪 QUICK TEST MODE\n")
        
        test_questions = [
            "What's the biggest news this week?",
            "Tell me about the funding",
            "cool, what about the tech stuff?",
            "Which company should I watch?",
            "Thanks, bye!"
        ]
        
        print(f"🤖 Agent: {self.greeting}\n")
        
        for question in test_questions:
            print(f"👤 You: {question}")
            response = self.chat(question)
            print(f"🤖 Agent: {response}\n")
            
            if "bye" in question.lower():
                break
        
        print("✅ Quick test complete!\n")


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Voice AI Newsletter CLI Agent")
    parser.add_argument("--audio", "-a", action="store_true", help="Enable TTS audio output")
    parser.add_argument("--quick-test", "-t", action="store_true", help="Run automated test")
    
    args = parser.parse_args()
    
    agent = CLIAgent(use_audio=args.audio)
    
    if args.quick_test:
        agent.run_quick_test()
    else:
        agent.run_interactive()


if __name__ == "__main__":
    main()
