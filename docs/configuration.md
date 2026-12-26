# Configuration and commands

## Files

| File | Role |
|------|------|
| `veille_pipeline.py` | Command line run: collect, rank, write |
| `curator.py` | Scoring, categories, deduplication |
| `generator.py` | Newsletter and other formats (Gemini, OpenAI, Claude) |
| `intelligence_engine.py` | Streamlit interface |
| `alerts.py` | Funding and launch alerts, Slack or Discord webhook |
| `scheduler.py` | Recurring runs |
| `voice_newsletter_agent.py` | Voice agent on Pipecat, Daily, Deepgram, Cartesia (see the limits in the README) |
| `cli_agent.py` | Text chat about the latest issue |
| `content_cache.py`, `newsletter_parser.py` | Local cache, issue parsing |
| `test_system.py` | Tests |

## Keys

Keys go in a local `.env` file, copied from `.env.example`. It is git-ignored: never commit it, and rotate any key that leaks.

| Use | Variables |
|-----|-----------|
| Writing an issue | one of `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` |
| Voice agent | `DAILY_API_KEY`, `DAILY_ROOM_URL`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY` |
| Interface and dry run | none; `GITHUB_TOKEN` raises the GitHub rate limit |
| Alerts | `ALERT_WEBHOOK_URL` |

`GEMINI_MODEL` overrides the Gemini model (default: `gemini-3.8-flash`).

## Pipeline options

```bash
python veille_pipeline.py --help
python veille_pipeline.py --days 14 --min-score 3.0
python veille_pipeline.py --format linkedin     # newsletter, daily_unwind, tweet, podcast, email, linkedin, brief
python veille_pipeline.py --inject my_items.json   # add your own items (file you create)
python veille_pipeline.py --alerts
```

`my_items.json` format (`published_date` is `YYYY-MM-DD`):

```json
{
  "items": [
    {
      "title": "Title of the news item",
      "url": "https://example.com/article",
      "source": "Source name",
      "published_date": "2026-12-20",
      "summary": "One or two sentences.",
      "tags": ["stt"]
    }
  ]
}
```

## Writing style

The default format (`daily_unwind`) follows the structure of The Unwind AI: hook, problem, solution, blueprint, takeaway. The guide is in [`style.md`](../style.md).
