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

**Two Implementations Available:**

#### A. Original Agent (`agent.py`) - Claude-based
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

#### B. Enhanced Newsletter Agent (`voice_newsletter_agent.py`) - OpenAI-based
An enhanced version adapted from voice-resume-agent pattern, optimized for Voice AI newsletter discussions.

**Features:**
- **LLM**: OpenAI GPT-4o-mini (fast and cost-effective)
- **Enhanced Logging**: DEBUG-level logs for complete pipeline visibility
- **Optimized VAD**: Fine-tuned Voice Activity Detection parameters
- **Structured Prompting**: Focused on Voice AI trends and technologies
- **Audio Generation**: Framework for generating podcast-style newsletter audio files

**Stack:**
- **STT**: Deepgram Nova-3 (English, smart formatting)
- **TTS**: Cartesia Sonic 2024
- **LLM**: OpenAI GPT-4o-mini
- **Transport**: Daily.co WebRTC

**Pipeline:**
```
Audio Input → STT (Nova-3) → Context Aggregator → 
OpenAI LLM → TTS (Sonic) → Audio Output
```

**Key Differences from Original:**
- Uses OpenAI instead of Claude (more cost-effective)
- Detailed DEBUG logging at every pipeline stage
- Optimized for Voice AI technical discussions
- Can answer specific questions about STT, TTS, latency, architecture
- Framework for generating downloadable audio newsletters

**Usage:**
```bash
# Interactive voice agent
python voice_newsletter_agent.py

# Generate audio newsletter file (coming soon)
# python voice_newsletter_agent.py --generate-audio
```

**Example Interactions:**
- "What are the latest trends in Speech-to-Text?"
- "Tell me about Cartesia Sonic's latency advantages"
- "How do I optimize voice agent latency?"
- "What's new with Deepgram Nova-3?"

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

## 📢 How to Build a Presence Like Shubham Saboo

*Based on deep analysis of The Unwind AI newsletter and Shubham's content strategy.*

This section provides actionable guidance for building influence in the AI/Voice AI space, following the patterns that made Shubham Saboo's Unwind AI one of the most impactful technical newsletters.

### 🎯 Content Cadence: The Rhythm of Influence

**Weekly Anchor (The Deep Dive):**
- **Frequency**: One comprehensive post per week (2000+ words)
- **Day**: Consistent schedule (e.g., every Thursday)
- **Format**: Full newsletter issue with Hook → Problem → Solution → Blueprint → Takeaway
- **Investment**: 4-6 hours of research, testing, and writing
- **Purpose**: Establishes authority and provides enduring value

**Daily Micro-Content (The Momentum):**
- **Frequency**: 3-5 posts per week on LinkedIn/X
- **Types**:
  - **Monday**: Weekend project results (code + screenshot)
  - **Tuesday/Wednesday**: Hot take on new release (first-mover advantage)
  - **Thursday**: Newsletter issue promotion + key excerpt
  - **Friday**: Community spotlight or poll
- **Investment**: 30-45 minutes per post
- **Purpose**: Stay top-of-mind, build engagement loops

**Monthly Deep Research (The Authority Play):**
- **Frequency**: Once per month
- **Format**: "State of Voice AI" comprehensive report
- **Length**: 3000-5000 words with benchmarks
- **Purpose**: Become the definitive source, drive backlinks

**The Code vs Opinion Mix:**
- 40% Runnable code and implementations
- 30% Tool analysis and comparisons
- 20% Industry commentary and predictions
- 10% Community engagement and spotlights

### 🔄 The "Builder Loop": From Experiment to Viral Post

**Step 1: Build Something Real (Weekend/Evening)**
- Pick a specific problem: "Can I build a voice agent under $10/month?"
- Build the minimum viable implementation
- Document as you go (screenshots, costs, gotchas)
- Push to GitHub with clear README

**Step 2: Extract the Insight (Monday Morning)**
- What surprised you? What broke?
- What's the one insight that changes how people think?
- What's the "here's what I wish I knew" moment?

**Step 3: Craft the Post (Monday Afternoon)**
```markdown
[HOOK: The surprising finding]
I spent this weekend testing [specific thing].
Here's what nobody tells you.

🎯 **The Problem:**
[What you were trying to solve]

💡 **The Surprise:**
[What you discovered that contradicts common wisdom]

🛠️ **The Code:**
[Actual implementation - 20-50 lines max]
[Link to full repo]

📊 **The Numbers:**
- Cost: $X/month
- Latency: Xms
- Bottleneck: [Specific component]

**Why it matters:**
[Industry implication in 2-3 sentences]

🔗 Full breakdown: [Link to repo/blog]
```

**Step 4: The Engagement Loop (Monday-Wednesday)**
- Post at optimal time (8-10 AM EST for US audience)
- Respond to every comment within 2 hours
- Ask follow-up questions, don't just say "thanks"
- Incorporate best insights into next week's newsletter
- Tag relevant companies/people (1-2 max, when genuinely relevant)

**Step 5: The Amplification (Thursday)**
- Reference the experiment in weekly newsletter
- Include in curated "what I built this week" section
- Cross-post to other platforms with platform-specific formatting

### 🎨 Visual Language: Owning the Timeline

**Emoji Strategy (Structural, Not Decorative):**
- Use emojis as section headers: 🎯 Problem, 💡 Insight, 🛠️ Code, 📊 Data
- Consistency is key: Same emoji always means same thing
- Max 4-5 different emojis per post
- Never use emojis within sentences (only at line starts)

**Screenshot Strategy:**
- **Code**: Syntax-highlighted, with key lines annotated
- **Architecture**: Hand-drawn style diagrams (excalidraw, tldraw)
- **Results**: Terminal output showing actual numbers
- **Comparisons**: Side-by-side tables or graphs
- **Rule**: Every post needs at least one visual

**Formatting for Skimmability:**
- Short paragraphs (2-3 lines max)
- Bold the key insight in each paragraph
- Use line breaks aggressively
- Bullet points for lists, never paragraphs
- Code blocks for any command longer than 3 words

**The "Scroll Test":**
Before posting, scroll through quickly. Can someone get 70% of the value in 30 seconds?

### 🤝 Engagement: Leading, Not Broadcasting

**The Response Framework:**

**Bad Response:**
```
@user Thanks!
```

**Good Response:**
```
@user Great point about [specific thing they mentioned].
Have you tried [related technique]? I've found it helps with [specific outcome].
Would love to see what you build!
```

**Community Building Patterns:**

1. **The Spotlight** (Weekly):
   - Feature someone else's work in your content
   - Tag them with genuine praise and specific detail
   - They'll engage and introduce you to their network

2. **The Question** (2x per week):
   - Ask a real question you're wrestling with
   - Polls work great on LinkedIn
   - Follow up with results in next post

3. **The Collaboration** (Monthly):
   - Team up with another creator
   - Co-write a comparison, build a tool together
   - Cross-promote to both audiences

4. **The Credit Loop**:
   - Always attribute ideas: "Hat tip to @person"
   - When you reference someone's work, tag them
   - Creates reciprocity and goodwill

**Response Timing:**
- First 2 hours: Respond to every comment
- Next 24 hours: Check twice, respond to meaningful additions
- After 48 hours: Let it be (diminishing returns)

**Engagement Metrics that Matter:**
- Comments > Likes (10x more valuable)
- Shares > Comments (100x more valuable)
- Direct messages asking for help = You've made it

### 🚀 The Growth Flywheel

**Month 1-3: Establish the Pattern**
- Commit to weekly cadence
- Build consistency, not virality
- Focus on quality over reach
- Goal: 20-30 engaged followers

**Month 4-6: Find Your Voice**
- Identify what resonates (check engagement patterns)
- Double down on your unique angle
- Start the daily micro-content
- Goal: 100-200 engaged followers

**Month 7-12: Build Network Effects**
- Collaborate with others
- Get mentioned by larger accounts
- Speak at meetups (even local/virtual)
- Goal: 500-1000 engaged followers

**Year 2+: Compound Returns**
- Your back catalog drives discovery
- People reference your content
- Companies reach out for consulting/speaking
- Goal: Sustainable influence and income

### 💰 Monetization (The T-Bot Way: Value-First)

**Don't Monetize Directly:**
- No affiliate links in content
- No sponsored posts (at least not obviously)
- No "buy my course" CTAs
- The content IS the demonstration

**What Actually Works:**
1. **Consulting**: Companies find you through content
2. **Speaking**: Conferences invite based on expertise
3. **Advisory**: Startups seek your input
4. **Products**: Community-driven launches (only after trust)

**The Transition:**
- Year 1: 100% free value
- Year 2: Soft offers (paid workshops, office hours)
- Year 3+: Products/services if community wants them

### 📊 Metrics to Track

**Weekly:**
- Comments per post (quality > quantity)
- Time spent responding (invest here)
- New connections from content

**Monthly:**
- Follower growth (but don't obsess)
- Email list growth (this is what you own)
- Inbound opportunities (consulting, speaking)

**Quarterly:**
- Which content types perform best
- Where your audience hangs out
- What questions keep coming up

**Ignore:**
- Vanity metrics (follower count)
- Likes without comments
- Views without engagement

### 🎯 The T-Bot × Shubham Synthesis

**T-Bot's Strengths:**
- Humble, no ego
- Genuinely helpful
- Community-first

**Shubham's Structure:**
- Professional consistency
- Visual communication
- Strategic engagement

**Your Strategy:**
- Voice: T-Bot's warmth and authenticity
- Structure: Shubham's professional density
- Delivery: Shubham's visual language
- Values: T-Bot's genuine desire to help

### 🔑 Key Principles

1. **Build in Public**: Share the process, not just results
2. **Be Specific**: Metrics, costs, versions, not vague claims
3. **Show Your Work**: Code, screenshots, real data
4. **Engage Authentically**: Real responses, not templates
5. **Stay Consistent**: Weekly cadence builds trust
6. **Add Value First**: No asks, just gives (initially)
7. **Own Your Expertise**: You don't need permission
8. **Embrace Constraints**: Free tier tools force creativity

### ⚠️ Common Mistakes to Avoid

- ❌ Posting sporadically (consistency > perfection)
- ❌ Only sharing wins (vulnerability builds trust)
- ❌ Ignoring comments (engagement is the game)
- ❌ Following too many trends (pick your lane)
- ❌ Waiting until you're "expert enough" (start now)
- ❌ Copying others' style (find your voice)
- ❌ Monetizing too early (kills trust)
- ❌ Chasing algorithms (focus on value)

### 🎬 The Action Plan (Next 90 Days)

**Week 1-4:**
- Set up publishing rhythm (pick your day)
- Create 4 weekly deep dives
- Engage on others' content daily (15 min/day)

**Week 5-8:**
- Add daily micro-content (3x/week)
- Build something each weekend
- Start noting what resonates

**Week 9-12:**
- Collaborate with 1-2 others
- Launch a small tool/resource
- Survey your audience about needs

**After 90 Days:**
- Review what worked
- Double down on that
- Adjust cadence as needed

---

*Building a presence like Shubham Saboo isn't about copying tactics—it's about consistent value creation, authentic engagement, and playing the long game. The tools in this repo help you maintain that consistency while staying true to T-Bot's humble, community-first values.*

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
