"""
VoiceCompanion TTS模块 - 浏览器TTS实现

通过Web控制面板使用浏览器原生的SpeechSynthesis API进行语音合成。
"""

import logging
from typing import Optional

from .base import BaseTTS, TTSError

logger = logging.getLogger(__name__)


class BrowserTTS(BaseTTS):
    """浏览器TTS引擎

    通过Web控制面板使用浏览器原生的SpeechSynthesis API。
    此实现不直接生成音频数据，而是通过Web面板的JavaScript进行合成和播放。

    Attributes:
        voice: 语音名称
        rate: 语速（0.1-10）
        pitch: 音调（0-2）
        volume: 音量（0-1）
        _pending_text: 待合成的文本缓冲区

    Examples:
        >>> tts = BrowserTTS(voice="zh-CN")
        >>> tts.set_text("你好世界")
        >>> # Web面板会自动读取并合成
    """

    def __init__(
        self,
        voice: str = "",
        rate: float = 1.0,
        pitch: float = 1.0,
        volume: float = 1.0,
    ) -> None:
        """初始化浏览器TTS引擎

        Args:
            voice: 语音名称（空字符串表示使用默认）
            rate: 语速（0.1-10，默认1.0）
            pitch: 音调（0-2，默认1.0）
            volume: 音量（0-1，默认1.0）
        """
        self.voice = voice
        self.rate = rate
        self.pitch = pitch
        self.volume = volume
        self._pending_text: str = ""

    def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """设置待合成的文本

        注意：此方法不返回实际的音频数据。
        浏览器TTS通过Web面板的SpeechSynthesis API直接播放。
        返回空字节表示合成请求已接受。

        Args:
            text: 要合成的文本
            voice: 覆盖默认语音名称

        Returns:
            空字节（浏览器TTS不生成服务端音频）
        """
        self._pending_text = text
        logger.debug("浏览器TTS接收文本: %s", text[:100])
        return b""

    def get_pending_text(self) -> str:
        """获取待合成的文本

        Returns:
            待合成的文本内容
        """
        text = self._pending_text
        self._pending_text = ""
        return text

    def get_config(self) -> dict:
        """获取浏览器TTS的配置信息

        Returns:
            包含TTS配置的字典，用于Web面板初始化
        """
        return {
            "type": "browser",
            "voice": self.voice,
            "rate": self.rate,
            "pitch": self.pitch,
            "volume": self.volume,
        }

    def health_check(self) -> bool:
        """浏览器TTS始终可用（依赖浏览器支持）

        Returns:
            始终返回True
        """
        return True
