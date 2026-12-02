"""Voice message handler for aiogram v3"""
import logging
from aiogram import Router, F
from aiogram.types import Message

logger = logging.getLogger(__name__)
voice_router = Router()

# Import voice recognition
try:
    from voice_whisper import handle_voice_message
    VOICE_ENABLED = True
except ImportError:
    VOICE_ENABLED = False
    logger.warning("voice_whisper module not found, voice recognition disabled")


@voice_router.message(F.voice | F.audio)
async def voice_handler(message: Message):
    """Handle voice messages using OpenAI Whisper"""
    if not VOICE_ENABLED:
        await message.reply("❌ Распознавание голоса не настроено")
        return
    
    try:
        # Send processing indicator
        processing = await message.reply("🎤 Распознаю голосовое сообщение...")
        
        # Transcribe
        text = await handle_voice_message(message, message.bot, language="ru")
        
        # Edit message with result
        await processing.edit_text(f"📝 Распознанный текст:\n\n{text}")
        
        logger.info(f"Voice transcribed for user {message.from_user.id}: {text[:50]}...")
    except Exception as e:
        logger.error(f"Voice transcription error: {e}")
        await message.reply(f"❌ Ошибка распознавания: {e}")
