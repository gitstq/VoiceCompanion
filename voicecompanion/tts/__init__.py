"""
VoiceCompanion TTS模块
"""

from .base import BaseTTS, TTSError
from .openai_tts import OpenAITTS
from .edge_tts import EdgeTTS
from .browser_tts import BrowserTTS

__all__ = [
    "BaseTTS",
    "TTSError",
    "OpenAITTS",
    "EdgeTTS",
    "BrowserTTS",
]
