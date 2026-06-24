# Voice AI Newsletter Intelligence System 🎙️

> 🇫🇷 **Version française disponible → [README.fr.md](README.fr.md)**

A Python system that **aggregates, curates, generates and discusses** Voice AI news — combining an intelligence engine, an LLM-powered newsletter generator (in the *Unwind AI / Shubham Saboo* style), and a real-time **voice agent** built on Pipecat.

---

## 🤝 About this project

This project was built as a **short collaboration for [VoiceAISpace](https://voiceaispace.com) — the T-Bot project**.

The goal: give the Voice AI Space community a complete pipeline to keep up with the fast-moving Voice AI ecosystem — from automated tech watch to a publish-ready newsletter, with a conversational voice agent that blends **T-Bot's humble, authentic tone** with **Shubham Saboo's technical density**.

> ℹ️ This repository is a deliverable of that collaboration. It is shared for transparency and as a portfolio piece. See the [LICENSE](LICENSE) for usage terms.

---

## 🧩 Components

The system forms a single pipeline: **Aggregate → Curate → Generate → Discuss**

| Component | File | Role |
|-----------|------|------|
| 🔍 **Intelligence Engine** | `intelligence_engine.py` | Streamlit app that aggregates Voice AI content (ArXiv, Hugging Face, RSS, GitHub…) with relevance scoring |
| 📝 **Content Generator** | `generator.py` | LLM-powered newsletter writer (Gemini / OpenAI / Claude) following the Unwind AI blueprint |
| 🛰️ **Tech-Watch Pipeline** | `veille_pipeline.py` | CLI orchestrator: collect → curate → generate in one command |
| 🤖 **Voice Agent** | `voice_newsletter_agent.py` | Real-time conversational agent that discusses the newsletter (Pipecat + Daily.co + Deepgram + Cartesia) |
| 🗂️ **Curator** | `curator.py` | Scoring, categorization and deduplication of collected items |
| 🔔 **Alerts** | `alerts.py` | Breaking-news notifications (Slack / Discord webhook) |
| ⏰ **Scheduler** | `scheduler.py` | Recurring automated runs |

Supporting modules: `content_cache.py`, `newsletter_parser.py`, `cli_agent.py`, `test_system.py`.
Style reference: [`style.md`](style.md). Background notes: [`UNWIND_AI_TAKEOVER.md`](UNWIND_AI_TAKEOVER.md), [`VOICE_AGENT_COMPARISON.md`](VOICE_AGENT_COMPARISON.md).

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.11+**
- API keys only for the components you intend to run (see table below)

### Installation

```bash
git clone https://github.com/Zlarien/newsletter.git
cd newsletter

python -m venv venv
# Windows:  venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env   # then edit .env with your own keys
```

### Run

```bash
# Generate a newsletter from the last 7 days (tech-watch pipeline)
python veille_pipeline.py --days 7 --format daily_unwind

# Dry run (no API calls / no LLM cost)
python veille_pipeline.py --days 7 --dry-run

# Launch the intelligence engine (browser UI)
streamlit run intelligence_engine.py

# Start the real-time voice agent
python voice_newsletter_agent.py

# Run the test suite
python test_system.py
```

---

## 🔑 Configuration

All secrets live in a local `.env` file (never committed — see [Security](#-security)). Copy `.env.example` and fill in only what you need:

| Component | Required keys |
|-----------|---------------|
| Newsletter generation | `GEMINI_API_KEY` *(free tier, recommended)* or `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` |
| Voice agent | `DAILY_API_KEY`, `DAILY_ROOM_URL`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY` |
| Intelligence engine | None required (public APIs / RSS); `GITHUB_TOKEN` raises rate limits |
| Alerts (optional) | `ALERT_WEBHOOK_URL` |

---

## ✨ The Unwind AI style

The generator reproduces the structure that made *The Unwind AI* one of the most impactful technical newsletters:

**Hook → Problem → Solution → Blueprint → Takeaway**, using emojis as structural markers (🎯 💡 🛠️ 📦) and a tone balancing runnable code with sharp commentary. The full style guide lives in [`style.md`](style.md).

---

## 🔒 Security

- **Never commit your `.env`.** It is already in `.gitignore`. The repository only ships `.env.example` with placeholder values.
- If a key is ever exposed, **rotate it** immediately on the provider's dashboard.
- Virtual environments (`venv/`, `venv_*/`) and generated outputs (`output_*.md`, `data/`) are git-ignored and must not be pushed.

---

## 🤲 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: fork, branch, follow the style guide, add tests, open a PR.

---

## 📄 License

[MIT](LICENSE) — © 2026 Zlarex, for the VoiceAISpace T-Bot collaboration.
