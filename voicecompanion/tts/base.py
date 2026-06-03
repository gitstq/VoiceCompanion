"""
VoiceCompanion TTS模块 - 文本转语音基类
"""

from abc import ABC, abstractmethod
from typing import Optional


class TTSError(Exception):
    """TTS异常基类"""

    pass


class BaseTTS(ABC):
    """TTS引擎抽象基类

    定义所有TTS引擎必须实现的接口。
    子类需要实现synthesize方法来提供具体的语音合成功能。

    Examples:
        >>> class MyTTS(BaseTTS):
        ...     def synthesize(self, text):
        ...         return b"audio_data"
    """

    @abstractmethod
    def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """将文本转换为语音音频

        Args:
            text: 要合成的文本
            voice: 可选的语音名称

        Returns:
            音频数据（格式取决于具体实现）

        Raises:
            TTSError: 合成失败
        """
        raise NotImplementedError

    def health_check(self) -> bool:
        """检查TTS引擎是否可用

        Returns:
            引擎是否健康可用
        """
        return True
