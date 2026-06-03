"""
VoiceCompanion Voice模块 - 播放模块

支持跨平台音频播放。
"""

import logging
import os
import subprocess
import sys
import tempfile
from typing import Optional

logger = logging.getLogger(__name__)


class PlayerError(Exception):
    """播放异常"""

    pass


class AudioPlayer:
    """音频播放器

    跨平台音频播放，支持多种后端：
    - pyaudio（优先，如已安装）
    - ffplay（ffmpeg）
    - aplay（Linux ALSA）
    - afplay（macOS）
    - 命令行工具

    Attributes:
        _backend: 当前使用的播放后端

    Examples:
        >>> player = AudioPlayer()
        >>> player.play(audio_data)
    """

    def __init__(self) -> None:
        """初始化播放器"""
        self._backend: Optional[str] = None
        self._playing = False
        self._detect_backend()

    def _detect_backend(self) -> None:
        """检测可用的播放后端"""
        # 优先检测pyaudio
        try:
            import pyaudio  # noqa: F401
            self._backend = "pyaudio"
            logger.info("使用pyaudio播放后端")
            return
        except ImportError:
            pass

        # 检测命令行工具
        tools = ["ffplay", "aplay", "afplay"]
        for tool in tools:
            if self._command_available(tool):
                self._backend = tool
                logger.info("使用%s播放后端", tool)
                return

        self._backend = None
        logger.warning("未找到可用的播放后端")

    @staticmethod
    def _command_available(command: str) -> bool:
        """检查命令行工具是否可用"""
        try:
            result = subprocess.run(
                [command, "--version"],
                capture_output=True,
                timeout=5,
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def play(self, audio_data: bytes, format_type: str = "wav") -> None:
        """播放音频

        Args:
            audio_data: 音频数据
            format_type: 音频格式（wav, mp3）

        Raises:
            PlayerError: 播放失败
        """
        if not audio_data:
            return

        if not self._backend:
            raise PlayerError("未找到可用的播放后端，请安装pyaudio或ffmpeg")

        if self._backend == "pyaudio":
            self._play_with_pyaudio(audio_data)
        elif self._backend == "ffplay":
            self._play_with_ffplay(audio_data, format_type)
        elif self._backend == "aplay":
            self._play_with_aplay(audio_data)
        elif self._backend == "afplay":
            self._play_with_afplay(audio_data)
        else:
            raise PlayerError(f"不支持的播放后端: {self._backend}")

    def _play_with_pyaudio(self, audio_data: bytes) -> None:
        """使用pyaudio播放"""
        import pyaudio

        pa = pyaudio.PyAudio()

        try:
            # 如果是WAV格式，解析参数
            sample_rate = 16000
            channels = 1
            width = 2

            if audio_data[:4] == b"RIFF":
                sample_rate, channels, width = self._parse_wav_header(audio_data)

            stream = pa.open(
                format=pa.get_format_from_width(width),
                channels=channels,
                rate=sample_rate,
                output=True,
            )

            self._playing = True
            chunk_size = 1024
            offset = 0

            # 跳过WAV头
            if audio_data[:4] == b"RIFF":
                data_offset = audio_data.find(b"data")
                if data_offset >= 0:
                    offset = data_offset + 8

            while self._playing and offset < len(audio_data):
                chunk = audio_data[offset : offset + chunk_size]
                if not chunk:
                    break
                stream.write(chunk)
                offset += chunk_size

            stream.stop_stream()
            stream.close()

        finally:
            pa.terminate()

    def _play_with_ffplay(self, audio_data: bytes, format_type: str) -> None:
        """使用ffplay播放"""
        suffix = f".{format_type}"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(audio_data)
            temp_path = f.name

        try:
            cmd = [
                "ffplay",
                "-nodisp",
                "-autoexit",
                "-loglevel", "quiet",
                temp_path,
            ]
            subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        except subprocess.CalledProcessError as e:
            raise PlayerError(f"ffplay播放失败: {e.stderr}")
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def _play_with_aplay(self, audio_data: bytes) -> None:
        """使用aplay播放（Linux）"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio_data)
            temp_path = f.name

        try:
            cmd = ["aplay", "-q", temp_path]
            subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        except subprocess.CalledProcessError as e:
            raise PlayerError(f"aplay播放失败: {e.stderr}")
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def _play_with_afplay(self, audio_data: bytes) -> None:
        """使用afplay播放（macOS）"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio_data)
            temp_path = f.name

        try:
            cmd = ["afplay", temp_path]
            subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        except subprocess.CalledProcessError as e:
            raise PlayerError(f"afplay播放失败: {e.stderr}")
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @staticmethod
    def _parse_wav_header(audio_data: bytes) -> tuple:
        """解析WAV文件头

        Args:
            audio_data: WAV格式音频数据

        Returns:
            (sample_rate, channels, sample_width) 元组
        """
        import struct

        fmt_offset = audio_data.find(b"fmt ")
        if fmt_offset < 0:
            return 16000, 1, 2

        fmt_data = audio_data[fmt_offset + 8 : fmt_offset + 8 + 16]
        _, _, channels, sample_rate, _, _, bits = struct.unpack("<HHIIHH", fmt_data)
        return sample_rate, channels, bits // 8

    def stop(self) -> None:
        """停止播放"""
        self._playing = False

    def close(self) -> None:
        """释放播放资源"""
        self._playing = False
        logger.info("播放器已关闭")

    def is_available(self) -> bool:
        """检查播放器是否可用

        Returns:
            是否有可用的播放后端
        """
        return self._backend is not None

    def get_backend(self) -> Optional[str]:
        """获取当前播放后端

        Returns:
            后端名称
        """
        return self._backend
