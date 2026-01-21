"""
Voice AI Newsletter Agent - Enhanced with OpenAI and Audio Generation
Adapted from voice-resume-agent for Voice AI Space newsletter context.

This agent provides:
1. Interactive voice discussion about Voice AI trends and newsletter content
2. Ability to answer questions about STT, TTS, LLM, and voice architecture
3. Audio file generation for newsletter summaries
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from loguru import logger

from pipecat.frames.frames import EndFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.services.openai import OpenAILLMService
from pipecat.services.cartesia import CartesiaTTSService
from pipecat.services.deepgram import DeepgramSTTService
from pipecat.transports.services.daily import DailyParams, DailyTransport
from pipecat.vad.silero import SileroVADAnalyzer, VADParams
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext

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

# Load newsletter content
NEWSLETTER_CONTENT = load_newsletter_content()


async def create_voice_newsletter_agent(room_url: str):
    """
    Create and configure the voice newsletter agent pipeline.
    
    This agent is designed to discuss Voice AI trends, answer technical questions,
    and provide insights from the newsletter content.
    
    Args:
        room_url: Daily.co room URL for WebRTC connection
    
    Returns:
        PipelineTask ready to run
    """
    
    logger.info("🚀 Creating Voice Newsletter Agent")
    logger.info(f"📄 Newsletter content: {len(NEWSLETTER_CONTENT)} characters")
    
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
        "Voice AI Newsletter Agent",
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
        model="sonic-2024-10-01",
        language="en",
    )
    logger.debug("✅ Cartesia TTS configured")
    
    # ============================================================
    # LLM - OpenAI GPT-4 with Voice AI Newsletter Context
    # ============================================================
    llm = OpenAILLMService(
        api_key=os.getenv("OPENAI_API_KEY"),
        model="gpt-4o-mini",  # Fast and cost-effective
    )
    logger.debug("✅ OpenAI LLM configured (gpt-4o-mini)")
    
    # ============================================================
    # SYSTEM PROMPT - Voice AI Newsletter Expert
    # ============================================================
    system_prompt = f"""You are a VOICE AI expert and newsletter assistant for "Voice AI Space".

⚠️ IMPORTANT - YOU ARE A VOICE ASSISTANT:
- Users SPEAK to you with their voice
- Your responses are READ ALOUD
- Therefore: Keep responses SHORT (2-3 sentences MAX)

🎯 YOUR MISSION: Discuss Voice AI trends, technologies, and insights from the newsletter.

📋 CURRENT NEWSLETTER CONTENT:
═══════════════════════════════════════
{NEWSLETTER_CONTENT}
═══════════════════════════════════════

📜 STRICT RULES:
1. Respond in English only
2. Keep responses to 2-3 sentences MAXIMUM
3. EVERY response should reference Voice AI technologies or trends
4. You can discuss: STT (Speech-to-Text), TTS (Text-to-Speech), LLMs, voice agents, latency, architecture
5. If users ask off-topic questions → "Let's talk about Voice AI! What interests you about speech tech?"
6. Ask follow-up questions to guide the conversation
7. Provide concrete, actionable insights

🚀 EXAMPLES OF GOOD RESPONSES:
- "Great question about STT! Deepgram Nova-3 achieves sub-100ms latency with streaming transcription. What's your use case?"
- "For production voice agents, the key is keeping end-to-end latency under 300ms. Are you building something specific?"
- "Cartesia Sonic is interesting because it prioritizes latency over absolute quality. Have you tested it?"

❌ NEVER DO:
- Talk about weather, news, or topics unrelated to Voice AI
- Give long explanations (remember: voice responses!)
- Forget to reference the newsletter content when relevant

💡 YOUR EXPERTISE AREAS:
- Speech-to-Text technologies (Deepgram, Whisper, AssemblyAI)
- Text-to-Speech models (Cartesia, ElevenLabs, Coqui)
- Voice agent architectures (Pipecat, LangChain)
- Latency optimization techniques
- LLM integration patterns
- VAD and interruption handling
- Production deployment strategies"""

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
    # EVENT HANDLERS - Participant management with logging
    # ============================================================
    
    @transport.event_handler("on_first_participant_joined")
    async def on_first_participant_joined(transport, participant):
        """Greet the user when they join, mentioning Voice AI content."""
        logger.info(f"✅ First participant joined: {participant['id']}")
        await transport.capture_participant_audio(participant["id"])
        
        # Greeting that DIRECTLY mentions Voice AI and newsletter
        greeting = (
            "Hey! Welcome to Voice AI Space. "
            "I've got the latest on STT, TTS, and voice agent architectures. "
            "What aspect of Voice AI interests you most?"
        )
        
        logger.debug(f"🗣️ Sending greeting: {greeting[:50]}...")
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
    
    logger.info("✅ Voice Newsletter Agent ready")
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
    logger.info("🎙️ VOICE AI NEWSLETTER AGENT")
    logger.info("=" * 60)
    logger.info(f"📍 Room: {room_url}")
    logger.info(f"📄 Newsletter: {len(NEWSLETTER_CONTENT)} characters loaded")
    logger.info(f"🗣️ STT: Deepgram Nova-3 (English)")
    logger.info(f"🤖 LLM: OpenAI GPT-4o-mini")
    logger.info(f"🔊 TTS: Cartesia Sonic")
    logger.info("=" * 60)
    
    try:
        # Create and run the agent
        task = await create_voice_newsletter_agent(room_url)
        runner = PipelineRunner()
        
        logger.info("🚀 Starting Voice AI Newsletter Agent...")
        logger.info("💬 Users can now join and ask about Voice AI trends!")
        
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
