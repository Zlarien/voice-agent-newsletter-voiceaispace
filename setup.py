#!/usr/bin/env python3
"""
Voice AI Newsletter - Setup Script

Automated installation and configuration for the Voice AI Newsletter system.
Handles:
- Dependency installation
- Environment file setup
- Directory structure creation
- Initial content download
- Validation tests

Usage:
    python setup.py              # Full setup
    python setup.py --check      # Check installation only
    python setup.py --minimal    # Core dependencies only
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Tuple, Optional
import json

# Project root
PROJECT_ROOT = Path(__file__).parent.resolve()


def print_banner():
    """Print setup banner."""
    print("\n" + "═" * 60)
    print("  🎙️  VOICE AI NEWSLETTER - SETUP")
    print("═" * 60)
    print(f"  Project: {PROJECT_ROOT}")
    print(f"  Python:  {sys.version.split()[0]}")
    print("═" * 60 + "\n")


def check_python_version() -> bool:
    """Check Python version >= 3.9."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print(f"❌ Python 3.9+ required. You have {version.major}.{version.minor}")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_wsl() -> bool:
    """Check if running in WSL (recommended for daily-python)."""
    is_wsl = "microsoft" in Path("/proc/version").read_text().lower() if Path("/proc/version").exists() else False
    is_linux = sys.platform == "linux"
    is_windows = sys.platform == "win32"
    
    if is_wsl:
        print("✅ Running in WSL (recommended)")
    elif is_linux:
        print("✅ Running on Linux")
    elif is_windows:
        print("⚠️  Running on Windows - daily-python won't work. Use WSL for voice agent.")
    else:
        print(f"ℹ️  Platform: {sys.platform}")
    
    return True


def create_directories():
    """Create required directories."""
    dirs = [
        PROJECT_ROOT / "data",
        PROJECT_ROOT / "data" / "cache",
        PROJECT_ROOT / "data" / "audio",
        PROJECT_ROOT / "data" / "archive",
    ]
    
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    
    print(f"✅ Directories created")


def create_env_file():
    """Create .env file from template if not exists."""
    env_path = PROJECT_ROOT / ".env"
    env_example = PROJECT_ROOT / ".env.example"
    
    if env_path.exists():
        print("✅ .env file exists")
        return True
    
    # Create .env.example if not exists
    env_template = """# Voice AI Newsletter Configuration
# Copy this to .env and fill in your values

# ===========================================
# LLM PROVIDERS (at least one required)
# ===========================================

# Google Gemini (FREE, recommended for newsletter generation)
# Get key: https://makersuite.google.com/app/apikey
GEMINI_API_KEY=

# OpenAI (for voice agent LLM)
# Get key: https://platform.openai.com/api-keys
OPENAI_API_KEY=

# Anthropic Claude (optional)
# Get key: https://console.anthropic.com/
ANTHROPIC_API_KEY=

# ===========================================
# VOICE AGENT (required for voice mode)
# ===========================================

# Daily.co WebRTC room
# Create room: https://dashboard.daily.co/rooms
DAILY_ROOM_URL=https://YOUR_DOMAIN.daily.co/YOUR_ROOM

# Deepgram STT
# Get key: https://console.deepgram.com/
DEEPGRAM_API_KEY=

# Cartesia TTS (recommended)
# Get key: https://play.cartesia.ai/
CARTESIA_API_KEY=
CARTESIA_VOICE_ID=79a125e8-cd45-4c13-8a67-188112f4dd22

# ElevenLabs TTS (alternative)
# Get key: https://elevenlabs.io/
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM

# ===========================================
# DATA SOURCES (optional, improves collection)
# ===========================================

# GitHub (increases API rate limit)
# Create token: https://github.com/settings/tokens
GITHUB_TOKEN=

# Product Hunt
# Get key: https://www.producthunt.com/v2/oauth/applications
PRODUCTHUNT_TOKEN=

# ===========================================
# NOTIFICATIONS (optional)
# ===========================================

# Slack/Discord webhook for alerts
ALERT_WEBHOOK_URL=
"""
    
    # Write template
    with open(env_example, "w") as f:
        f.write(env_template)
    
    # Copy to .env
    shutil.copy(env_example, env_path)
    
    print("✅ Created .env file (fill in your API keys!)")
    print(f"   📄 Edit: {env_path}")
    return True


def get_dependencies(minimal: bool = False) -> List[str]:
    """Get list of dependencies to install."""
    # Core dependencies (always needed)
    core = [
        "python-dotenv",      # Environment variables
        "requests",           # HTTP requests
        "feedparser",         # RSS parsing
        "arxiv",              # ArXiv API
        "httpx",              # Async HTTP
    ]
    
    # LLM providers
    llm = [
        "google-generativeai",  # Gemini (free)
        "openai",               # OpenAI
        "anthropic",            # Claude
    ]
    
    # Voice agent (requires WSL/Linux)
    voice = [
        "pipecat-ai[daily,openai,deepgram,cartesia,silero]==0.0.100",
        "loguru",
    ]
    
    # Data & ML
    data = [
        "huggingface_hub",    # HF models
        "schedule",           # Task scheduling
    ]
    
    # Dashboard
    dashboard = [
        "streamlit",          # Web UI
    ]
    
    if minimal:
        return core + ["google-generativeai"]
    
    return core + llm + voice + data + dashboard


def install_dependencies(minimal: bool = False, use_uv: bool = False):
    """Install Python dependencies."""
    deps = get_dependencies(minimal)
    
    print(f"\n📦 Installing {'minimal' if minimal else 'full'} dependencies...")
    print(f"   Packages: {len(deps)}")
    
    # Check for uv (faster than pip)
    if use_uv or shutil.which("uv"):
        installer = ["uv", "pip", "install"]
        print("   Using: uv (fast mode)")
    else:
        installer = [sys.executable, "-m", "pip", "install"]
        print("   Using: pip")
    
    # Install
    cmd = installer + deps
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            print("✅ Dependencies installed")
            return True
        else:
            print(f"❌ Installation failed:")
            print(result.stderr[:500])
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Installation timed out")
        return False
    except Exception as e:
        print(f"❌ Installation error: {e}")
        return False


def create_sample_newsletter():
    """Create sample newsletter if none exists."""
    newsletter_path = PROJECT_ROOT / "data" / "latest_issue.md"
    
    if newsletter_path.exists():
        print("✅ Newsletter content exists")
        return
    
    sample_content = """# 🎙️ Voice AI Space Newsletter - Episode #1

## This Week in Voice AI

Welcome to Voice AI Space! Here's what's happening in the world of Voice AI.

### 🎯 Top Stories

**1. Voice AI Market Explodes**
The Voice AI market is projected to reach $50B by 2026. Key drivers include:
- Enterprise adoption of voice agents
- Consumer smart speaker growth
- Healthcare and automotive integration

**2. Latency Wars Heat Up**
The race to sub-100ms latency continues:
- Deepgram Nova-3: 150ms average
- ElevenLabs Turbo: 200ms
- Cartesia Sonic: 120ms first-byte

### 💰 Funding News

| Company | Amount | Round |
|---------|--------|-------|
| Deepgram | $130M | Series C |
| ElevenLabs | $80M | Series B |
| Cartesia | $25M | Series A |

### 🛠️ What to Build

1. **Voice-First Customer Support** - Replace IVR with natural conversation
2. **Podcast Summarizer** - Voice interface for podcast discovery
3. **Meeting Assistant** - Real-time transcription with action items

### 📊 Key Metrics

- Average STT latency: 150ms
- TTS quality (MOS): 4.2/5
- Voice agent market: Growing 35% YoY

---

*Generated by Voice AI Space Newsletter Agent*
"""
    
    newsletter_path.parent.mkdir(parents=True, exist_ok=True)
    with open(newsletter_path, "w", encoding="utf-8") as f:
        f.write(sample_content)
    
    print("✅ Sample newsletter created")


def validate_installation() -> List[Tuple[str, bool, str]]:
    """Validate installation by testing imports."""
    results = []
    
    # Test core imports
    tests = [
        ("dotenv", "python-dotenv"),
        ("requests", "requests"),
        ("feedparser", "feedparser"),
        ("arxiv", "arxiv"),
    ]
    
    # Test LLM imports
    tests.extend([
        ("google.generativeai", "google-generativeai"),
        ("openai", "openai"),
        ("anthropic", "anthropic"),
    ])
    
    # Test optional imports
    optional = [
        ("streamlit", "streamlit"),
        ("huggingface_hub", "huggingface_hub"),
        ("pipecat", "pipecat-ai"),
    ]
    
    print("\n🧪 Validating installation...\n")
    
    for module, package in tests:
        try:
            __import__(module)
            results.append((package, True, "OK"))
            print(f"   ✅ {package}")
        except ImportError as e:
            results.append((package, False, str(e)))
            print(f"   ❌ {package}: {e}")
    
    print("\n   Optional packages:")
    for module, package in optional:
        try:
            __import__(module)
            results.append((package, True, "OK"))
            print(f"   ✅ {package}")
        except ImportError:
            results.append((package, False, "Not installed"))
            print(f"   ⚪ {package} (optional)")
    
    return results


def validate_env_keys() -> List[Tuple[str, bool]]:
    """Check which API keys are configured."""
    from dotenv import load_dotenv
    load_dotenv()
    
    keys = [
        ("GEMINI_API_KEY", "Gemini (newsletter generation)"),
        ("OPENAI_API_KEY", "OpenAI (voice agent LLM)"),
        ("DEEPGRAM_API_KEY", "Deepgram (speech-to-text)"),
        ("CARTESIA_API_KEY", "Cartesia (text-to-speech)"),
        ("DAILY_ROOM_URL", "Daily.co (voice room)"),
    ]
    
    optional_keys = [
        ("ANTHROPIC_API_KEY", "Anthropic Claude"),
        ("ELEVENLABS_API_KEY", "ElevenLabs TTS"),
        ("GITHUB_TOKEN", "GitHub API"),
        ("PRODUCTHUNT_TOKEN", "Product Hunt API"),
    ]
    
    print("\n🔑 Checking API keys...\n")
    
    results = []
    
    print("   Required:")
    for key, desc in keys:
        value = os.getenv(key)
        has_key = bool(value and len(value) > 5)
        results.append((key, has_key))
        status = "✅" if has_key else "❌"
        print(f"   {status} {desc}")
    
    print("\n   Optional:")
    for key, desc in optional_keys:
        value = os.getenv(key)
        has_key = bool(value and len(value) > 5)
        results.append((key, has_key))
        status = "✅" if has_key else "⚪"
        print(f"   {status} {desc}")
    
    return results


def run_quick_test():
    """Run a quick functionality test."""
    print("\n🧪 Running quick test...\n")
    
    try:
        # Test newsletter parser
        sys.path.insert(0, str(PROJECT_ROOT))
        from newsletter_parser import load_newsletter_highlights
        
        highlights = load_newsletter_highlights()
        print(f"   ✅ Newsletter parser: {len(highlights.main_stories)} stories loaded")
        
        # Test curator
        from curator import VoiceAICurator, ContentItem
        from datetime import datetime
        
        curator = VoiceAICurator()
        test_item = ContentItem(
            title="Deepgram raises $130M for Voice AI",
            url="https://example.com",
            source="Test",
            published_date=datetime.now(),
            summary="Voice AI startup raises massive round"
        )
        curated = curator.curate([test_item])
        print(f"   ✅ Curator: Score {curated[0].relevance_score:.1f}" if curated else "   ⚠️ Curator: No match")
        
        # Test LLM connection
        gemini_key = os.getenv("GEMINI_API_KEY")
        openai_key = os.getenv("OPENAI_API_KEY")
        
        if gemini_key:
            import google.generativeai as genai
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel(os.getenv('GEMINI_MODEL', 'gemini-3.8-flash'))
            response = model.generate_content("Say 'Voice AI test OK' in 3 words")
            print(f"   ✅ Gemini: Connected")
        elif openai_key:
            from openai import OpenAI
            client = OpenAI()
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": "Say 'test' only"}],
                max_tokens=5
            )
            print(f"   ✅ OpenAI: Connected")
        else:
            print("   ⚠️ LLM: No API key configured")
        
        print("\n✅ Quick test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Quick test failed: {e}")
        return False


def print_usage_guide():
    """Print usage instructions."""
    print("\n" + "═" * 60)
    print("  📖 USAGE GUIDE")
    print("═" * 60)
    
    print("""
🚀 QUICK START:

1. Test CLI agent (no voice, just text):
   python cli_agent.py

2. Generate a newsletter:
   python veille_pipeline.py --days 7

3. Run the voice agent (requires WSL):
   python voice_newsletter_agent.py

4. Launch the dashboard:
   streamlit run intelligence_engine.py

═══════════════════════════════════════════════════════════════

📁 KEY FILES:

  cli_agent.py              - Test agent without voice
  veille_pipeline.py        - Generate newsletter from sources
  voice_newsletter_agent.py - Full voice agent (needs Daily.co)
  intelligence_engine.py    - Streamlit dashboard
  generator.py              - Multi-format content generation
  scheduler.py              - Automated scheduling
  alerts.py                 - Breaking news detection

═══════════════════════════════════════════════════════════════

🔧 CONFIGURATION:

  Edit .env to add your API keys:
  - GEMINI_API_KEY (free, for newsletter generation)
  - OPENAI_API_KEY (for voice agent)
  - DEEPGRAM_API_KEY (speech-to-text)
  - CARTESIA_API_KEY (text-to-speech)
  - DAILY_ROOM_URL (WebRTC room)

═══════════════════════════════════════════════════════════════

📚 MORE INFO:

  python setup.py --check    - Verify installation
  python cli_agent.py --help - CLI agent options
  python generator.py --help - Generator options

═══════════════════════════════════════════════════════════════
""")


def main():
    """Main setup entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Voice AI Newsletter Setup")
    parser.add_argument("--check", action="store_true", help="Check installation only")
    parser.add_argument("--minimal", action="store_true", help="Install minimal dependencies")
    parser.add_argument("--skip-deps", action="store_true", help="Skip dependency installation")
    parser.add_argument("--uv", action="store_true", help="Use uv instead of pip")
    
    args = parser.parse_args()
    
    print_banner()
    
    # Checks only
    if args.check:
        check_python_version()
        check_wsl()
        validate_installation()
        validate_env_keys()
        run_quick_test()
        return
    
    # Full setup
    steps = [
        ("Checking Python version", check_python_version),
        ("Checking platform", check_wsl),
        ("Creating directories", create_directories),
        ("Creating .env file", create_env_file),
    ]
    
    if not args.skip_deps:
        steps.append(("Installing dependencies", lambda: install_dependencies(args.minimal, args.uv)))
    
    steps.extend([
        ("Creating sample content", create_sample_newsletter),
        ("Validating installation", validate_installation),
        ("Checking API keys", validate_env_keys),
    ])
    
    all_passed = True
    for step_name, step_func in steps:
        print(f"\n📍 {step_name}...")
        try:
            result = step_func()
            if result is False:
                all_passed = False
        except Exception as e:
            print(f"   ❌ Error: {e}")
            all_passed = False
    
    # Run quick test
    print("\n" + "─" * 60)
    run_quick_test()
    
    # Print summary
    print("\n" + "═" * 60)
    if all_passed:
        print("  ✅ SETUP COMPLETE!")
    else:
        print("  ⚠️  SETUP COMPLETED WITH WARNINGS")
    print("═" * 60)
    
    print_usage_guide()


if __name__ == "__main__":
    main()
