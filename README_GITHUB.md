# Voice AI Newsletter Generator

GitHub-ready documentation for the Voice AI Newsletter Generator project.

Overview
- Generates newsletters in the Shubham Saboo / Unwind AI style with a T-Bot authenticity balance.
- Main format DAILY_UNWIND, plus NEWSLETTER, TWEET, EMAIL, PODCAST, LINKEDIN, BRIEF.
- Multi-source content: RSS, ArXiv, HuggingFace, GitHub, etc.

Getting Started
- Prerequisites: Python 3.11+, dependencies from requirements.txt
- Keys: GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, etc. See .env.example
- Run tests: python test_system.py
- Run daily unwind: python veille_pipeline.py --days 7 --format daily_unwind

Repository Layout
- generator.py: core generator and templates
- veille_pipeline.py: CLI orchestration
- style.md: style guide (or condensed version in README_GITHUB)
- README.md: this document
- data/: outputs, latest_issue.md, archives
- .github/workflows/ci.yml: CI workflow
- .env.example: environment template

Contributing
- Fork, create feature branch, open PR
- Follow style guide; add tests
- Update docs as needed
