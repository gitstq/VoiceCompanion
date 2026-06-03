"""
VoiceCompanion 核心引擎模块

实现ASR -> LLM -> TTS的完整语音交互管道，
支持同步/异步模式、流式响应、错误处理和重试机制。
"""

import asyncio
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Generator

from .config import Config
from .asr import BaseASR, WhisperASR, BrowserASR, FileASR
from .llm import BaseLLM, OpenAILLM, OllamaLLM, GeminiLLM, ClaudeLLM
from .tts import BaseTTS, OpenAITTS, EdgeTTS, BrowserTTS
from .memory import BaseMemory, ConversationMemory, SummaryMemory
from .voice import AudioRecorder, AudioPlayer
from .utils.audio_utils import AudioUtils

logger = logging.getLogger(__name__)


class EngineError(Exception):
    """引擎异常"""

    pass


class PipelineEngine:
    """语音交互管道引擎

    管理ASR -> LLM -> TTS的完整交互管道。
    负责组件初始化、会话管理和管道调度。

    Attributes:
        config: 配置管理器
        asr: ASR引擎实例
        llm: LLM引擎实例
        tts: TTS引擎实例
        memory: 记忆管理器
        recorder: 录音器
        player: 播放器

    Examples:
        >>> engine = PipelineEngine(config)
        >>> engine.initialize()
        >>> response = engine.process_text("你好")
    """

    def __init__(self, config: Config) -> None:
        """初始化管道引擎

        Args:
            config: 配置管理器实例
        """
        self.config = config
        self.asr: Optional[BaseASR] = None
        self.llm: Optional[BaseLLM] = None
        self.tts: Optional[BaseTTS] = None
        self.memory: Optional[BaseMemory] = None
        self.recorder: Optional[AudioRecorder] = None
        self.player: Optional[AudioPlayer] = None
        self.audio_utils = AudioUtils(
            sample_rate=config.get("voice.sample_rate", 16000)
        )
        self._initialized = False
        self._session_id: Optional[str] = None
        self._stream_callback: Optional[Callable[[str], None]] = None

    def initialize(self) -> None:
        """初始化所有管道组件

        根据配置创建ASR、LLM、TTS和记忆管理器的实例。

        Raises:
            EngineError: 初始化失败
        """
        try:
            self._init_asr()
            self._init_llm()
            self._init_tts()
            self._init_memory()
            self._init_voice_io()
            self._initialized = True
            self._session_id = f"session_{int(time.time())}"
            logger.info("引擎初始化完成，会话ID: %s", self._session_id)
        except Exception as e:
            raise EngineError(f"引擎初始化失败: {e}")

    def _init_asr(self) -> None:
        """初始化ASR引擎"""
        provider = self.config.get("asr.provider", "whisper")
        logger.info("初始化ASR引擎: %s", provider)

        if provider == "whisper":
            self.asr = WhisperASR(
                api_key=self.config.get("asr.whisper.api_key", ""),
                model=self.config.get("asr.whisper.model", "whisper-1"),
                language=self.config.get("asr.whisper.language", "zh"),
            )
        elif provider == "browser":
            self.asr = BrowserASR(language=self.config.get("asr.whisper.language", "zh"))
        elif provider == "file":
            self.asr = FileASR(
                api_key=self.config.get("asr.whisper.api_key", ""),
                model=self.config.get("asr.whisper.model", "whisper-1"),
                language=self.config.get("asr.whisper.language", "zh"),
            )
        else:
            raise EngineError(f"不支持的ASR提供商: {provider}")

    def _init_llm(self) -> None:
        """初始化LLM引擎"""
        provider = self.config.get("llm.provider", "openai")
        logger.info("初始化LLM引擎: %s", provider)

        if provider == "openai":
            self.llm = OpenAILLM(
                api_key=self.config.get("llm.openai.api_key", ""),
                model=self.config.get("llm.openai.model", "gpt-4o-mini"),
                base_url=self.config.get("llm.openai.base_url", "https://api.openai.com/v1"),
            )
        elif provider == "ollama":
            self.llm = OllamaLLM(
                base_url=self.config.get("llm.ollama.base_url", "http://localhost:11434"),
                model=self.config.get("llm.ollama.model", "llama3"),
            )
        elif provider == "gemini":
            self.llm = GeminiLLM(
                api_key=self.config.get("llm.gemini.api_key", ""),
                model=self.config.get("llm.gemini.model", "gemini-pro"),
            )
        elif provider == "claude":
            self.llm = ClaudeLLM(
                api_key=self.config.get("llm.claude.api_key", ""),
                model=self.config.get("llm.claude.model", "claude-3-haiku-20240307"),
            )
        else:
            raise EngineError(f"不支持的LLM提供商: {provider}")

    def _init_tts(self) -> None:
        """初始化TTS引擎"""
        provider = self.config.get("tts.provider", "edge")
        logger.info("初始化TTS引擎: %s", provider)

        if provider == "openai":
            self.tts = OpenAITTS(
                api_key=self.config.get("tts.openai.api_key", ""),
                model=self.config.get("tts.openai.model", "tts-1"),
                voice=self.config.get("tts.openai.voice", "alloy"),
            )
        elif provider == "edge":
            self.tts = EdgeTTS(
                voice=self.config.get("tts.edge.voice", "zh-CN-XiaoxiaoNeural"),
                rate=self.config.get("tts.edge.rate", "+0%"),
                volume=self.config.get("tts.edge.volume", "+0%"),
            )
        elif provider == "browser":
            self.tts = BrowserTTS()
        else:
            raise EngineError(f"不支持的TTS提供商: {provider}")

    def _init_memory(self) -> None:
        """初始化记忆管理器"""
        max_tokens = self.config.get("memory.max_tokens", 4000)
        summary_threshold = self.config.get("memory.summary_threshold", 3000)
        system_prompt = self.config.get(
            "memory.system_prompt",
            "你是一个温暖、友善、聪明的AI语音伴侣。",
        )
        self.memory = SummaryMemory(
            max_tokens=max_tokens,
            summary_threshold=summary_threshold,
            system_prompt=system_prompt,
        )
        logger.info("记忆管理器初始化完成")

    def _init_voice_io(self) -> None:
        """初始化语音输入输出"""
        try:
            self.recorder = AudioRecorder(
                sample_rate=self.config.get("voice.sample_rate", 16000),
                silence_threshold=self.config.get("voice.silence_threshold", 500),
                silence_duration=self.config.get("voice.silence_duration", 1.5),
            )
            self.player = AudioPlayer()
            logger.info("语音IO初始化完成")
        except Exception as e:
            logger.warning("语音IO初始化失败（不影响文本模式）: %s", e)

    def process_text(
        self,
        text: str,
        stream: bool = False,
    ) -> str:
        """处理文本输入，返回LLM回复

        执行完整的 LLM 推理管道：记忆管理 -> LLM推理 -> 记忆更新。

        Args:
            text: 用户输入文本
            stream: 是否使用流式输出

        Returns:
            LLM回复文本

        Raises:
            EngineError: 处理失败
        """
        if not self._initialized:
            raise EngineError("引擎未初始化，请先调用initialize()")

        if not self.llm or not self.memory:
            raise EngineError("LLM或记忆管理器未初始化")

        try:
            # 添加用户消息到记忆
            self.memory.add_user_message(text)

            # 获取对话上下文
            messages = self.memory.get_messages()

            # 调用LLM
            if stream:
                full_response = ""
                for chunk in self.llm.chat_stream(messages):
                    full_response += chunk
                    if self._stream_callback:
                        self._stream_callback(chunk)
                response = full_response
            else:
                response = self.llm.chat(messages)

            # 添加助手回复到记忆
            self.memory.add_assistant_message(response)

            logger.info("文本处理完成，回复长度: %d", len(response))
            return response

        except Exception as e:
            logger.error("文本处理失败: %s", e)
            raise EngineError(f"文本处理失败: {e}")

    def process_audio(self, audio_data: bytes) -> str:
        """处理音频输入，返回LLM回复

        执行完整的 ASR -> LLM 管道。

        Args:
            audio_data: 音频数据（PCM 16-bit LE 或 WAV格式）

        Returns:
            LLM回复文本

        Raises:
            EngineError: 处理失败
        """
        if not self._initialized:
            raise EngineError("引擎未初始化，请先调用initialize()")

        if not self.asr:
            raise EngineError("ASR引擎未初始化")

        try:
            # ASR语音识别
            text = self.asr.transcribe(audio_data)
            logger.info("语音识别结果: %s", text)

            if not text.strip():
                return ""

            # LLM推理
            return self.process_text(text)

        except Exception as e:
            logger.error("音频处理失败: %s", e)
            raise EngineError(f"音频处理失败: {e}")

    def process_audio_to_speech(self, audio_data: bytes) -> bytes:
        """处理音频输入，返回TTS音频

        执行完整的 ASR -> LLM -> TTS 管道。

        Args:
            audio_data: 输入音频数据

        Returns:
            TTS生成的音频数据

        Raises:
            EngineError: 处理失败
        """
        if not self.tts:
            raise EngineError("TTS引擎未初始化")

        text_response = self.process_audio(audio_data)
        if not text_response:
            return b""

        return self.tts.synthesize(text_response)

    def process_text_to_speech(self, text: str) -> bytes:
        """处理文本输入，返回TTS音频

        执行完整的 LLM -> TTS 管道。

        Args:
            text: 用户输入文本

        Returns:
            TTS生成的音频数据

        Raises:
            EngineError: 处理失败
        """
        if not self.tts:
            raise EngineError("TTS引擎未初始化")

        text_response = self.process_text(text)
        if not text_response:
            return b""

        return self.tts.synthesize(text_response)

    def record_and_process(self, max_duration: float = 30.0) -> str:
        """录音并处理

        从麦克风录音，然后执行 ASR -> LLM 管道。

        Args:
            max_duration: 最大录音时长（秒）

        Returns:
            LLM回复文本

        Raises:
            EngineError: 录音或处理失败
        """
        if not self.recorder:
            raise EngineError("录音器未初始化")

        try:
            audio_data = self.recorder.record(max_duration=max_duration)
            return self.process_audio(audio_data)
        except Exception as e:
            raise EngineError(f"录音处理失败: {e}")

    def record_process_and_play(self, max_duration: float = 30.0) -> None:
        """录音、处理并播放回复

        完整的语音交互循环：录音 -> ASR -> LLM -> TTS -> 播放。

        Args:
            max_duration: 最大录音时长（秒）

        Raises:
            EngineError: 任何环节失败
        """
        if not self.player:
            raise EngineError("播放器未初始化")

        audio_response = self.record_and_process_to_speech(max_duration)
        if audio_response:
            self.player.play(audio_response)

    def record_and_process_to_speech(self, max_duration: float = 30.0) -> bytes:
        """录音并处理，返回TTS音频

        Args:
            max_duration: 最大录音时长（秒）

        Returns:
            TTS生成的音频数据
        """
        if not self.recorder:
            raise EngineError("录音器未初始化")

        audio_data = self.recorder.record(max_duration=max_duration)
        return self.process_audio_to_speech(audio_data)

    def set_stream_callback(self, callback: Callable[[str], None]) -> None:
        """设置流式输出回调

        Args:
            callback: 流式chunk回调函数
        """
        self._stream_callback = callback

    def get_history(self) -> List[Dict[str, str]]:
        """获取对话历史

        Returns:
            对话消息列表
        """
        if self.memory:
            return self.memory.get_messages()
        return []

    def clear_history(self) -> None:
        """清除对话历史"""
        if self.memory:
            self.memory.clear()
            logger.info("对话历史已清除")

    def get_status(self) -> Dict[str, Any]:
        """获取引擎状态

        Returns:
            状态信息字典
        """
        return {
            "initialized": self._initialized,
            "session_id": self._session_id,
            "asr": type(self.asr).__name__ if self.asr else None,
            "llm": type(self.llm).__name__ if self.llm else None,
            "tts": type(self.tts).__name__ if self.tts else None,
            "memory_type": type(self.memory).__name__ if self.memory else None,
            "recorder_available": self.recorder is not None,
            "player_available": self.player is not None,
            "history_length": len(self.get_history()) if self.memory else 0,
        }

    def shutdown(self) -> None:
        """关闭引擎，释放资源"""
        if self.recorder:
            try:
                self.recorder.close()
            except Exception as e:
                logger.warning("关闭录音器失败: %s", e)

        if self.player:
            try:
                self.player.close()
            except Exception as e:
                logger.warning("关闭播放器失败: %s", e)

        self._initialized = False
        logger.info("引擎已关闭")
