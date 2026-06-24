# Contributing to the Voice AI Newsletter Intelligence System

Thanks for your interest! This project was built for the **VoiceAISpace T-Bot** collaboration and is shared openly.

## How to contribute

1. **Fork** the repository and create a feature branch:
   ```bash
   git checkout -b feature/my-improvement
   ```
2. **Set up** your environment:
   ```bash
   python -m venv venv && pip install -r requirements.txt
   cp .env.example .env   # add your own keys
   ```
3. **Follow the style guide** in [`style.md`](style.md) for any newsletter-related changes.
4. **Add or update tests** and make sure they pass:
   ```bash
   python test_system.py
   ```
5. **Open a Pull Request** with a clear description of what changed and why.

## Ground rules

- **Never commit secrets.** Keep all keys in `.env` (git-ignored). Only `.env.example` with placeholders belongs in the repo.
- Keep PRs focused and small where possible.
- Match the existing code style and conventions.
- Update the documentation (`README.md` / `README.fr.md`) when behavior changes.

## Reporting issues

Open a GitHub issue describing the problem, the steps to reproduce, and the expected vs. actual behavior.
