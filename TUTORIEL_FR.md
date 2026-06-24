# Tutoriel : Voice AI Newsletter System

## Guide Complet pour Générer et Tester la Newsletter du 12-19 Janvier 2025

---

## Table des Matières

1. [Prérequis](#1-prérequis)
2. [Structure du Projet](#2-structure-du-projet)
3. [Configuration Initiale](#3-configuration-initiale)
4. [Générer une Newsletter](#4-générer-une-newsletter)
5. [Tester l'Agent CLI](#5-tester-lagent-cli)
6. [Lancer l'Agent Vocal (WebRTC)](#6-lancer-lagent-vocal-webrtc)
7. [Personnalisation](#7-personnalisation)
8. [Dépannage](#8-dépannage)

---

## 1. Prérequis

### APIs Requises (au moins une)

| Service | Gratuit? | Utilisation |
|---------|----------|-------------|
| **Gemini** | Oui | Génération newsletter + Agent CLI |
| **OpenAI** | Non (pay-as-you-go) | Agent CLI (GPT-4o-mini) |
| **Deepgram** | Oui (tier gratuit) | STT pour l'agent vocal |
| **Cartesia** | Oui (tier gratuit) | TTS pour l'agent vocal |
| **Daily.co** | Oui (tier gratuit) | WebRTC pour l'agent vocal |

### Logiciels Requis

```bash
# Windows: Python 3.10+ avec pip
python --version  # Doit être >= 3.10

# Pour l'agent vocal: WSL Ubuntu (Daily.co ne fonctionne pas sur Windows natif)
wsl --install  # Si pas installé
```

---

## 2. Structure du Projet

```
newsletter/
├── data/
│   ├── manual_content_jan2025.json  # Contenu manuel injecté
│   ├── latest_issue.md              # Dernière newsletter générée
│   └── archive/                     # Archives des newsletters
├── curator.py                       # Filtrage par pertinence Voice AI
├── generator.py                     # Génération avec Gemini/GPT
├── veille_pipeline.py               # Pipeline CLI principal
├── cli_agent.py                     # Agent conversationnel texte
├── voice_newsletter_agent.py        # Agent vocal WebRTC
├── newsletter_parser.py             # Parse la newsletter pour l'agent
├── alerts.py                        # Détection d'alertes (funding, etc.)
└── test_system.py                   # Tests automatisés
```

---

## 3. Configuration Initiale

### 3.1 Cloner et Installer

```bash
# Naviguer vers le projet
cd "C:\Users\MZayim\Desktop\Projet\Voice Ai Space\Ia vocaux\zlarex\newsletter"

# Activer l'environnement virtuel
.\venv\Scripts\activate  # Windows
# OU
source venv/bin/activate  # Linux/WSL

# Installer les dépendances (si pas fait)
pip install -r requirements.txt
```

### 3.2 Configurer les API Keys

Créer/éditer le fichier `.env` :

```env
# LLM - Au moins un requis
GEMINI_API_KEY=AIzaSy...                    # Gratuit - https://aistudio.google.com/app/apikey
OPENAI_API_KEY=sk-proj-...                  # Payant - https://platform.openai.com/api-keys

# Pour l'agent vocal (optionnel)
DEEPGRAM_API_KEY=...                        # https://console.deepgram.com/
CARTESIA_API_KEY=...                        # https://play.cartesia.ai/
DAILY_API_KEY=...                           # https://dashboard.daily.co/

# Optionnel
ANTHROPIC_API_KEY=sk-ant-...               # Claude
```

### 3.3 Vérifier l'Installation

```bash
python test_system.py
```

Résultat attendu :
```
============================================================
RESULTS
============================================================
  [PASS] Imports
  [PASS] Curator
  [PASS] Alerts
  [PASS] Cache
  [PASS] Parser
  [PASS] Manual Injection
  [PASS] Keyword Coverage
  [PASS] Alert Patterns
============================================================
All tests passed!
```

---

## 4. Générer une Newsletter

### 4.1 Méthode 1: Contenu Manuel (Recommandé pour débuter)

```bash
# Générer avec le contenu pré-curé de janvier 2025
python veille_pipeline.py --inject data/manual_content_jan2025.json --inject-only --format daily_unwind
```

### 4.2 Méthode 2: Collection Automatique + Manuel

```bash
# Collecter les 7 derniers jours + ajouter contenu manuel
python veille_pipeline.py --days 7 --inject data/manual_content_jan2025.json --format daily_unwind
```

### 4.3 Méthode 3: Collection Automatique Pure

```bash
# Collecter automatiquement depuis RSS, ArXiv, HuggingFace
python veille_pipeline.py --days 7 --format daily_unwind
```

### 4.4 Options Disponibles

| Option | Description |
|--------|-------------|
| `--days N` | Collecter les N derniers jours |
| `--inject FILE` | Injecter du contenu depuis un fichier JSON |
| `--inject-only` | Utiliser UNIQUEMENT le contenu injecté |
| `--format FORMAT` | `daily_unwind` (recommandé), `newsletter`, `summary`, `tweet_thread` |
| `--min-score N` | Score minimum de pertinence (défaut: 2.0) |
| `--dry-run` | Voir ce qui serait collecté sans générer |

### 4.5 Résultat

La newsletter est sauvegardée dans `data/latest_issue.md`

---

## 5. Tester l'Agent CLI

L'agent CLI permet de tester les conversations avec la newsletter sans WebRTC.

### 5.1 Test Rapide Automatisé

```bash
python cli_agent.py --quick-test
```

Exemple de sortie :
```
🤖 Agent: Hey! Welcome to Voice AI Space. Voice Agent Latency Just Hit Warp Speed...

👤 You: What's the biggest news this week?
🤖 Agent: The biggest news is ElevenLabs Scribe v2 boasting sub-150ms STT...

👤 You: Tell me about the funding
🤖 Agent: Actually, we didn't cover funding this week...
```

### 5.2 Mode Interactif

```bash
python cli_agent.py
```

Commandes disponibles :
- `summary` - Résumé rapide de la newsletter
- `tour` - Visite guidée
- `funding` - Focus sur les levées de fonds
- `tech` - Focus sur les développements techniques
- `help` - Aide
- `quit` - Quitter

### 5.3 Avec Audio (TTS)

```bash
python cli_agent.py --audio
```

Nécessite `CARTESIA_API_KEY` ou `ELEVENLABS_API_KEY`.

---

## 6. Lancer l'Agent Vocal (WebRTC)

**Important:** L'agent vocal nécessite WSL Ubuntu car `daily-python` ne fonctionne pas sur Windows natif.

### 6.1 Configuration WSL

```bash
# Ouvrir WSL Ubuntu
wsl

# Naviguer vers le projet (depuis WSL)
cd /mnt/c/Users/MZayim/Desktop/Projet/'Voice Ai Space'/'Ia vocaux'/zlarex/newsletter

# Activer l'environnement virtuel Ubuntu
source venv_ubuntu/bin/activate

# OU créer un nouvel environnement
python3 -m venv venv_ubuntu
source venv_ubuntu/bin/activate
pip install -r requirements.txt
```

### 6.2 Créer une Room Daily.co

```bash
# Option 1: Via le dashboard Daily.co
# https://dashboard.daily.co/rooms -> Create Room

# Option 2: Via l'API (dans WSL)
curl -X POST https://api.daily.co/v1/rooms \
  -H "Authorization: Bearer $DAILY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "voice-ai-newsletter"}'
```

### 6.3 Lancer l'Agent

```bash
# Dans WSL
python voice_newsletter_agent.py --room-url https://your-domain.daily.co/voice-ai-newsletter
```

### 6.4 Rejoindre la Room

Ouvrir dans un navigateur :
```
https://your-domain.daily.co/voice-ai-newsletter
```

L'agent vocal répondra à vos questions sur la newsletter !

---

## 7. Personnalisation

### 7.1 Ajouter du Contenu Manuel

Créer un fichier JSON dans `data/` :

```json
{
  "metadata": {
    "description": "Ma veille Voice AI",
    "week": "January 20-27, 2025",
    "episode": 43
  },
  "items": [
    {
      "title": "Titre de l'actualité",
      "url": "https://...",
      "source": "TechCrunch",
      "published_date": "2025-01-20",
      "summary": "Description détaillée...",
      "tags": ["funding", "stt", "nom-entreprise"]
    }
  ]
}
```

Tags recommandés :
- `funding`, `seed`, `series-a`, `series-b`, `acquisition`
- `stt`, `tts`, `voice-agents`, `llm`, `multimodal`
- Noms d'entreprises: `deepgram`, `elevenlabs`, `cartesia`, `pipecat`, etc.

### 7.2 Modifier le Style

Éditer `style.md` pour changer le ton de la newsletter.

### 7.3 Ajouter des Keywords

Éditer `curator.py` section `VOICE_AI_KEYWORDS` pour ajouter des termes à détecter.

---

## 8. Dépannage

### Problème: "OpenAI quota exceeded"

**Solution:** L'agent CLI bascule automatiquement vers Gemini. Ou configurer Gemini comme LLM principal.

### Problème: "daily-python not found" sur Windows

**Solution:** Utiliser WSL Ubuntu pour l'agent vocal.

```bash
wsl
cd /mnt/c/Users/.../newsletter
source venv_ubuntu/bin/activate
```

### Problème: Newsletter vide ou trop courte

**Solutions:**
1. Vérifier que le fichier JSON contient des items
2. Réduire `--min-score` (ex: `--min-score 1.0`)
3. Ajouter plus de tags pertinents au contenu

### Problème: Emojis ne s'affichent pas (Windows)

**Solution:** Déjà corrigé dans le code avec `sys.stdout.reconfigure(encoding='utf-8')`.

### Problème: Agent ne répond pas correctement

**Solutions:**
1. Vérifier que `data/latest_issue.md` existe et contient du contenu
2. Régénérer la newsletter: `python veille_pipeline.py --inject-only ...`

---

## Commandes Rapides

```bash
# 1. Générer newsletter Janvier 2025
python veille_pipeline.py --inject data/manual_content_jan2025.json --inject-only --format daily_unwind

# 2. Tester l'agent CLI
python cli_agent.py --quick-test

# 3. Mode interactif
python cli_agent.py

# 4. Lancer tests
python test_system.py

# 5. Agent vocal (WSL uniquement)
# wsl
# source venv_ubuntu/bin/activate
# python voice_newsletter_agent.py --room-url https://...
```

---

## Améliorations Récentes (Janvier 2025)

1. **Piper TTS Local** - Pipecat 0.0.101 intègre maintenant PiperTTSService pour du TTS offline
2. **Kokoro TTS Local** - Alternative légère avec le modèle Kokoro-82M
3. **Auto-fallback LLM** - L'agent CLI bascule automatiquement vers Gemini si OpenAI échoue
4. **ElevenLabs Scribe v2** - STT sub-150ms maintenant documenté dans les keywords
5. **User Turn Strategies** - Pipecat 0.0.99+ permet un contrôle fin des tours de parole

---

## Support

Pour toute question, consulter :
- Le code source commenté
- Les tests dans `test_system.py`
- Les logs détaillés avec `--verbose` (si disponible)

Bonne génération de newsletters ! 🚀🎙️
