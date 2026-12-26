# Système d'Intelligence Newsletter Voice AI 🎙️

> 🇬🇧 **English version → [README.md](README.md)**

Un système Python qui collecte une semaine d'actualité Voice AI, la trie par pertinence et rédige un brouillon de newsletter avec un LLM. Le générateur suit la structure de The Unwind AI.

## Contexte

Construit de janvier à juin 2026 pendant une courte collaboration avec [Voice AI Space](https://voiceaispace.com). Relancé le 24 décembre 2026 : 168 éléments lus, 109 gardés, 1 numéro écrit. Le code a été écrit en grande partie avec un agent de code.

---

## 🧩 Composants

Le pipeline : **Agréger → Trier → Générer**

| Composant | Fichier | Rôle |
|-----------|---------|------|
| 🔍 **Moteur de veille** | `intelligence_engine.py` | Application Streamlit qui agrège le contenu Voice AI (ArXiv, Hugging Face, RSS, GitHub…) avec scoring de pertinence |
| 📝 **Générateur de contenu** | `generator.py` | Rédacteur de newsletter par LLM (Gemini / OpenAI / Claude) suivant le blueprint Unwind AI |
| 🛰️ **Pipeline de veille** | `veille_pipeline.py` | Orchestrateur CLI : collecte → tri → génération en une commande |
| 🤖 **Agent vocal** | `voice_newsletter_agent.py` | Agent vocal sur Pipecat, Daily.co, Deepgram, Cartesia. Ne démarre pas (voir Limites) |
| 🗂️ **Curateur** | `curator.py` | Scoring, catégorisation et déduplication des éléments collectés |
| 🔔 **Alertes** | `alerts.py` | Notifications « breaking news » (webhook Slack / Discord) |
| ⏰ **Planificateur** | `scheduler.py` | Exécutions automatiques récurrentes |

Modules de support : `content_cache.py`, `newsletter_parser.py`, `cli_agent.py`, `test_system.py`.
Référence de style : [`style.md`](style.md).

---

## 🚀 Démarrage rapide

### Prérequis
- **Python 3.11+**
- Des clés API uniquement pour les composants que vous souhaitez utiliser (voir le tableau plus bas)

### Installation

```bash
git clone https://github.com/Zlarien/voice-agent-newsletter-voiceaispace.git
cd voice-agent-newsletter-voiceaispace

python -m venv venv
# Windows :  venv\Scripts\activate
# macOS/Linux :  source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env   # puis éditez .env avec vos propres clés
```

### Lancer

```bash
# Générer une newsletter sur les 7 derniers jours (pipeline de veille)
python veille_pipeline.py --days 7 --format daily_unwind --provider gemini

# Simulation (aucun appel API / aucun coût LLM)
python veille_pipeline.py --days 7 --dry-run

# Lancer le moteur de veille (interface navigateur)
streamlit run intelligence_engine.py

# Lancer les tests
python test_system.py
```

---

## 🔑 Configuration

Tous les secrets vivent dans un fichier `.env` local (jamais versionné, voir [Sécurité](#-sécurité)). Copiez `.env.example` et ne remplissez que ce dont vous avez besoin :

| Composant | Clés requises |
|-----------|---------------|
| Génération de newsletter | `GEMINI_API_KEY` *(offre gratuite, recommandé)* ou `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` |
| Agent vocal | `DAILY_API_KEY`, `DAILY_ROOM_URL`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY` |
| Moteur de veille | Aucune requise (APIs publiques / RSS) ; `GITHUB_TOKEN` augmente les limites |
| Alertes (optionnel) | `ALERT_WEBHOOK_URL` |

---

## Limites

- L'agent vocal (`voice_newsletter_agent.py`) ne démarre pas en l'état et n'a pas été relancé : il importe `openai_llm_context`, que Pipecat 1.19.0 ne fournit plus, et la version de Pipecat n'est pas fixée.
- Un brouillon écrit par un LLM peut inventer des chiffres. La consigne demande de s'en tenir aux sources : vérifiez chaque nombre avant d'envoyer un numéro.
- La collecte dépend de flux et d'API publics : une source peut ne rien renvoyer un jour donné.
- Le fournisseur par défaut est OpenAI. Ajoutez `--provider gemini` pour utiliser une clé Gemini.

Le guide de style est dans [`style.md`](style.md).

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

[MIT](LICENSE) · © 2026 Zlarex, pour la collaboration VoiceAISpace T-Bot.
