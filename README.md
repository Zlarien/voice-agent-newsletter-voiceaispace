# Newsletter Voice Agent 🎙️

A production-ready voice AI agent built with Pipecat that brings the "Voice AI Space" newsletter to life through conversational interaction.

## 🎯 Overview

This voice agent embodies the unique tone of the Voice AI Space community—blending **T-Bot's humble authenticity** with **Shubham Saboo's technical density**. It uses context injection to integrate newsletter content directly into conversations, allowing users to discuss voice AI architecture, patterns, and insights interactively.

## 🏗️ Architecture

### Tech Stack

- **WebRTC Transport**: [Daily.co](https://daily.co) - Low-latency audio streaming
- **Speech-to-Text**: [Deepgram Nova-2](https://deepgram.com) - Real-time transcription
- **LLM**: [Claude 3.5 Sonnet](https://anthropic.com) - Conversational intelligence
- **Text-to-Speech**: [Cartesia Sonic-3](https://cartesia.ai) - Ultra-low-latency voice synthesis

### Pipeline Architecture

```
Audio Input (WebRTC)
    ↓
Deepgram STT (Nova-2)
    ↓
User Message Aggregation
    ↓
Claude 3.5 Sonnet (with Newsletter Context)
    ↓
Assistant Message Aggregation
    ↓
Cartesia TTS (Sonic-3)
    ↓
Audio Output (WebRTC)
```

### Context Injection Pattern

The agent uses a **System Context Injection** approach where newsletter content is embedded directly into the LLM's system prompt. This allows the agent to:

- Reference newsletter insights naturally in conversation
- Synthesize content rather than recite it verbatim
- Connect newsletter topics to user questions dynamically
- Maintain awareness of current content without retrieval overhead

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- Active API keys for:
  - Daily.co (WebRTC)
  - Deepgram (STT)
  - Anthropic (LLM)
  - Cartesia (TTS)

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
# Edit .env with your API keys
```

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
├── agent.py           # Main agent implementation
├── requirements.txt   # Python dependencies
├── .env.example      # Environment variable template
├── style.md          # Voice AI Space tone guide
└── README.md         # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DAILY_API_KEY` | Daily.co API key | Yes |
| `DAILY_ROOM_URL` | Full Daily.co room URL | Yes |
| `DEEPGRAM_API_KEY` | Deepgram API key | Yes |
| `ANTHROPIC_API_KEY` | Anthropic API key | Yes |
| `CARTESIA_API_KEY` | Cartesia API key | Yes |
| `CARTESIA_VOICE_ID` | Voice ID for Cartesia | No (has default) |
| `BOT_NAME` | Display name for the bot | No |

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
