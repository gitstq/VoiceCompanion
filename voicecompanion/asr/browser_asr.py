"""
VoiceCompanion ASR模块 - 浏览器Web Speech API实现

通过Web控制面板使用浏览器原生的Web Speech API进行语音识别。
此ASR不直接处理音频数据，而是通过Web面板的JavaScript进行识别。
"""

import logging
from typing import Optional

from .base import BaseASR, ASRError

logger = logging.getLogger(__name__)


class BrowserASR(BaseASR):
    """浏览器Web Speech API ASR引擎

    通过Web控制面板使用浏览器原生的Web Speech API。
    此实现不直接处理音频数据，识别结果通过Web面板传递。

    Attributes:
        language: 识别语言
        _pending_text: 待处理的识别文本缓冲区

    Examples:
        >>> asr = BrowserASR(language="zh-CN")
        >>> asr.set_text("你好世界")
        >>> text = asr.transcribe(b"")
    """

    def __init__(self, language: str = "zh-CN") -> None:
        """初始化浏览器ASR引擎

        Args:
            language: 识别语言代码（如 zh-CN, en-US）
        """
        self.language = language
        self._pending_text: str = ""

    def transcribe(self, audio_data: bytes, language: Optional[str] = None) -> str:
        """获取浏览器ASR识别结果

        注意：此方法不使用audio_data参数，而是返回通过set_text设置的文本。
        实际的语音识别由Web面板的JavaScript完成。

        Args:
            audio_data: 忽略（浏览器ASR不使用）
            language: 忽略

        Returns:
            浏览器识别出的文本
        """
        text = self._pending_text
        self._pending_text = ""
        return text

    def set_text(self, text: str) -> None:
        """设置识别结果文本

        由Web面板调用，将浏览器的语音识别结果传递给引擎。

        Args:
            text: 识别出的文本
        """
        self._pending_text = text
        logger.debug("浏览器ASR接收文本: %s", text[:100])

    def get_config(self) -> dict:
        """获取浏览器ASR的配置信息

        Returns:
            包含语言配置的字典，用于Web面板初始化
        """
        return {
            "type": "browser",
            "language": self.language,
        }

    def health_check(self) -> bool:
        """浏览器ASR始终可用（依赖浏览器支持）

        Returns:
            始终返回True
        """
        return True
