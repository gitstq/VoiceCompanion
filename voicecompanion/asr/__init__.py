"""
VoiceCompanion ASR模块
"""

from .base import BaseASR, ASRError
from .whisper import WhisperASR
from .browser_asr import BrowserASR
from .file_asr import FileASR

__all__ = [
    "BaseASR",
    "ASRError",
    "WhisperASR",
    "BrowserASR",
    "FileASR",
]
