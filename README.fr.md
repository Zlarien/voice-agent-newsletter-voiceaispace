# Système d'Intelligence Newsletter Voice AI 🎙️

> 🇬🇧 **English version → [README.md](README.md)**

Un système Python qui **agrège, trie, génère et discute** l'actualité de la Voice AI — combinant un moteur de veille, un générateur de newsletter propulsé par LLM (dans le style *Unwind AI / Shubham Saboo*) et un **agent vocal** temps réel construit avec Pipecat.

---

## 🤝 À propos du projet

Ce projet a été réalisé dans le cadre d'une **courte collaboration pour [VoiceAISpace](https://voiceaispace.com) — le projet T-Bot**.

L'objectif : offrir à la communauté Voice AI Space un pipeline complet pour suivre un écosystème qui évolue très vite — de la veille technique automatisée jusqu'à une newsletter prête à publier, avec un agent vocal conversationnel qui mêle **le ton humble et authentique de T-Bot** à **la densité technique de Shubham Saboo**.

> ℹ️ Ce dépôt est un livrable de cette collaboration. Il est partagé par transparence et comme pièce de portfolio. Voir la [LICENSE](LICENSE) pour les conditions d'utilisation.

---

## 🧩 Composants

Le système forme un pipeline unique : **Agréger → Trier → Générer → Discuter**

| Composant | Fichier | Rôle |
|-----------|---------|------|
| 🔍 **Moteur de veille** | `intelligence_engine.py` | Application Streamlit qui agrège le contenu Voice AI (ArXiv, Hugging Face, RSS, GitHub…) avec scoring de pertinence |
| 📝 **Générateur de contenu** | `generator.py` | Rédacteur de newsletter par LLM (Gemini / OpenAI / Claude) suivant le blueprint Unwind AI |
| 🛰️ **Pipeline de veille** | `veille_pipeline.py` | Orchestrateur CLI : collecte → tri → génération en une commande |
| 🤖 **Agent vocal** | `voice_newsletter_agent.py` | Agent conversationnel temps réel qui commente la newsletter (Pipecat + Daily.co + Deepgram + Cartesia) |
| 🗂️ **Curateur** | `curator.py` | Scoring, catégorisation et déduplication des éléments collectés |
| 🔔 **Alertes** | `alerts.py` | Notifications « breaking news » (webhook Slack / Discord) |
| ⏰ **Planificateur** | `scheduler.py` | Exécutions automatiques récurrentes |

Modules de support : `content_cache.py`, `newsletter_parser.py`, `cli_agent.py`, `test_system.py`.
Référence de style : [`style.md`](style.md). Notes de fond : [`UNWIND_AI_TAKEOVER.md`](UNWIND_AI_TAKEOVER.md), [`VOICE_AGENT_COMPARISON.md`](VOICE_AGENT_COMPARISON.md).

---

## 🚀 Démarrage rapide

### Prérequis
- **Python 3.11+**
- Des clés API uniquement pour les composants que vous souhaitez utiliser (voir le tableau plus bas)

### Installation

```bash
git clone https://github.com/Zlarien/newsletter.git
cd newsletter

python -m venv venv
# Windows :  venv\Scripts\activate
# macOS/Linux :  source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env   # puis éditez .env avec vos propres clés
```

### Lancer

```bash
# Générer une newsletter sur les 7 derniers jours (pipeline de veille)
python veille_pipeline.py --days 7 --format daily_unwind

# Simulation (aucun appel API / aucun coût LLM)
python veille_pipeline.py --days 7 --dry-run

# Lancer le moteur de veille (interface navigateur)
streamlit run intelligence_engine.py

# Démarrer l'agent vocal temps réel
python voice_newsletter_agent.py

# Lancer les tests
python test_system.py
```

---

## 🔑 Configuration

Tous les secrets vivent dans un fichier `.env` local (jamais versionné — voir [Sécurité](#-sécurité)). Copiez `.env.example` et ne remplissez que ce dont vous avez besoin :

| Composant | Clés requises |
|-----------|---------------|
| Génération de newsletter | `GEMINI_API_KEY` *(offre gratuite, recommandé)* ou `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` |
| Agent vocal | `DAILY_API_KEY`, `DAILY_ROOM_URL`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY` |
| Moteur de veille | Aucune requise (APIs publiques / RSS) ; `GITHUB_TOKEN` augmente les limites |
| Alertes (optionnel) | `ALERT_WEBHOOK_URL` |

---

## ✨ Le style Unwind AI

Le générateur reproduit la structure qui a fait de *The Unwind AI* l'une des newsletters techniques les plus marquantes :

**Accroche → Problème → Solution → Blueprint → À retenir**, avec des emojis comme marqueurs structurels (🎯 💡 🛠️ 📦) et un ton qui équilibre code exécutable et commentaire incisif. Le guide de style complet se trouve dans [`style.md`](style.md).

---

## 🔒 Sécurité

- **Ne committez jamais votre `.env`.** Il est déjà dans `.gitignore`. Le dépôt ne contient que `.env.example` avec des valeurs fictives.
- Si une clé est exposée, **révoquez-la / régénérez-la** immédiatement sur le dashboard du fournisseur.
- Les environnements virtuels (`venv/`, `venv_*/`) et les sorties générées (`output_*.md`, `data/`) sont ignorés par Git et ne doivent pas être poussés.

---

## 🤲 Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md). En résumé : forkez, créez une branche, suivez le guide de style, ajoutez des tests, ouvrez une PR.

---

## 📄 Licence

[MIT](LICENSE) — © 2026 Zlarex, pour la collaboration VoiceAISpace T-Bot.
