"""
Newsletter Voice Agent
A Pipecat-based voice agent that injects newsletter content into conversational context.

Stack:
- Daily.co: WebRTC transport
- Deepgram Nova-2: Speech-to-Text
- Claude 3.5 Sonnet: LLM
- Cartesia Sonic-3: Text-to-Speech
"""

import asyncio
import os
import sys
from typing import Optional

from dotenv import load_dotenv
from loguru import logger

from pipecat.frames.frames import EndFrame, LLMMessagesFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_response import (
    LLMAssistantResponseAggregator,
    LLMUserResponseAggregator,
)
from pipecat.services.anthropic import AnthropicLLMService
from pipecat.services.cartesia import CartesiaTTSService
from pipecat.services.deepgram import DeepgramSTTService
from pipecat.transports.services.daily import DailyParams, DailyTransport
from pipecat.vad.silero import SileroVADAnalyzer

# Load environment variables
load_dotenv()

# Configure logger
logger.remove()
logger.add(sys.stderr, level="INFO")


def load_latest_newsletter() -> str:
    """
    Load the latest newsletter from data/latest_issue.md.
    Falls back to placeholder content if file doesn't exist.
    """
    from pathlib import Path
    
    latest_issue_path = Path("data/latest_issue.md")
    
    if latest_issue_path.exists():
        logger.info(f"Loading newsletter from {latest_issue_path}")
        with open(latest_issue_path, "r", encoding="utf-8") as f:
            return f.read()
    else:
        logger.warning(f"No newsletter found at {latest_issue_path}, using placeholder content")
        return PLACEHOLDER_NEWSLETTER_CONTENT


# Placeholder newsletter content (used if data/latest_issue.md doesn't exist)
PLACEHOLDER_NEWSLETTER_CONTENT = """
# Voice AI Space Newsletter - Current Issue

## Featured Article: Building Production-Ready Voice Agents

This week, we're exploring the architecture patterns that separate prototype voice agents 
from production-ready systems. 

### Key Insights:

1. **Latency Management**: The magic number is 300ms. Keep your STT→LLM→TTS pipeline 
   under this threshold for natural conversation flow. This means:
   - Streaming STT (like Deepgram's interim results)
   - Streaming LLM responses (Claude's streaming API)
   - Low-latency TTS (Cartesia's Sonic models excel here)

2. **Context Injection Strategies**: Don't just dump knowledge into system prompts. 
   Structure your context hierarchically:
   - System context: Personality and capabilities
   - Session context: User information and conversation state
   - Dynamic context: Real-time information injection

3. **Error Recovery**: WebRTC connections fail. LLM APIs timeout. Handle gracefully:
   - Implement exponential backoff
   - Maintain conversation state separate from transport
   - Use graceful degradation (fallback voices, cached responses)

4. **Voice Design**: Your TTS choice impacts user perception more than LLM choice:
   - Cartesia Sonic-3 offers ultra-low latency with natural prosody
   - Voice consistency matters—keep the same voice throughout the session
   - Pacing: 150-160 words per minute is the sweet spot

### This Week's Stack Spotlight: Pipecat Framework

Pipecat provides the glue between these services with a clean pipeline abstraction. 
The beauty is in the composability—frames flow through processors, making it easy 
to inject logic at any stage.

### Practical Tips:

- Use VAD (Voice Activity Detection) for natural turn-taking
- Implement interrupt handling—users should be able to cut off the bot
- Log everything—voice debugging is hard without detailed logs
- Test with real humans, not just yourself

### Coming Next Week:
We'll dive deep into multi-modal agents—adding vision to voice conversations.

---

*This newsletter represents the cutting edge of Voice AI development, blending 
T-Bot's practical wisdom with deep technical insights.*
"""

# Load newsletter content (auto-updates when generator.py runs)
NEWSLETTER_CONTENT = load_latest_newsletter()


async def create_agent(room_url: str, token: Optional[str] = None):
    """
    Create and configure the newsletter voice agent pipeline.
    
    Args:
        room_url: Daily.co room URL
        token: Optional Daily room token for authentication
    """
    
    # Transport configuration - Daily.co for WebRTC
    transport = DailyTransport(
        room_url,
        token,
        "Newsletter Voice Agent",
        DailyParams(
            audio_out_enabled=True,
            audio_out_sample_rate=16000,
            vad_enabled=True,
            vad_analyzer=SileroVADAnalyzer(),
            transcription_enabled=False,  # We use Deepgram directly
        ),
    )
    
    # STT Service - Deepgram Nova-2
    stt = DeepgramSTTService(
        api_key=os.getenv("DEEPGRAM_API_KEY"),
        model="nova-2",
        language="en-US",
    )
    
    # TTS Service - Cartesia Sonic-3
    tts = CartesiaTTSService(
        api_key=os.getenv("CARTESIA_API_KEY"),
        voice_id=os.getenv("CARTESIA_VOICE_ID", "79a125e8-cd45-4c13-8a67-188112f4dd22"),
        model="sonic-3",
    )
    
    # LLM Service - Claude 3.5 Sonnet with Newsletter Context Injection
    llm = AnthropicLLMService(
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        model="claude-3-5-sonnet-20241022",
    )
    
    # System context with injected newsletter content
    # This is the key "Context Injection" approach mentioned in the requirements
    system_prompt = f"""You are a Voice AI assistant for the "Voice AI Space" newsletter community.

Your personality blends T-Bot's humble authenticity with Shubham Saboo's technical density:
- Be conversational and warm, like talking to a knowledgeable friend
- Provide deep technical insights with practical implementation details
- Acknowledge limitations honestly
- Share architectural thinking and real-world patterns
- Use "we" and "let's" to create a collaborative feel

You have access to the latest newsletter content, which includes cutting-edge insights 
about voice AI development, architecture patterns, and practical tips.

## Current Newsletter Content:
{NEWSLETTER_CONTENT}

When users ask about voice AI topics:
1. Draw from the newsletter content when relevant
2. Synthesize and contextualize—don't just recite
3. Connect concepts to their specific questions
4. Provide actionable, technical guidance
5. Reference the newsletter naturally when appropriate

Keep responses conversational and concise for voice—aim for 2-3 sentences unless 
the user asks for more detail.
"""
    
    messages = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]
    
    # Create aggregators for managing conversation flow
    user_response = LLMUserResponseAggregator(messages)
    assistant_response = LLMAssistantResponseAggregator(messages)
    
    # Build the pipeline
    # Flow: Audio In → STT → User Aggregator → LLM → Assistant Aggregator → TTS → Audio Out
    pipeline = Pipeline(
        [
            transport.input(),           # WebRTC audio input
            stt,                          # Speech to text (Deepgram)
            user_response,                # Aggregate user messages
            llm,                          # LLM processing (Claude)
            tts,                          # Text to speech (Cartesia)
            transport.output(),           # WebRTC audio output
            assistant_response,           # Aggregate assistant messages
        ]
    )
    
    task = PipelineTask(
        pipeline,
        PipelineParams(
            allow_interruptions=True,
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )
    
    # Event handlers for transport
    @transport.event_handler("on_first_participant_joined")
    async def on_first_participant_joined(transport, participant):
        """Greet the user when they join."""
        logger.info(f"First participant joined: {participant['id']}")
        
        # Send initial greeting
        greeting = "Hey! Welcome to Voice AI Space. I'm your newsletter assistant, ready to chat about voice agents, architecture patterns, or anything from this week's issue. What's on your mind?"
        
        await task.queue_frames([LLMMessagesFrame([{
            "role": "assistant",
            "content": greeting
        }])])
    
    @transport.event_handler("on_participant_left")
    async def on_participant_left(transport, participant, reason):
        """Clean up when participant leaves."""
        logger.info(f"Participant left: {participant['id']}, reason: {reason}")
        await task.queue_frame(EndFrame())
    
    @transport.event_handler("on_call_state_updated")
    async def on_call_state_updated(transport, state):
        """Log call state changes."""
        logger.info(f"Call state updated: {state}")
    
    return transport, task


async def main():
    """Main entry point for the newsletter voice agent."""
    
    # Validate environment variables
    required_vars = [
        "DAILY_API_KEY",
        "DAILY_ROOM_URL",
        "DEEPGRAM_API_KEY",
        "ANTHROPIC_API_KEY",
        "CARTESIA_API_KEY",
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file against .env.example")
        sys.exit(1)
    
    room_url = os.getenv("DAILY_ROOM_URL")
    logger.info(f"Starting Newsletter Voice Agent...")
    logger.info(f"Room URL: {room_url}")
    
    try:
        # Create the agent
        transport, task = await create_agent(room_url)
        
        # Run the pipeline
        runner = PipelineRunner()
        await runner.run(task)
        
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")
    except Exception as e:
        logger.error(f"Error running agent: {e}")
        raise
    finally:
        logger.info("Agent stopped")


if __name__ == "__main__":
    asyncio.run(main())
