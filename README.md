# Voice AI Space - Newsletter Intelligence System 🎙️

A comprehensive Python-based system combining a **Voice AI agent**, **Intelligence Engine**, and **Content Generator** for the Voice AI Space newsletter community.

## 🎯 Overview

This project includes three integrated components:

1. **Voice Agent** (`agent.py`) - Production-ready voice AI agent built with Pipecat
2. **Intelligence Engine** (`intelligence_engine.py`) - Streamlit-based surveillance tool for Voice AI content
3. **Content Generator** (`generator.py`) - LLM-powered newsletter writer following the Shubham Saboo / Unwind AI style

Together, they form a complete pipeline: **Aggregate → Curate → Generate → Discuss**

## 📦 Components

### 1. Voice AI Agent 🤖

A conversational agent that embodies the Voice AI Space tone—blending **T-Bot's humble authenticity** with **Shubham Saboo's technical density**.

**Stack:**
- **WebRTC Transport**: [Daily.co](https://daily.co) - Low-latency audio streaming
- **Speech-to-Text**: [Deepgram Nova-2](https://deepgram.com) - Real-time transcription
- **LLM**: [Claude 3.5 Sonnet](https://anthropic.com) - Conversational intelligence
- **Text-to-Speech**: [Cartesia Sonic-3](https://cartesia.ai) - Ultra-low-latency voice synthesis

**Pipeline:**
```
Audio Input (WebRTC) → Deepgram STT → User Aggregation → 
Claude (with Newsletter Context) → Assistant Aggregation → 
Cartesia TTS → Audio Output (WebRTC)
```

**Usage:**
```bash
python agent.py
```

### 2. Intelligence Engine 🔍

A Streamlit app that aggregates Voice AI content from multiple sources without brittle web scraping.

**Sources:**
- **ArXiv**: Papers on voice AI, speech synthesis, ASR
- **Hugging Face**: Trending audio/TTS/ASR models
- **RSS Feeds**: Curated tech news (VentureBeat, TechCrunch, etc.)
- **Manual Input**: Paste content from LinkedIn/X

**Features:**
- Date range filtering (Last 3/7/14/30 days or custom)
- Intelligent relevance scoring based on Voice AI keywords
- Automatic categorization (Business/Tech/Tools)
- Two output modes:
  - **Curated View**: Synthesized by category
  - **Deep Dive**: Complete raw log with all metadata
- Export to JSON/CSV

**Usage:**
```bash
streamlit run intelligence_engine.py
```

### 3. Content Generator 📝

LLM-powered newsletter writer that synthesizes curated content following the **Shubham Saboo / Unwind AI** style.

**Features:**
- Follows the complete Unwind AI blueprint
- Uses emojis as structural markers (🎯, 💡, 🛠️, 📦)
- Generates different section types:
  - Tool announcements
  - Architecture deep dives
  - Concept explainers
- Configurable length (short/medium/long)
- Supports Claude or GPT-4

**Usage:**
```python
from generator import NewsletterGenerator
from curator import ContentItem

generator = NewsletterGenerator(llm_provider="anthropic")
newsletter = generator.generate_newsletter(curated_items, length="medium")
generator.save_newsletter(newsletter)
```

Or run the example:
```bash
python generator.py
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- API keys for the services you want to use:
  - **Voice Agent**: Daily.co, Deepgram, Anthropic, Cartesia
  - **Intelligence Engine**: None required (uses public APIs/RSS)
  - **Content Generator**: Anthropic or OpenAI

### Installation

1. **Clone the repository**:
```bash
git clone https://github.com/Zlarien/newsletter.git
cd newsletter
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**:
```bash
cp .env.example .env
# Edit .env with your API keys (only for the components you'll use)
```

### Running the Components

#### Voice Agent
```bash
python agent.py
```
Connect to the Daily.co room URL specified in your `.env` file.

#### Intelligence Engine
```bash
streamlit run intelligence_engine.py
```
Opens in your browser at `http://localhost:8501`

#### Content Generator
```bash
# Interactive mode
python generator.py

# Or use programmatically
python
>>> from generator import NewsletterGenerator
>>> generator = NewsletterGenerator()
>>> newsletter = generator.generate_newsletter(items)
```

## 🎨 The Complete Workflow

### Step 1: Aggregate Content (Intelligence Engine)
1. Launch the Intelligence Engine: `streamlit run intelligence_engine.py`
2. Select date range (e.g., "Last 7 days")
3. Click "🔍 Fetch Content"
4. Review curated content by category
5. Export to JSON: `voice_ai_intel_YYYYMMDD.json`

### Step 2: Generate Newsletter (Content Generator)
1. Load the exported JSON from Step 1
2. Run the generator:
```python
from generator import NewsletterGenerator
import json

# Load curated content
with open("voice_ai_intel_20260117.json") as f:
    data = json.load(f)

# Generate newsletter
generator = NewsletterGenerator(llm_provider="anthropic")
newsletter = generator.generate_newsletter(
    items=data,
    focus_area="latency optimization",  # Optional focus
    length="medium"
)

# Save
generator.save_newsletter(newsletter, "newsletter_issue_1.md")
```

### Step 3: Inject into Voice Agent (Manual)
1. Open `agent.py`
2. Update the `NEWSLETTER_CONTENT` variable with your generated newsletter
3. Run `python agent.py`
4. The agent now discusses the new content conversationally

### Step 4: Deploy & Share
- Deploy voice agent to production Daily.co room
- Publish newsletter to your platform
- Share both with your community

## 🎯 Use Cases

### For Newsletter Authors
1. Use Intelligence Engine to track Voice AI ecosystem
2. Generate draft newsletters automatically
3. Edit and publish with your personal touch

### For Developers
1. Query the voice agent about Voice AI patterns
2. Get real-time answers grounded in latest content
3. Discuss architecture decisions conversationally

### For Researchers
1. Track papers and models across sources
2. Identify trends and emerging patterns
3. Export curated data for further analysis

4. **Set up your Daily.co room**:
   - Create a room at [Daily.co Dashboard](https://dashboard.daily.co)
   - Copy the room URL to your `.env` file

### Running the Agent

```bash
python agent.py
```

The agent will:
1. Connect to the specified Daily.co room
2. Wait for participants to join
3. Greet users and engage in conversation about Voice AI topics
4. Reference newsletter content contextually during discussions

## 🎨 Voice & Tone

See [style.md](style.md) for detailed guidelines on the agent's communication style, which balances:

- **Humble Authenticity**: Conversational warmth, honest limitations, genuine curiosity
- **Technical Density**: Deep expertise, architectural thinking, practical insights

## 📁 Project Structure

```
newsletter/
├── agent.py                  # Voice AI agent with Pipecat pipeline
├── intelligence_engine.py    # Streamlit app for content aggregation
├── curator.py               # Content filtering and categorization logic
├── generator.py             # LLM-powered newsletter generator
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore              # Git ignore patterns
├── style.md                # Complete Shubham Saboo/Unwind AI style guide
└── README.md               # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required For | Default |
|----------|-------------|--------------|---------|
| `DAILY_API_KEY` | Daily.co API key | Voice Agent | - |
| `DAILY_ROOM_URL` | Full Daily.co room URL | Voice Agent | - |
| `DEEPGRAM_API_KEY` | Deepgram API key | Voice Agent | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | Voice Agent, Generator | - |
| `CARTESIA_API_KEY` | Cartesia API key | Voice Agent | - |
| `CARTESIA_VOICE_ID` | Voice ID for Cartesia | Voice Agent | `79a125e8...` |
| `BOT_NAME` | Display name for the bot | Voice Agent | `Newsletter Voice Agent` |
| `OPENAI_API_KEY` | OpenAI API key (alternative) | Generator (optional) | - |

**Note**: Intelligence Engine requires no API keys—it uses public APIs and RSS feeds.

### Customizing Newsletter Content

Edit the `NEWSLETTER_CONTENT` variable in `agent.py` to inject different content into the agent's context. The current implementation includes a placeholder newsletter about voice agent architecture.

## 🎯 Use Cases

- **Interactive Newsletter**: Users can ask questions about newsletter topics
- **Voice AI Education**: Explain complex concepts conversationally
- **Technical Deep Dives**: Discuss architecture patterns and implementation details
- **Community Engagement**: Natural conversations about Voice AI Space content

## 🔍 Key Features

### 1. Intelligent Interruption Handling
The agent uses VAD (Voice Activity Detection) to detect when users start speaking and gracefully interrupts its own output for natural turn-taking.

### 2. Context-Aware Responses
Newsletter content is injected at the system level, allowing the LLM to synthesize insights rather than simply reciting content.

### 3. Low-Latency Pipeline
The entire STT→LLM→TTS pipeline is optimized to stay under 300ms for natural conversation flow.

### 4. Production-Ready Error Handling
- Validates all required environment variables at startup
- Graceful connection state management
- Detailed logging for debugging
- Clean shutdown on interruption

## 📊 Performance Characteristics

- **Latency**: < 300ms end-to-end (target)
- **Audio Quality**: 16kHz sampling rate
- **STT Model**: Deepgram Nova-2 (streaming)
- **LLM**: Claude 3.5 Sonnet (streaming responses)
- **TTS**: Cartesia Sonic-3 (ultra-low latency)

## 🛠️ Development

### Adding New Features

1. **Modify the pipeline** in `agent.py`'s `create_agent()` function
2. **Update newsletter content** by editing `NEWSLETTER_CONTENT`
3. **Customize the system prompt** to adjust agent behavior
4. **Add new processors** to the pipeline as needed

### Debugging

The agent uses `loguru` for structured logging. Logs include:
- Connection events (participant join/leave)
- Call state updates
- Pipeline frame processing
- Error conditions

Adjust log level in `agent.py`:
```python
logger.add(sys.stderr, level="DEBUG")  # For verbose output
```

## 🤝 Contributing

This agent is designed for the Voice AI Space community. Feel free to:
- Extend the pipeline with additional processors
- Customize the tone and personality
- Add new newsletter content
- Improve error handling and robustness

## 📚 Resources

- [Pipecat Documentation](https://docs.pipecat.ai)
- [Daily.co Python SDK](https://docs.daily.co/reference/python)
- [Deepgram API Docs](https://developers.deepgram.com)
- [Anthropic Claude API](https://docs.anthropic.com)
- [Cartesia API Docs](https://docs.cartesia.ai)

## 📝 License

This project is part of the Voice AI Space newsletter ecosystem.

---

Built with ❤️ for the Voice AI Space community, combining T-Bot's authenticity with Shubham Saboo's technical depth.
