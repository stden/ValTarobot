"""
Universal Voice Recognition Module using OpenAI Whisper API
Supports aiogram v3, python-telegram-bot and raw usage

Usage:
    from voice_whisper import VoiceRecognizer, handle_voice_message
    
    # For aiogram v3:
    @router.message(F.voice)
    async def voice_handler(message: Message):
        text = await handle_voice_message(message, bot)
        await message.reply(f"Распознано: {text}")
    
    # For python-telegram-bot:
    async def voice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = await handle_voice_message(update.message, context.bot)
        await update.message.reply_text(f"Распознано: {text}")
"""

import os
import logging
import tempfile
import aiohttp
import aiofiles
from pathlib import Path
from typing import Optional, Union

logger = logging.getLogger(__name__)

# OpenAI Whisper API endpoint
WHISPER_API_URL = "https://api.openai.com/v1/audio/transcriptions"

class VoiceRecognizer:
    """Voice recognition using OpenAI Whisper API"""
    
    def __init__(self, api_key: Optional[str] = None, language: str = "ru"):
        """
        Initialize voice recognizer
        
        Args:
            api_key: OpenAI API key (or use OPENAI_API_KEY env var)
            language: Default language for transcription (ru, en, uz, etc.)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.language = language
        self.model = "whisper-1"
    
    async def transcribe_file(self, file_path: Union[str, Path]) -> str:
        """Transcribe audio file to text"""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        async with aiofiles.open(file_path, "rb") as f:
            audio_data = await f.read()
        
        return await self.transcribe_bytes(audio_data, file_path.name)
    
    async def transcribe_bytes(self, audio_data: bytes, filename: str = "audio.ogg") -> str:
        """Transcribe audio bytes to text"""
        logger.info(f"Transcribing {len(audio_data)} bytes ({filename})")
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        # Create form data
        data = aiohttp.FormData()
        data.add_field("file", audio_data, filename=filename, content_type="audio/ogg")
        data.add_field("model", self.model)
        data.add_field("language", self.language)
        data.add_field("response_format", "json")
        
        async with aiohttp.ClientSession() as session:
            async with session.post(WHISPER_API_URL, headers=headers, data=data) as response:
                if response.status != 200:
                    error = await response.text()
                    logger.error(f"Whisper API error: {error}")
                    raise Exception(f"Whisper API error: {error}")
                
                result = await response.json()
                text = result.get("text", "").strip()
                logger.info(f"Transcribed: {text[:50]}...")
                return text


# Global instance (initialized on first use)
_recognizer: Optional[VoiceRecognizer] = None

def get_recognizer() -> VoiceRecognizer:
    """Get or create global VoiceRecognizer instance"""
    global _recognizer
    if _recognizer is None:
        _recognizer = VoiceRecognizer()
    return _recognizer


async def download_telegram_file(bot, file_id: str) -> bytes:
    """Download file from Telegram by file_id"""
    # Get file info
    file = await bot.get_file(file_id)
    
    # Handle different bot library APIs
    if hasattr(file, 'file_path'):
        file_path = file.file_path
    elif hasattr(file, 'path'):
        file_path = file.path
    else:
        raise ValueError("Unknown bot library - can't get file path")
    
    # Download file
    if hasattr(bot, 'download_file'):
        # python-telegram-bot style
        with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp:
            await bot.download_file(file_path, tmp.name)
            async with aiofiles.open(tmp.name, "rb") as f:
                data = await f.read()
            os.unlink(tmp.name)
            return data
    else:
        # aiogram style - download via HTTP
        token = bot.token if hasattr(bot, 'token') else bot._token
        url = f"https://api.telegram.org/file/bot{token}/{file_path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                return await response.read()


async def handle_voice_message(message, bot, language: str = "ru") -> str:
    """
    Handle voice message from Telegram
    
    Works with both aiogram and python-telegram-bot
    
    Args:
        message: Telegram message object (aiogram Message or PTB Message)
        bot: Bot instance
        language: Language for transcription
    
    Returns:
        Transcribed text
    """
    # Get voice or audio
    voice = getattr(message, 'voice', None) or getattr(message, 'audio', None)
    if not voice:
        raise ValueError("No voice or audio in message")
    
    # Get file_id
    file_id = voice.file_id
    
    # Check duration (max 5 minutes for reasonable cost)
    duration = getattr(voice, 'duration', 0)
    if hasattr(duration, 'seconds'):
        duration = duration.seconds
    if duration > 300:
        raise ValueError("Voice message too long (max 5 minutes)")
    
    # Download file
    audio_data = await download_telegram_file(bot, file_id)
    
    # Transcribe
    recognizer = get_recognizer()
    recognizer.language = language
    
    return await recognizer.transcribe_bytes(audio_data, "voice.ogg")


# Convenience decorators for different frameworks

def aiogram_voice_handler(router, language: str = "ru"):
    """Decorator to add voice handler to aiogram router"""
    from aiogram import F
    from aiogram.types import Message
    
    @router.message(F.voice | F.audio)
    async def _voice_handler(message: Message):
        try:
            text = await handle_voice_message(message, message.bot, language)
            await message.reply(f"🎤 Распознано:\n\n{text}")
        except Exception as e:
            logger.error(f"Voice transcription error: {e}")
            await message.reply(f"❌ Ошибка распознавания: {e}")
    
    return _voice_handler


if __name__ == "__main__":
    import asyncio
    
    async def test():
        recognizer = VoiceRecognizer()
        print(f"Voice recognizer initialized, model={recognizer.model}")
    
    asyncio.run(test())
