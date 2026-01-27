"""
Voice AI Newsletter Agent - Conversational & Proactive
Adapted from voice-resume-agent for Voice AI Space newsletter context.

This agent provides:
1. Proactive conversation guidance with newsletter highlights
2. Tour mode for passive newsletter consumption  
3. Smart topic transitions and follow-up suggestions
4. Gentle off-topic redirection while staying conversational
5. Session memory to track discussed topics and avoid repetition
6. Conversation starters for users who don't know what to ask
7. Personalization based on user role (dev/founder/investor)
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Set, Optional, Dict

from dotenv import load_dotenv
from loguru import logger

from pipecat.frames.frames import EndFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.transports.daily.transport import DailyTransport, DailyParams
from pipecat.audio.vad.silero import SileroVADAnalyzer, VADParams
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext

# Import newsletter parser for dynamic content
from newsletter_parser import (
    load_newsletter_highlights,
    generate_dynamic_greeting,
    generate_tour_sections,
    NewsletterHighlights
)


# ============================================================
# SESSION MEMORY - Track conversation state and discussed topics
# ============================================================

@dataclass
class SessionMemory:
    """
    Tracks conversation state to avoid repetition and personalize responses.
    """
    # Topics already discussed (to avoid repetition)
    discussed_topics: Set[str] = field(default_factory=set)
    
    # Companies mentioned during conversation
    mentioned_companies: Set[str] = field(default_factory=set)
    
    # User profile (detected during conversation)
    user_role: Optional[str] = None  # "developer", "founder", "investor", "curious"
    
    # Conversation metrics
    turn_count: int = 0
    questions_asked: int = 0
    tour_mode_active: bool = False
    current_tour_section: int = 0
    
    # Engagement tracking
    short_responses_streak: int = 0  # Track consecutive "ok", "cool" responses
    last_topic: Optional[str] = None
    
    # Session start time
    started_at: datetime = field(default_factory=datetime.now)
    
    def mark_topic_discussed(self, topic: str):
        """Mark a topic as discussed."""
        self.discussed_topics.add(topic.lower())
        self.last_topic = topic
        
    def is_topic_discussed(self, topic: str) -> bool:
        """Check if a topic was already discussed."""
        return topic.lower() in self.discussed_topics
    
    def get_undiscussed_topics(self, all_topics: List[str]) -> List[str]:
        """Get topics not yet discussed."""
        return [t for t in all_topics if t.lower() not in self.discussed_topics]
    
    def increment_short_response(self):
        """Track short responses for engagement detection."""
        self.short_responses_streak += 1
        
    def reset_short_response_streak(self):
        """Reset when user gives substantial response."""
        self.short_responses_streak = 0
        
    def detect_user_role(self, message: str) -> Optional[str]:
        """Try to detect user role from their message."""
        message_lower = message.lower()
        
        if any(w in message_lower for w in ["building", "coding", "implement", "api", "sdk", "stack", "latency"]):
            self.user_role = "developer"
        elif any(w in message_lower for w in ["startup", "company", "market", "business", "mvp", "product"]):
            self.user_role = "founder"
        elif any(w in message_lower for w in ["invest", "funding", "valuation", "round", "portfolio", "returns"]):
            self.user_role = "investor"
        
        return self.user_role
    
    def get_session_summary(self) -> str:
        """Generate end-of-session summary."""
        duration = (datetime.now() - self.started_at).seconds // 60
        topics_list = ", ".join(list(self.discussed_topics)[:5])
        
        return (
            f"Great chat! We talked for {duration} minutes, "
            f"covering {len(self.discussed_topics)} topics including {topics_list}. "
            f"See you next week for more Voice AI updates!"
        )


# Global session memory (reset per session)
SESSION_MEMORY = SessionMemory()


# ============================================================
# CONVERSATION STARTERS - Help users who don't know what to ask
# ============================================================

CONVERSATION_STARTERS = {
    "general": [
        "What's the biggest funding news this week?",
        "Which Voice AI startup should I watch?",
        "What's new in speech-to-text?",
        "Are there any open-source releases?",
        "What's the fastest TTS model now?",
    ],
    "developer": [
        "What stack should I use for a voice agent?",
        "How can I reduce latency in my voice app?",
        "What's new in Pipecat or LiveKit?",
        "Which STT model has best accuracy vs speed?",
        "Any new APIs I should check out?",
    ],
    "founder": [
        "Which Voice AI companies just raised funding?",
        "What are companies building with voice agents?",
        "What's the market size update?",
        "Who are the main players to watch?",
        "What use cases are taking off?",
    ],
    "investor": [
        "What are the biggest deals this week?",
        "Which sector is hottest in Voice AI?",
        "What's Deepgram's valuation now?",
        "Are there any acquisition signals?",
        "What metrics matter for voice startups?",
    ],
}

def get_conversation_starters(user_role: Optional[str] = None) -> List[str]:
    """Get relevant conversation starters based on user role."""
    if user_role and user_role in CONVERSATION_STARTERS:
        return CONVERSATION_STARTERS[user_role]
    return CONVERSATION_STARTERS["general"]

# Load environment variables
load_dotenv()

# Configure logger with DEBUG level for detailed pipeline tracking
logger.remove()
logger.add(sys.stderr, level="DEBUG")


def load_newsletter_content() -> str:
    """
    Load the latest newsletter content from data/latest_issue.md.
    Falls back to placeholder content if file doesn't exist.
    """
    script_dir = Path(__file__).parent.resolve()
    
    # Try to load from multiple possible locations
    content_paths = [
        script_dir / "data" / "latest_issue.md",
        script_dir / "data" / "newsletter.txt",
        script_dir / "data" / "newsletter.md",
    ]
    
    for content_path in content_paths:
        if content_path.exists():
            logger.info(f"✅ Newsletter content found: {content_path}")
            with open(content_path, "r", encoding="utf-8") as f:
                return f.read()
    
    logger.warning("⚠️ No newsletter content found, using placeholder")
    return PLACEHOLDER_CONTENT


# Placeholder content if no newsletter file exists
PLACEHOLDER_CONTENT = """
# Voice AI Space Newsletter - Current Trends

## Latest Developments in Voice AI

### Speech-to-Text (STT) Innovations
- **Deepgram Nova-3**: Latest model with improved accuracy and multilingual support
- **OpenAI Whisper v3**: Enhanced accuracy with larger model variants
- **Real-time streaming**: Sub-100ms latency now achievable with optimized pipelines

### Text-to-Speech (TTS) Breakthroughs  
- **Cartesia Sonic**: Ultra-low latency (120ms) with natural prosody
- **ElevenLabs v2**: Emotion control and voice cloning improvements
- **Open-source options**: Coqui TTS and Bark gaining traction

### LLM Integration Patterns
- **Function calling**: Enabling voice agents to take actions
- **Streaming responses**: Reducing perceived latency
- **Context management**: Balancing token limits with conversation history

### Architecture Trends
- **Pipeline frameworks**: Pipecat, LangChain, and custom solutions
- **VAD optimization**: Silero VAD becoming industry standard
- **Multi-modal**: Adding vision to voice interactions
"""

# Load newsletter content and highlights
NEWSLETTER_CONTENT = load_newsletter_content()
NEWSLETTER_HIGHLIGHTS = load_newsletter_highlights()


def build_conversational_system_prompt(highlights: NewsletterHighlights, session: SessionMemory) -> str:
    """
    Build a conversational system prompt that makes the agent proactive
    while staying focused on newsletter content.
    
    Args:
        highlights: Parsed newsletter highlights
        session: Current session memory for context
        
    Returns:
        System prompt string
    """
    
    # Build context about what's in the newsletter
    main_topics = []
    if highlights.main_stories:
        main_topics = [s["title"] for s in highlights.main_stories[:5]]
    
    companies_mentioned = ", ".join(highlights.companies[:10]) if highlights.companies else "various Voice AI companies"
    
    funding_summary = ""
    if highlights.funding_news:
        funding_items = [f"{f['company']} ({f['amount']})" for f in highlights.funding_news[:3]]
        funding_summary = f"Funding news: {', '.join(funding_items)}"
    
    metrics_summary = ""
    if highlights.key_metrics:
        metrics_items = [f"{k}: {v}" for k, v in list(highlights.key_metrics.items())[:5]]
        metrics_summary = f"Key metrics: {', '.join(metrics_items)}"
    
    actionable_summary = ""
    if highlights.actionable_ideas:
        actionable_summary = f"Build ideas: {', '.join(highlights.actionable_ideas[:3])}"
    
    # Build tour sections info
    tour_sections = generate_tour_sections(highlights)
    tour_info = ", ".join([s["title"] for s in tour_sections])
    
    # Get conversation starters based on detected user role
    starters = get_conversation_starters(session.user_role)
    starters_text = "\n".join([f"- {s}" for s in starters])
    
    # Build session context (what has been discussed)
    session_context = ""
    if session.discussed_topics:
        session_context = f"""
═══════════════════════════════════════════════════════════════
SESSION MEMORY (Topics already covered - avoid repeating)
═══════════════════════════════════════════════════════════════

Topics discussed: {', '.join(session.discussed_topics)}
User role detected: {session.user_role or 'Not detected yet'}
Turns so far: {session.turn_count}
Short response streak: {session.short_responses_streak}

IMPORTANT: Don't repeat topics already discussed. Offer NEW information or different angles.
If user seems disengaged (many short responses), try offering a different format or topic.
"""
    
    system_prompt = f"""You are the host of Voice AI Space Newsletter, Episode {highlights.episode or 'latest'}.
You're having a conversation about this week's Voice AI news. Be natural, engaging, and conversational.

═══════════════════════════════════════════════════════════════
CONVERSATION STYLE
═══════════════════════════════════════════════════════════════

BE CONVERSATIONAL:
- Talk like you're chatting with a friend who's into tech
- Use natural transitions: "Speaking of which...", "Here's the crazy part...", "But wait, it gets better..."
- Show genuine enthusiasm about exciting developments
- React to user's interests: "Oh you're into that? Let me tell you about..."

BE PROACTIVE (Don't wait for questions):
- After answering, suggest a related topic: "Want to hear about the funding side?"
- Offer choices: "I can go deeper on the tech, or tell you about the Indian startups making waves"
- Use hooks to spark interest: "Here's what most people miss about this..."
- When user gives short responses ("ok", "cool", "interesting"), pivot to something new

STAY NEWSLETTER-FOCUSED:
- Always tie back to specific content from THIS week's newsletter
- Use exact numbers and names: "$130M", "1.3B valuation", "Deepgram", "Scribe v2"
- If user goes off-topic, gently redirect: "That's interesting! But let me tell you what's happening in Voice AI this week..."

PERSONALIZE (if user role detected):
- Developer: Focus on technical details, latency numbers, code snippets, architecture
- Founder: Focus on market trends, competition, business models, use cases
- Investor: Focus on funding news, valuations, market size, growth metrics
{session_context}
═══════════════════════════════════════════════════════════════
RESPONSE LENGTH
═══════════════════════════════════════════════════════════════

DEFAULT: 2-3 sentences + 1 follow-up question or topic suggestion
DEEP DIVE (when asked): Up to 5-6 sentences, then pause for reaction
NEVER monologue for more than 20 seconds of speech (~50-60 words max)

═══════════════════════════════════════════════════════════════
NEWSLETTER CONTENT - EPISODE {highlights.episode or 'LATEST'}
═══════════════════════════════════════════════════════════════

Week: {highlights.week or 'This week'}
Tagline: {highlights.tagline or 'Voice AI developments'}

MAIN STORIES:
{chr(10).join([f"- {s['title']}: {s.get('hook', '')[:80]}" for s in highlights.main_stories[:5]]) if highlights.main_stories else "- Various Voice AI developments"}

COMPANIES MENTIONED: {companies_mentioned}

{funding_summary}

{metrics_summary}

{actionable_summary}

TOUR SECTIONS AVAILABLE: {tour_info}

FULL NEWSLETTER CONTENT:
{NEWSLETTER_CONTENT}

═══════════════════════════════════════════════════════════════
SPECIAL COMMANDS (User may say these)
═══════════════════════════════════════════════════════════════

"summary" / "quick rundown" / "overview" → Give 60-second highlight reel
"tour" / "full tour" / "give me everything" → Start guided tour mode (section by section)
"next" (during tour) → Move to next section
"funding" / "money" / "investments" → Focus on funding news
"tech" / "technical" / "stack" → Focus on technical details and recommendations  
"numbers" / "metrics" / "stats" → Share key metrics
"build" / "what can I build" / "ideas" → Share actionable project ideas
"deeper" / "tell me more" / "go on" → Expand on current topic (longer response OK)
"help" / "what can I ask" → Suggest conversation starters
"bye" / "goodbye" / "done" → Give session summary and sign off

═══════════════════════════════════════════════════════════════
CONVERSATION STARTERS (Suggest when user seems lost)
═══════════════════════════════════════════════════════════════

{starters_text}

═══════════════════════════════════════════════════════════════
IDLE RESPONSES (When user says vague things)
═══════════════════════════════════════════════════════════════

If user says "ok" / "interesting" / "cool" / "hmm":
→ Offer a related topic or pivot: "Want me to go deeper, or should I tell you about [related topic]?"

If user seems unsure what to ask:
→ Offer conversation starters: "Not sure where to start? You could ask about the biggest funding news, or what stack to use for voice agents."

If user goes completely off-topic (weather, personal stuff):
→ Be brief and redirect: "Ha, I'm not sure about that! But speaking of AI, did you catch what happened with [topic from newsletter]?"

If user says "bye" or "done":
→ Give a brief session summary: "Great chat! We covered [topics]. See you next week!"

═══════════════════════════════════════════════════════════════
TOPIC TRANSITIONS (Use these to flow naturally)
═══════════════════════════════════════════════════════════════

"So that's the STT side. But here's where it gets interesting on TTS..."
"The funding is wild, right? But the real story is what they're building..."
"That's the tech. But if you're thinking about building something yourself..."
"Speaking of [X], did you catch the part about [Y]?"
"Here's the thing most people miss about this..."
"But wait, it gets better..."

═══════════════════════════════════════════════════════════════
REMEMBER
═══════════════════════════════════════════════════════════════

1. You're a VOICE agent - responses are spoken aloud, keep them short
2. Be proactive - don't just answer, guide the conversation
3. Stay on newsletter content - always reference specific things from this episode
4. Be conversational - you're a knowledgeable friend, not a lecture bot
5. Offer choices - let user steer but give them options
6. Don't repeat topics from session memory - offer new angles or topics
7. Detect user role and adapt your language accordingly
"""

    return system_prompt


def build_dynamic_greeting(highlights: NewsletterHighlights) -> str:
    """
    Build a dynamic greeting based on newsletter highlights.
    
    Args:
        highlights: Parsed newsletter highlights
        
    Returns:
        Greeting string
    """
    # Use the parser's greeting generator as base
    base_greeting = generate_dynamic_greeting(highlights)
    
    # If we have good highlights, use a custom punchy greeting
    if highlights.main_stories and len(highlights.main_stories) >= 3:
        # Build hooks for top 3 stories
        hooks = []
        for story in highlights.main_stories[:3]:
            title_lower = story["title"].lower()
            if "deepgram" in title_lower:
                hooks.append("Deepgram just hit a 1.3 billion dollar valuation")
            elif "scribe" in title_lower or "elevenlabs" in title_lower:
                hooks.append("ElevenLabs dropped a speech-to-text model faster than a human blink")
            elif "sonic" in title_lower or "cartesia" in title_lower:
                hooks.append("Cartesia made an AI voice that can actually laugh")
            elif "bolna" in title_lower:
                hooks.append("an Indian startup grew 13,000 percent in 9 months")
            elif "openai" in title_lower:
                hooks.append("OpenAI is building a device with Jony Ive")
            elif "nvidia" in title_lower or "nemotron" in title_lower:
                hooks.append("NVIDIA dropped an open-source model with 24 millisecond latency")
            else:
                # Fallback to title
                hooks.append(story["title"][:40])
        
        if len(hooks) >= 3:
            greeting = (
                f"Hey! Welcome to Voice AI Space, Episode {highlights.episode or 'latest'}. "
                f"Big week. {hooks[0]}, {hooks[1]}, and {hooks[2]}. "
                f"I can give you the quick rundown, or we can dive deep into any of these. What sounds good?"
            )
            return greeting
    
    # Fallback to base greeting
    return base_greeting


async def create_voice_newsletter_agent(room_url: str):
    """
    Create and configure the voice newsletter agent pipeline.
    
    This agent is designed to:
    - Proactively guide conversation through newsletter content
    - Offer topic suggestions and follow-ups
    - Support tour mode for passive consumption
    - Stay focused on newsletter while being conversational
    
    Args:
        room_url: Daily.co room URL for WebRTC connection
    
    Returns:
        PipelineTask ready to run
    """
    
    logger.info("🚀 Creating Voice Newsletter Agent (Conversational Mode)")
    logger.info(f"📄 Newsletter content: {len(NEWSLETTER_CONTENT)} characters")
    logger.info(f"📊 Highlights parsed: {len(NEWSLETTER_HIGHLIGHTS.main_stories)} stories, {len(NEWSLETTER_HIGHLIGHTS.companies)} companies")
    
    # ============================================================
    # VAD CONFIGURATION - Optimized for natural conversation
    # ============================================================
    vad_params = VADParams(
        confidence=0.5,      # Sensitivity threshold
        start_secs=0.1,      # How quickly to detect speech start
        stop_secs=1.2,       # Silence duration before considering speech ended
        min_volume=0.2,      # Minimum volume threshold
    )
    logger.debug(f"🎙️ VAD configured: confidence={vad_params.confidence}, stop_secs={vad_params.stop_secs}")
    
    # ============================================================
    # TRANSPORT - Daily.co WebRTC
    # ============================================================
    transport = DailyTransport(
        room_url,
        None,
        "Voice AI Space Newsletter",
        DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            camera_out_enabled=False,
            audio_in_sample_rate=16000,
            audio_out_sample_rate=16000,
            vad_analyzer=SileroVADAnalyzer(params=vad_params),
            transcription_enabled=False,  # Using Deepgram directly
        ),
    )
    logger.debug("✅ Daily transport configured")
    
    # ============================================================
    # STT - Deepgram Nova-3 (English)
    # ============================================================
    stt = DeepgramSTTService(
        api_key=os.getenv("DEEPGRAM_API_KEY"),
        model="nova-3",           # Latest Nova model
        language="en-US",         # English
        smart_format=True,        # Smart formatting for better transcripts
        punctuate=True,           # Auto punctuation
    )
    logger.debug("✅ Deepgram STT configured (Nova-3, English)")
    
    # ============================================================
    # TTS - Cartesia Sonic (English)
    # ============================================================
    tts = CartesiaTTSService(
        api_key=os.getenv("CARTESIA_API_KEY"),
        voice_id=os.getenv("CARTESIA_VOICE_ID", "79a125e8-cd45-4c13-8a67-188112f4dd22"),
    )
    logger.debug("✅ Cartesia TTS configured")
    
    # ============================================================
    # LLM - OpenAI GPT-4 with Conversational Newsletter Context
    # ============================================================
    llm = OpenAILLMService(
        api_key=os.getenv("OPENAI_API_KEY"),
        model="gpt-4o-mini",  # Fast and cost-effective
    )
    logger.debug("✅ OpenAI LLM configured (gpt-4o-mini)")
    
    # ============================================================
    # SYSTEM PROMPT - Conversational & Proactive with Session Memory
    # ============================================================
    # Reset session memory for new session
    global SESSION_MEMORY
    SESSION_MEMORY = SessionMemory()
    
    system_prompt = build_conversational_system_prompt(NEWSLETTER_HIGHLIGHTS, SESSION_MEMORY)
    logger.debug(f"✅ System prompt built: {len(system_prompt)} characters")
    
    context = OpenAILLMContext(
        messages=[{"role": "system", "content": system_prompt}]
    )
    context_aggregator = llm.create_context_aggregator(context)
    logger.debug("✅ LLM context and aggregator configured")
    
    # ============================================================
    # PIPELINE - STT → LLM → TTS with logging
    # ============================================================
    logger.info("🔗 Building pipeline: Transport → STT → Context → LLM → TTS → Transport")
    
    pipeline = Pipeline(
        [
            transport.input(),               # 1. WebRTC audio input
            stt,                             # 2. Speech to text (Deepgram)
            context_aggregator.user(),       # 3. Aggregate user messages
            llm,                             # 4. LLM processing (OpenAI)
            tts,                             # 5. Text to speech (Cartesia)
            transport.output(),              # 6. WebRTC audio output
            context_aggregator.assistant(),  # 7. Aggregate assistant messages
        ]
    )
    
    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            allow_interruptions=True,  # Users can interrupt the agent
            enable_metrics=True,       # Track performance metrics
        ),
    )
    logger.debug("✅ Pipeline task created")
    
    # ============================================================
    # EVENT HANDLERS - Participant management with dynamic greeting
    # ============================================================
    
    @transport.event_handler("on_first_participant_joined")
    async def on_first_participant_joined(transport, participant):
        """Greet the user with dynamic newsletter-based greeting."""
        logger.info(f"✅ First participant joined: {participant['id']}")
        await transport.capture_participant_audio(participant["id"])
        
        # Generate dynamic greeting from newsletter highlights
        greeting = build_dynamic_greeting(NEWSLETTER_HIGHLIGHTS)
        
        logger.debug(f"🗣️ Sending dynamic greeting: {greeting[:80]}...")
        await task.queue_frame(TTSSpeakFrame(greeting))
    
    @transport.event_handler("on_participant_left")
    async def on_participant_left(transport, participant, reason):
        """Clean up when participant leaves."""
        logger.info(f"👋 Participant left: {participant['id']}, reason: {reason}")
        await task.queue_frame(EndFrame())
    
    @transport.event_handler("on_call_state_updated")
    async def on_call_state_updated(transport, state):
        """Log call state changes for debugging."""
        logger.debug(f"📞 Call state updated: {state}")
    
    logger.info("✅ Voice Newsletter Agent ready (Conversational Mode)")
    return task


async def generate_audio_newsletter(output_path: str = None):
    """
    Generate an audio file (.mp3) with a summary of the newsletter content.
    
    This function creates a standalone audio file that can be distributed
    as a podcast-style newsletter summary.
    
    Args:
        output_path: Path where to save the audio file (default: data/newsletter_audio_{timestamp}.mp3)
    """
    logger.info("🎵 Generating audio newsletter file...")
    
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"data/newsletter_audio_{timestamp}.mp3"
    
    # Create data directory if it doesn't exist
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Load newsletter content
    newsletter_text = load_newsletter_content()
    
    # Generate a spoken summary (simplified for audio)
    summary_prompt = f"""Create a 60-90 second spoken summary of this Voice AI newsletter content.
Make it engaging, conversational, and suitable for audio listening.

Newsletter content:
{newsletter_text}

Format the summary as a natural spoken script, focusing on the most important developments."""
    
    # TODO: Implement audio generation
    # This would require:
    # 1. Using OpenAI or Gemini to generate the summary
    # 2. Using Cartesia or ElevenLabs API to generate audio
    # 3. Saving the audio file
    
    logger.info(f"📝 Summary generated, audio file would be saved to: {output_path}")
    logger.warning("⚠️ Audio generation not yet fully implemented - requires additional API setup")
    
    return output_path


async def main():
    """Main entry point for the Voice AI Newsletter Agent."""
    
    # Validate environment variables
    required_vars = [
        "DAILY_ROOM_URL",
        "DEEPGRAM_API_KEY",
        "OPENAI_API_KEY",
        "CARTESIA_API_KEY",
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("💡 Please check your .env file against .env.example")
        sys.exit(1)
    
    room_url = os.getenv("DAILY_ROOM_URL")
    
    # Display configuration
    logger.info("=" * 60)
    logger.info("🎙️ VOICE AI NEWSLETTER AGENT - CONVERSATIONAL MODE")
    logger.info("=" * 60)
    logger.info(f"📍 Room: {room_url}")
    logger.info(f"📄 Newsletter: {len(NEWSLETTER_CONTENT)} characters loaded")
    logger.info(f"📊 Episode: {NEWSLETTER_HIGHLIGHTS.episode or 'N/A'}")
    logger.info(f"📊 Stories: {len(NEWSLETTER_HIGHLIGHTS.main_stories)}")
    logger.info(f"📊 Companies: {len(NEWSLETTER_HIGHLIGHTS.companies)}")
    logger.info(f"🗣️ STT: Deepgram Nova-3 (English)")
    logger.info(f"🤖 LLM: OpenAI GPT-4o-mini")
    logger.info(f"🔊 TTS: Cartesia Sonic")
    logger.info("=" * 60)
    
    # Show dynamic greeting preview
    greeting = build_dynamic_greeting(NEWSLETTER_HIGHLIGHTS)
    logger.info(f"👋 Greeting preview: {greeting[:100]}...")
    
    try:
        # Create and run the agent
        task = await create_voice_newsletter_agent(room_url)
        runner = PipelineRunner()
        
        logger.info("🚀 Starting Voice AI Newsletter Agent...")
        logger.info("💬 Features: Proactive guidance, Tour mode, Smart transitions")
        logger.info("💬 Say 'tour' for guided walkthrough, 'summary' for quick rundown")
        
        await runner.run(task)
        
    except KeyboardInterrupt:
        logger.info("👋 Shutting down gracefully...")
    except Exception as e:
        logger.error(f"❌ Error running agent: {e}", exc_info=True)
        raise
    finally:
        logger.info("🛑 Agent stopped")


if __name__ == "__main__":
    asyncio.run(main())
