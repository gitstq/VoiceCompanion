"""
VoiceCompanion ASR模块 - 音频文件ASR实现

从音频文件进行语音识别，支持WAV、MP3、OGG等格式。
"""

import logging
import os
from typing import Optional

from .base import BaseASR, ASRError
from .whisper import WhisperASR

logger = logging.getLogger(__name__)


class FileASR(BaseASR):
    """音频文件ASR引擎

    从音频文件读取数据并使用Whisper API进行识别。
    支持WAV、MP3、OGG等常见音频格式。

    Attributes:
        whisper: 内部Whisper ASR实例
        supported_formats: 支持的音频格式列表

    Examples:
        >>> asr = FileASR(api_key="sk-xxx")
        >>> text = asr.transcribe_file("/path/to/audio.wav")
    """

    SUPPORTED_FORMATS = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".webm"}

    def __init__(
        self,
        api_key: str = "",
        model: str = "whisper-1",
        language: str = "zh",
        base_url: str = "https://api.openai.com/v1",
    ) -> None:
        """初始化文件ASR引擎

        Args:
            api_key: OpenAI API密钥
            model: Whisper模型名称
            language: 默认识别语言
            base_url: API基础URL
        """
        self.whisper = WhisperASR(
            api_key=api_key,
            model=model,
            language=language,
            base_url=base_url,
        )

    def transcribe(self, audio_data: bytes, language: Optional[str] = None) -> str:
        """识别音频数据

        直接将音频数据传递给Whisper API进行识别。

        Args:
            audio_data: 音频文件数据
            language: 覆盖默认语言设置

        Returns:
            识别出的文本

        Raises:
            ASRError: 识别失败
        """
        return self.whisper.transcribe(audio_data, language=language)

    def transcribe_file(self, file_path: str, language: Optional[str] = None) -> str:
        """从音频文件进行识别

        读取音频文件并使用Whisper API进行识别。

        Args:
            file_path: 音频文件路径
            language: 覆盖默认语言设置

        Returns:
            识别出的文本

        Raises:
            ASRError: 文件读取或识别失败
        """
        if not os.path.exists(file_path):
            raise ASRError(f"音频文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.SUPPORTED_FORMATS:
            raise ASRError(
                f"不支持的音频格式: {ext}，"
                f"支持: {', '.join(sorted(self.SUPPORTED_FORMATS))}"
            )

        try:
            with open(file_path, "rb") as f:
                audio_data = f.read()

            logger.info("读取音频文件: %s (%d bytes)", file_path, len(audio_data))
            return self.transcribe(audio_data, language=language)
        except IOError as e:
            raise ASRError(f"读取音频文件失败: {e}")

    def health_check(self) -> bool:
        """检查文件ASR是否可用

        Returns:
            内部Whisper API是否可用
        """
        return self.whisper.health_check()
