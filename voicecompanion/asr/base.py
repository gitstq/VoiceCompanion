"""
VoiceCompanion ASR模块 - 自动语音识别基类
"""

from abc import ABC, abstractmethod
from typing import Optional


class ASRError(Exception):
    """ASR异常基类"""

    pass


class BaseASR(ABC):
    """ASR引擎抽象基类

    定义所有ASR引擎必须实现的接口。
    子类需要实现transcribe方法来提供具体的语音识别功能。

    Examples:
        >>> class MyASR(BaseASR):
        ...     def transcribe(self, audio_data):
        ...         return "识别结果"
    """

    @abstractmethod
    def transcribe(self, audio_data: bytes, language: Optional[str] = None) -> str:
        """将音频数据转换为文本

        Args:
            audio_data: 音频数据（格式取决于具体实现）
            language: 可选的语言代码，如 "zh", "en"

        Returns:
            识别出的文本内容

        Raises:
            ASRError: 识别失败
        """
        raise NotImplementedError

    def health_check(self) -> bool:
        """检查ASR引擎是否可用

        Returns:
            引擎是否健康可用
        """
        return True
