"""
VoiceCompanion TTS模块 - OpenAI TTS API实现

通过OpenAI TTS API将文本转换为语音。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Optional

from .base import BaseTTS, TTSError

logger = logging.getLogger(__name__)


class OpenAITTS(BaseTTS):
    """OpenAI TTS引擎

    使用OpenAI的TTS API将文本转换为语音音频。

    Attributes:
        api_key: OpenAI API密钥
        model: TTS模型名称
        voice: 语音名称
        base_url: API基础URL

    Examples:
        >>> tts = OpenAITTS(api_key="sk-xxx", voice="alloy")
        >>> audio = tts.synthesize("你好世界")
    """

    def __init__(
        self,
        api_key: str = "",
        model: str = "tts-1",
        voice: str = "alloy",
        base_url: str = "https://api.openai.com/v1",
    ) -> None:
        """初始化OpenAI TTS引擎

        Args:
            api_key: OpenAI API密钥
            model: TTS模型名称（tts-1, tts-1-hd）
            voice: 语音名称（alloy, echo, fable, onyx, nova, shimmer）
            base_url: API基础URL
        """
        self.api_key = api_key
        self.model = model
        self.voice = voice
        self.base_url = base_url.rstrip("/")

    def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """将文本转换为语音

        Args:
            text: 要合成的文本
            voice: 覆盖默认语音名称

        Returns:
            MP3格式的音频数据

        Raises:
            TTSError: API调用失败
        """
        if not self.api_key:
            raise TTSError("未设置OpenAI API密钥")

        if not text.strip():
            return b""

        url = f"{self.base_url}/audio/speech"
        payload = {
            "model": self.model,
            "input": text,
            "voice": voice or self.voice,
            "response_format": "mp3",
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            response = urllib.request.urlopen(req, timeout=30)
            audio_data = response.read()
            logger.info("OpenAI TTS合成完成，音频大小: %d bytes", len(audio_data))
            return audio_data
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            logger.error("OpenAI TTS API错误 %d: %s", e.code, error_body)
            raise TTSError(f"OpenAI TTS API错误 {e.code}: {error_body}")
        except urllib.error.URLError as e:
            logger.error("OpenAI TTS API连接失败: %s", e.reason)
            raise TTSError(f"OpenAI TTS API连接失败: {e.reason}")

    def health_check(self) -> bool:
        """检查API是否可用

        Returns:
            API密钥是否已配置
        """
        return bool(self.api_key)
