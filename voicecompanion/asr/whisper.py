"""
VoiceCompanion ASR模块 - OpenAI Whisper API实现

通过OpenAI Whisper API进行语音识别。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Optional

from .base import BaseASR, ASRError

logger = logging.getLogger(__name__)


class WhisperASR(BaseASR):
    """OpenAI Whisper ASR引擎

    使用OpenAI的Whisper API将音频转换为文本。
    支持多种音频格式，包括WAV、MP3、OGG等。

    Attributes:
        api_key: OpenAI API密钥
        model: Whisper模型名称
        language: 默认识别语言
        base_url: API基础URL

    Examples:
        >>> asr = WhisperASR(api_key="sk-xxx", model="whisper-1", language="zh")
        >>> text = asr.transcribe(audio_bytes)
    """

    def __init__(
        self,
        api_key: str = "",
        model: str = "whisper-1",
        language: str = "zh",
        base_url: str = "https://api.openai.com/v1",
    ) -> None:
        """初始化Whisper ASR引擎

        Args:
            api_key: OpenAI API密钥
            model: Whisper模型名称（whisper-1）
            language: 默认识别语言代码
            base_url: API基础URL（支持自定义兼容API）
        """
        self.api_key = api_key
        self.model = model
        self.language = language
        self.base_url = base_url.rstrip("/")

    def transcribe(self, audio_data: bytes, language: Optional[str] = None) -> str:
        """使用Whisper API识别音频

        Args:
            audio_data: 音频数据（WAV、MP3等格式）
            language: 覆盖默认语言设置

        Returns:
            识别出的文本

        Raises:
            ASRError: API调用失败
        """
        if not self.api_key:
            raise ASRError("未设置OpenAI API密钥")

        lang = language or self.language
        url = f"{self.base_url}/audio/transcriptions"

        # 构建multipart/form-data请求
        boundary = "----VoiceCompanionBoundary7MA4YWxkTrZu0gW"
        body_parts = []

        # 文件字段
        body_parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
            f"Content-Type: audio/wav\r\n\r\n"
        )

        # 参数字段
        body_parts.append(
            f"\r\n--{boundary}\r\n"
            f'Content-Disposition: form-data; name="model"\r\n\r\n'
            f"{self.model}"
        )

        if lang:
            body_parts.append(
                f"\r\n--{boundary}\r\n"
                f'Content-Disposition: form-data; name="language"\r\n\r\n'
                f"{lang}"
            )

        body_parts.append(
            f"\r\n--{boundary}\r\n"
            f'Content-Disposition: form-data; name="response_format"\r\n\r\n'
            f"json"
        )

        body_parts.append(f"\r\n--{boundary}--\r\n")

        # 组装请求体
        text_parts = "".join(body_parts)
        # 需要将文本部分和音频数据二进制拼接
        header_bytes = text_parts.encode("utf-8")
        footer_bytes = body_parts[-1].encode("utf-8")

        # 重新构建：先放文件头，然后音频数据，然后参数
        full_body = b""
        full_body += f"--{boundary}\r\n".encode("utf-8")
        full_body += f'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'.encode("utf-8")
        full_body += f"Content-Type: audio/wav\r\n\r\n".encode("utf-8")
        full_body += audio_data
        full_body += f"\r\n--{boundary}\r\n".encode("utf-8")
        full_body += f'Content-Disposition: form-data; name="model"\r\n\r\n'.encode("utf-8")
        full_body += self.model.encode("utf-8")

        if lang:
            full_body += f"\r\n--{boundary}\r\n".encode("utf-8")
            full_body += f'Content-Disposition: form-data; name="language"\r\n\r\n'.encode("utf-8")
            full_body += lang.encode("utf-8")

        full_body += f"\r\n--{boundary}\r\n".encode("utf-8")
        full_body += f'Content-Disposition: form-data; name="response_format"\r\n\r\n'.encode("utf-8")
        full_body += b"json"
        full_body += f"\r\n--{boundary}--\r\n".encode("utf-8")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        }

        req = urllib.request.Request(url, data=full_body, headers=headers, method="POST")

        try:
            response = urllib.request.urlopen(req, timeout=30)
            result = json.loads(response.read().decode("utf-8"))
            text = result.get("text", "")
            logger.info("Whisper识别完成: %s", text[:100])
            return text
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            logger.error("Whisper API错误 %d: %s", e.code, error_body)
            raise ASRError(f"Whisper API错误 {e.code}: {error_body}")
        except urllib.error.URLError as e:
            logger.error("Whisper API连接失败: %s", e.reason)
            raise ASRError(f"Whisper API连接失败: {e.reason}")
        except json.JSONDecodeError as e:
            logger.error("Whisper API响应解析失败: %s", e)
            raise ASRError(f"Whisper API响应解析失败: {e}")

    def health_check(self) -> bool:
        """检查Whisper API是否可用

        Returns:
            API密钥是否已配置
        """
        return bool(self.api_key)
