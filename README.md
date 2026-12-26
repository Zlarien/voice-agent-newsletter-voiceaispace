# Voice AI Newsletter

Collects a week of Voice AI news, ranks it by relevance and drafts a newsletter with an LLM, for people who follow voice technology.

![Streamlit interface after a fetch over the last 3 days: 131 items found, 80 kept, sorted by category with a relevance score](docs/ui.png)

[Version française](README.fr.md) · [Configuration and all commands](docs/configuration.md)

🇫🇷 Veille Voice AI automatisée : collecte, tri par pertinence, puis brouillon de newsletter écrit par un LLM.

## Try it

Python 3.11. No API key is needed for the dry run (collect and rank, no writing).

```bash
git clone https://github.com/Zlarien/voice-agent-newsletter-voiceaispace.git
cd voice-agent-newsletter-voiceaispace
python -m venv venv
venv/Scripts/python -m pip install -r requirements.txt     # Linux, macOS: venv/bin/python
venv/Scripts/python veille_pipeline.py --days 7 --dry-run
```

Output on 25 December 2026, Windows (your counts will differ):

```text
📊 Items collected: 154
📊 Items curated: 91
```

Browser interface (the screenshot above): `venv/Scripts/python -m streamlit run intelligence_engine.py`, then "Fetch Content".

To write an issue, copy `.env.example` to `.env`, add a key, then run `venv/Scripts/python veille_pipeline.py --days 7 --provider gemini`. The result goes to `data/latest_issue.md`.

## How it works

```mermaid
flowchart LR
  A[RSS, arXiv, Hugging Face, GitHub] --> B[veille_pipeline.py]
  M[Manual JSON] --> B
  B --> C[curator.py: score and deduplicate]
  C --> D[generator.py: Gemini, OpenAI or Claude]
  S[style.md] -.-> D
  D --> E[data/latest_issue.md]
  C --> U[intelligence_engine.py: Streamlit]
```

Read these first: [`veille_pipeline.py`](veille_pipeline.py) (the whole run), [`curator.py`](curator.py) (scoring), [`generator.py`](generator.py) (prompts, providers, output formats).

## Tests

```text
$ pytest -q -p no:warnings
8 passed
```

They call no LLM. The first import of the LLM libraries took close to 3 minutes on the Windows laptop used for this run.

## Limits

- The voice agent (`voice_newsletter_agent.py`) was not restarted. It imports `openai_llm_context`, which Pipecat 1.19.0 no longer ships, and the Pipecat version is not pinned.
- An LLM draft can invent figures. The prompt asks for sources only, so check every number before sending an issue.
- Collection relies on public feeds and APIs: a source can return nothing on a given day.
- The default provider is OpenAI. Pass `--provider gemini` to use a Gemini key.

## Context

Built from January to June 2026 during a short collaboration with [Voice AI Space](https://voiceaispace.com). Restarted on 24 December 2026: 168 items read, 109 kept, 1 issue written. Much of the code was written with a coding agent.

## License

[MIT](LICENSE)
