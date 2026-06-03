"""
VoiceCompanion Voice模块 - 录音模块

支持麦克风录音，可选pyaudio或命令行工具。
"""

import logging
import os
import subprocess
import sys
import tempfile
from typing import Optional

logger = logging.getLogger(__name__)


class RecorderError(Exception):
    """录音异常"""

    pass


class AudioRecorder:
    """音频录音器

    从麦克风录制音频，支持多种后端：
    - pyaudio（优先，如已安装）
    - sox/rec（命令行工具）
    - arecord（Linux ALSA）
    - ffmpeg

    Attributes:
        sample_rate: 采样率
        channels: 声道数
        silence_threshold: 静音检测阈值
        silence_duration: 静音持续时间（秒）
        _backend: 当前使用的录音后端

    Examples:
        >>> recorder = AudioRecorder(sample_rate=16000)
        >>> audio_data = recorder.record(max_duration=10)
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        silence_threshold: int = 500,
        silence_duration: float = 1.5,
    ) -> None:
        """初始化录音器

        Args:
            sample_rate: 采样率（Hz）
            channels: 声道数
            silence_threshold: 静音检测RMS阈值
            silence_duration: 自动停止的静音持续时间（秒）
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self._backend: Optional[str] = None
        self._recording = False
        self._detect_backend()

    def _detect_backend(self) -> None:
        """检测可用的录音后端"""
        # 优先检测pyaudio
        try:
            import pyaudio  # noqa: F401
            self._backend = "pyaudio"
            logger.info("使用pyaudio录音后端")
            return
        except ImportError:
            pass

        # 检测命令行工具
        tools = [
            ("sox", "rec"),
            ("arecord", None),
            ("ffmpeg", None),
        ]

        for tool, _ in tools:
            if self._command_available(tool):
                self._backend = tool
                logger.info("使用%s录音后端", tool)
                return

        self._backend = None
        logger.warning("未找到可用的录音后端")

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

    def record(self, max_duration: float = 30.0) -> bytes:
        """录制音频

        Args:
            max_duration: 最大录音时长（秒）

        Returns:
            PCM 16-bit LE格式的音频数据

        Raises:
            RecorderError: 录音失败
        """
        if not self._backend:
            raise RecorderError("未找到可用的录音后端，请安装pyaudio或sox")

        if self._backend == "pyaudio":
            return self._record_with_pyaudio(max_duration)
        elif self._backend == "sox":
            return self._record_with_sox(max_duration)
        elif self._backend == "arecord":
            return self._record_with_arecord(max_duration)
        elif self._backend == "ffmpeg":
            return self._record_with_ffmpeg(max_duration)
        else:
            raise RecorderError(f"不支持的录音后端: {self._backend}")

    def _record_with_pyaudio(self, max_duration: float) -> bytes:
        """使用pyaudio录音"""
        import pyaudio

        pa = pyaudio.PyAudio()
        frames = []

        try:
            stream = pa.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=1024,
            )

            self._recording = True
            silence_frames = 0
            max_silence_frames = int(
                self.silence_duration * self.sample_rate / 1024
            )
            max_frames = int(max_duration * self.sample_rate / 1024)
            frame_count = 0

            while self._recording and frame_count < max_frames:
                data = stream.read(1024, exception_on_overflow=False)
                frames.append(data)
                frame_count += 1

                # 静音检测
                rms = self._calculate_rms(data)
                if rms < self.silence_threshold:
                    silence_frames += 1
                    if silence_frames >= max_silence_frames and frame_count > 10:
                        logger.info("检测到静音，停止录音")
                        break
                else:
                    silence_frames = 0

            stream.stop_stream()
            stream.close()

            audio_data = b"".join(frames)
            logger.info("录音完成: %.2f秒, %d bytes", frame_count * 1024 / self.sample_rate, len(audio_data))
            return audio_data

        finally:
            pa.terminate()

    def _record_with_sox(self, max_duration: float) -> bytes:
        """使用sox/rec录音"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            output_path = f.name

        try:
            cmd = [
                "rec",
                "-r", str(self.sample_rate),
                "-c", str(self.channels),
                "-e", "signed-integer",
                "-b", "16",
                output_path,
                "trim", "0", str(max_duration),
                "silence", "1", str(self.silence_duration), str(self.silence_threshold) + "%",
            ]

            subprocess.run(cmd, capture_output=True, timeout=max_duration + 5, check=True)

            with open(output_path, "rb") as f:
                audio_data = f.read()

            # 跳过WAV头
            if audio_data[:4] == b"RIFF":
                data_offset = audio_data.find(b"data")
                if data_offset >= 0:
                    import struct
                    data_size = struct.unpack_from("<I", audio_data, data_offset + 4)[0]
                    audio_data = audio_data[data_offset + 8 : data_offset + 8 + data_size]

            logger.info("sox录音完成: %d bytes", len(audio_data))
            return audio_data

        except subprocess.CalledProcessError as e:
            raise RecorderError(f"sox录音失败: {e.stderr}")
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def _record_with_arecord(self, max_duration: float) -> bytes:
        """使用arecord录音（Linux ALSA）"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            output_path = f.name

        try:
            cmd = [
                "arecord",
                "-r", str(self.sample_rate),
                "-c", str(self.channels),
                "-f", "S16_LE",
                "-d", str(int(max_duration)),
                output_path,
            ]

            subprocess.run(cmd, capture_output=True, timeout=max_duration + 5, check=True)

            with open(output_path, "rb") as f:
                audio_data = f.read()

            # 跳过WAV头
            if audio_data[:4] == b"RIFF":
                data_offset = audio_data.find(b"data")
                if data_offset >= 0:
                    import struct
                    data_size = struct.unpack_from("<I", audio_data, data_offset + 4)[0]
                    audio_data = audio_data[data_offset + 8 : data_offset + 8 + data_size]

            logger.info("arecord录音完成: %d bytes", len(audio_data))
            return audio_data

        except subprocess.CalledProcessError as e:
            raise RecorderError(f"arecord录音失败: {e.stderr}")
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def _record_with_ffmpeg(self, max_duration: float) -> bytes:
        """使用ffmpeg录音"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            output_path = f.name

        try:
            cmd = [
                "ffmpeg",
                "-y",
                "-f", "alsa" if sys.platform == "linux" else "avfoundation",
                "-i", "default",
                "-ar", str(self.sample_rate),
                "-ac", str(self.channels),
                "-f", "wav",
                "-t", str(max_duration),
                output_path,
            ]

            subprocess.run(cmd, capture_output=True, timeout=max_duration + 5, check=True)

            with open(output_path, "rb") as f:
                audio_data = f.read()

            # 跳过WAV头
            if audio_data[:4] == b"RIFF":
                data_offset = audio_data.find(b"data")
                if data_offset >= 0:
                    import struct
                    data_size = struct.unpack_from("<I", audio_data, data_offset + 4)[0]
                    audio_data = audio_data[data_offset + 8 : data_offset + 8 + data_size]

            logger.info("ffmpeg录音完成: %d bytes", len(audio_data))
            return audio_data

        except subprocess.CalledProcessError as e:
            raise RecorderError(f"ffmpeg录音失败: {e.stderr}")
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    @staticmethod
    def _calculate_rms(data: bytes) -> float:
        """计算音频数据的RMS值

        Args:
            data: PCM 16-bit LE音频数据

        Returns:
            RMS值
        """
        import struct

        num_samples = len(data) // 2
        if num_samples == 0:
            return 0.0

        samples = struct.unpack(f"<{num_samples}h", data)
        sum_squares = sum(s * s for s in samples)
        return (sum_squares / num_samples) ** 0.5

    def stop(self) -> None:
        """停止录音"""
        self._recording = False

    def close(self) -> None:
        """释放录音资源"""
        self._recording = False
        logger.info("录音器已关闭")

    def is_available(self) -> bool:
        """检查录音器是否可用

        Returns:
            是否有可用的录音后端
        """
        return self._backend is not None

    def get_backend(self) -> Optional[str]:
        """获取当前录音后端

        Returns:
            后端名称
        """
        return self._backend
