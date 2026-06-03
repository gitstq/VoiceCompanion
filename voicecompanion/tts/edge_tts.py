"""
VoiceCompanion TTS模块 - Edge TTS实现

使用Microsoft Edge浏览器的免费TTS服务将文本转换为语音。
通过直接HTTP请求Edge的TTS WebSocket接口实现。
"""

import json
import logging
import struct
import urllib.request
import urllib.error
import uuid
from typing import Optional

from .base import BaseTTS, TTSError

logger = logging.getLogger(__name__)


class EdgeTTS(BaseTTS):
    """Edge TTS引擎

    使用Microsoft Edge浏览器的免费TTS服务。
    无需API密钥，支持多种语言和语音。

    Attributes:
        voice: 语音名称
        rate: 语速调整
        volume: 音量调整

    Examples:
        >>> tts = EdgeTTS(voice="zh-CN-XiaoxiaoNeural")
        >>> audio = tts.synthesize("你好世界")
    """

    TRUSTED_CLIENT_TOKEN = "6A5AA1D4EAFF4E9FB37E23D6846D526B"
    WSS_URL = "wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1"

    def __init__(
        self,
        voice: str = "zh-CN-XiaoxiaoNeural",
        rate: str = "+0%",
        volume: str = "+0%",
    ) -> None:
        """初始化Edge TTS引擎

        Args:
            voice: 语音名称（如 zh-CN-XiaoxiaoNeural, en-US-JennyNeural）
            rate: 语速调整（如 +20%, -10%, +0%）
            volume: 音量调整（如 +20%, -10%, +0%）
        """
        self.voice = voice
        self.rate = rate
        self.volume = volume

    def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """将文本转换为语音

        使用Edge TTS REST API进行合成。

        Args:
            text: 要合成的文本
            voice: 覆盖默认语音名称

        Returns:
            MP3格式的音频数据

        Raises:
            TTSError: 合成失败
        """
        if not text.strip():
            return b""

        selected_voice = voice or self.voice

        try:
            audio_data = self._synthesize_via_rest(text, selected_voice)
            if audio_data:
                logger.info("Edge TTS合成完成，音频大小: %d bytes", len(audio_data))
                return audio_data
        except Exception as e:
            logger.warning("Edge TTS REST合成失败: %s，尝试备用方法", e)

        # 备用方法：使用简单的SSML构建请求
        try:
            audio_data = self._synthesize_via_ssml(text, selected_voice)
            logger.info("Edge TTS SSML合成完成，音频大小: %d bytes", len(audio_data))
            return audio_data
        except Exception as e:
            raise TTSError(f"Edge TTS合成失败: {e}")

    def _synthesize_via_rest(self, text: str, voice: str) -> bytes:
        """通过REST API合成语音

        Args:
            text: 文本内容
            voice: 语音名称

        Returns:
            音频数据
        """
        # 构建SSML
        ssml = (
            f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
            f'<voice name="{voice}">'
            f'<prosody pitch="+0Hz" rate="{self.rate}" volume="{self.volume}">'
            f'{text}'
            f'</prosody>'
            f'</voice>'
            f'</speak>'
        )

        # 使用Edge的TTS REST端点
        url = "https://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1"
        headers = {
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
            "User-Agent": "Mozilla/5.0",
        }

        req = urllib.request.Request(
            url,
            data=ssml.encode("utf-8"),
            headers=headers,
            method="POST",
        )

        response = urllib.request.urlopen(req, timeout=30)
        return response.read()

    def _synthesize_via_ssml(self, text: str, voice: str) -> bytes:
        """通过SSML备用端点合成语音

        Args:
            text: 文本内容
            voice: 语音名称

        Returns:
            音频数据
        """
        request_id = str(uuid.uuid4()).replace("-", "")

        # 构建请求体
        payload = [
            {
                "context": {
                    "synthesis": {
                        "audio": {
                            "metadataoptions": {
                                "sentenceBoundaryEnabled": "false",
                                "wordBoundaryEnabled": "true",
                            },
                            "outputFormat": "audio-24khz-48kbitrate-mono-mp3",
                        }
                    }
                }
            },
            self._make_ssml_request(text, voice, request_id),
        ]

        url = f"https://{self.WSS_URL.split('://')[1].split('/')[0]}/consumer/speech/synthesize/readaloud/edge/v1/trustedclient"
        headers = {
            "Content-Type": "application/json",
            "Origin": "chrome-extension://jdiccldimpoeibdkdkagfjhlkjfjofdk",
            "User-Agent": "Mozilla/5.0",
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        response = urllib.request.urlopen(req, timeout=30)
        return response.read()

    @staticmethod
    def _make_ssml_request(text: str, voice: str, request_id: str) -> dict:
        """构建SSML请求体

        Args:
            text: 文本内容
            voice: 语音名称
            request_id: 请求ID

        Returns:
            请求字典
        """
        return {
            "request": {
                "id": f"SSML-{request_id}",
                "content": (
                    f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
                    f'<voice name="{voice}">{text}</voice></speak>'
                ),
            }
        }

    def list_voices(self, language: str = "") -> list:
        """列出可用的语音

        Args:
            language: 语言过滤（如 zh, en），为空则返回所有

        Returns:
            语音信息列表
        """
        try:
            url = "https://speech.platform.bing.com/consumer/speech/synthesize/readaloud/voices/list?trustedclienttoken=6A5AA1D4EAFF4E9FB37E23D6846D526B"
            req = urllib.request.Request(url, method="GET")
            response = urllib.request.urlopen(req, timeout=10)
            result = json.loads(response.read().decode("utf-8"))

            voices = result if isinstance(result, list) else []
            if language:
                voices = [v for v in voices if language.lower() in v.get("Locale", "").lower()]

            return voices
        except Exception as e:
            logger.warning("获取Edge TTS语音列表失败: %s", e)
            return []

    def health_check(self) -> bool:
        """检查Edge TTS是否可用

        Returns:
            始终返回True（免费服务，无需密钥）
        """
        return True
