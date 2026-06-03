"""
VoiceCompanion 工具模块 - 音频处理工具

提供音频格式转换、音量检测、静音检测等音频处理功能。
"""

import logging
import os
import subprocess
import tempfile
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class AudioUtilsError(Exception):
    """音频处理工具异常"""

    pass


class AudioUtils:
    """音频处理工具类

    提供跨平台的音频处理功能，包括格式转换、
    音量检测、静音检测等。优先使用系统命令行工具（ffmpeg/sox），
    无外部工具时提供基本功能。

    Examples:
        >>> utils = AudioUtils()
        >>> is_silence = utils.detect_silence(audio_data, threshold=500)
    """

    def __init__(self, sample_rate: int = 16000) -> None:
        """初始化音频工具

        Args:
            sample_rate: 目标采样率
        """
        self.sample_rate = sample_rate
        self._ffmpeg_available: Optional[bool] = None
        self._sox_available: Optional[bool] = None

    @property
    def ffmpeg_available(self) -> bool:
        """检查ffmpeg是否可用"""
        if self._ffmpeg_available is None:
            try:
                result = subprocess.run(
                    ["ffmpeg", "-version"],
                    capture_output=True,
                    timeout=5,
                )
                self._ffmpeg_available = result.returncode == 0
            except (FileNotFoundError, subprocess.TimeoutExpired):
                self._ffmpeg_available = False
        return self._ffmpeg_available

    @property
    def sox_available(self) -> bool:
        """检查sox是否可用"""
        if self._sox_available is None:
            try:
                result = subprocess.run(
                    ["sox", "--version"],
                    capture_output=True,
                    timeout=5,
                )
                self._sox_available = result.returncode == 0
            except (FileNotFoundError, subprocess.TimeoutExpired):
                self._sox_available = False
        return self._sox_available

    def detect_silence(
        self,
        audio_data: bytes,
        threshold: int = 500,
        sample_rate: Optional[int] = None,
    ) -> bool:
        """检测音频数据是否为静音

        通过计算音频数据的RMS（均方根）值来判断是否为静音。
        支持PCM 16-bit little-endian格式。

        Args:
            audio_data: 原始音频数据（PCM 16-bit LE）
            threshold: 静音阈值（RMS值）
            sample_rate: 采样率，为None时使用实例默认值

        Returns:
            是否为静音
        """
        if not audio_data:
            return True

        sr = sample_rate or self.sample_rate
        try:
            import struct

            # 假设16-bit PCM
            num_samples = len(audio_data) // 2
            if num_samples == 0:
                return True

            samples = struct.unpack(f"<{num_samples}h", audio_data[: num_samples * 2])
            sum_squares = sum(s * s for s in samples)
            rms = (sum_squares / num_samples) ** 0.5

            logger.debug("音频RMS值: %.2f, 阈值: %d", rms, threshold)
            return rms < threshold
        except Exception as e:
            logger.warning("静音检测失败: %s", e)
            return True

    def get_rms(self, audio_data: bytes) -> float:
        """计算音频数据的RMS值

        Args:
            audio_data: 原始音频数据（PCM 16-bit LE）

        Returns:
            RMS值
        """
        if not audio_data:
            return 0.0

        try:
            import struct

            num_samples = len(audio_data) // 2
            if num_samples == 0:
                return 0.0

            samples = struct.unpack(f"<{num_samples}h", audio_data[: num_samples * 2])
            sum_squares = sum(s * s for s in samples)
            return (sum_squares / num_samples) ** 0.5
        except Exception as e:
            logger.warning("RMS计算失败: %s", e)
            return 0.0

    def convert_to_wav(
        self,
        input_data: bytes,
        input_format: str = "raw",
        sample_rate: Optional[int] = None,
    ) -> bytes:
        """将音频数据转换为WAV格式

        使用ffmpeg进行格式转换。如果ffmpeg不可用，则手动构建WAV头。

        Args:
            input_data: 输入音频数据
            input_format: 输入格式（raw, mp3, ogg等）
            sample_rate: 目标采样率

        Returns:
            WAV格式的音频数据

        Raises:
            AudioUtilsError: 转换失败
        """
        sr = sample_rate or self.sample_rate

        if self.ffmpeg_available:
            return self._convert_with_ffmpeg(input_data, input_format, sr)

        if input_format == "raw":
            return self._raw_to_wav(input_data, sr)

        raise AudioUtilsError(
            f"无法转换{input_format}格式，请安装ffmpeg"
        )

    def _convert_with_ffmpeg(
        self,
        input_data: bytes,
        input_format: str,
        sample_rate: int,
    ) -> bytes:
        """使用ffmpeg进行格式转换"""
        try:
            with tempfile.NamedTemporaryFile(suffix=f".{input_format}", delete=False) as infile:
                infile.write(input_data)
                infile_path = infile.name

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as outfile:
                outfile_path = outfile.name

            cmd = [
                "ffmpeg", "-y", "-f", input_format,
                "-ar", str(sample_rate), "-ac", "1",
                "-i", infile_path,
                "-f", "wav", outfile_path,
            ]
            subprocess.run(cmd, capture_output=True, timeout=30, check=True)

            with open(outfile_path, "rb") as f:
                result = f.read()

            os.unlink(infile_path)
            os.unlink(outfile_path)
            return result
        except subprocess.CalledProcessError as e:
            raise AudioUtilsError(f"ffmpeg转换失败: {e.stderr}")
        except Exception as e:
            raise AudioUtilsError(f"音频转换异常: {e}")

    @staticmethod
    def _raw_to_wav(audio_data: bytes, sample_rate: int) -> bytes:
        """将原始PCM数据手动构建为WAV格式

        Args:
            audio_data: PCM 16-bit LE音频数据
            sample_rate: 采样率

        Returns:
            WAV格式字节数据
        """
        import struct

        num_channels = 1
        bits_per_sample = 16
        byte_rate = sample_rate * num_channels * bits_per_sample // 8
        block_align = num_channels * bits_per_sample // 8
        data_size = len(audio_data)
        file_size = 36 + data_size

        header = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF",
            file_size,
            b"WAVE",
            b"fmt ",
            16,  # chunk size
            1,  # PCM format
            num_channels,
            sample_rate,
            byte_rate,
            block_align,
            bits_per_sample,
            b"data",
            data_size,
        )
        return header + audio_data

    def trim_silence(
        self,
        audio_data: bytes,
        threshold: int = 500,
        min_silence_duration: float = 0.3,
    ) -> bytes:
        """裁剪音频首尾的静音部分

        Args:
            audio_data: WAV格式音频数据
            threshold: 静音阈值
            min_silence_duration: 最小静音持续时间（秒）

        Returns:
            裁剪后的音频数据
        """
        if not audio_data:
            return audio_data

        try:
            import struct

            # 解析WAV头
            if audio_data[:4] != b"RIFF":
                return audio_data

            data_offset = audio_data.find(b"data")
            if data_offset < 0:
                return audio_data

            data_size = struct.unpack_from("<I", audio_data, data_offset + 4)[0]
            pcm_data = audio_data[data_offset + 8 : data_offset + 8 + data_size]
            header = audio_data[: data_offset + 8]

            num_samples = len(pcm_data) // 2
            if num_samples == 0:
                return audio_data

            samples = struct.unpack(f"<{num_samples}h", pcm_data)

            # 计算窗口大小
            window_size = int(self.sample_rate * min_silence_duration)
            if window_size < 1:
                window_size = 1

            # 找到非静音的起始和结束位置
            start = 0
            end = num_samples

            for i in range(0, num_samples, window_size):
                window = samples[i : i + window_size]
                rms = sum(s * s for s in window) / len(window) ** 0.5
                if rms >= threshold:
                    start = max(0, i - window_size)
                    break

            for i in range(num_samples - window_size, -1, -window_size):
                window = samples[i : i + window_size]
                rms = sum(s * s for s in window) / len(window) ** 0.5
                if rms >= threshold:
                    end = min(num_samples, i + window_size * 2)
                    break

            trimmed_pcm = struct.pack(f"<{end - start}h", *samples[start:end])
            return header + trimmed_pcm
        except Exception as e:
            logger.warning("静音裁剪失败: %s", e)
            return audio_data

    def estimate_tokens(self, text: str) -> int:
        """估算文本的token数量

        使用简单的字符级估算：中文约1.5字符/token，英文约4字符/token。

        Args:
            text: 输入文本

        Returns:
            估算的token数量
        """
        if not text:
            return 0

        chinese_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        other_chars = len(text) - chinese_chars
        tokens = int(chinese_chars / 1.5) + int(other_chars / 4)
        return max(tokens, 1)
