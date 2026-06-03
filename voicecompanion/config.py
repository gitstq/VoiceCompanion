"""
VoiceCompanion 配置管理模块

负责加载、验证和管理JSON格式的配置文件，支持默认配置、
配置合并、配置验证等功能。
"""

import json
import logging
import os
import copy
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_CONFIG: Dict[str, Any] = {
    "llm": {
        "provider": "openai",
        "openai": {
            "api_key": "",
            "model": "gpt-4o-mini",
            "base_url": "https://api.openai.com/v1",
        },
        "ollama": {
            "base_url": "http://localhost:11434",
            "model": "llama3",
        },
        "gemini": {
            "api_key": "",
            "model": "gemini-pro",
        },
        "claude": {
            "api_key": "",
            "model": "claude-3-haiku-20240307",
        },
    },
    "asr": {
        "provider": "whisper",
        "whisper": {
            "api_key": "",
            "model": "whisper-1",
            "language": "zh",
        },
    },
    "tts": {
        "provider": "edge",
        "edge": {
            "voice": "zh-CN-XiaoxiaoNeural",
            "rate": "+0%",
            "volume": "+0%",
        },
        "openai": {
            "api_key": "",
            "model": "tts-1",
            "voice": "alloy",
        },
    },
    "memory": {
        "max_tokens": 4000,
        "summary_threshold": 3000,
        "system_prompt": "你是一个温暖、友善、聪明的AI语音伴侣。用简洁自然的语言回答，保持对话轻松愉快。",
    },
    "web": {
        "host": "127.0.0.1",
        "port": 8080,
    },
    "voice": {
        "sample_rate": 16000,
        "silence_threshold": 500,
        "silence_duration": 1.5,
    },
}


class ConfigError(Exception):
    """配置相关异常"""

    pass


class Config:
    """配置管理器

    负责加载、验证和管理VoiceCompanion的所有配置项。
    支持从JSON文件加载配置，并与默认配置合并。

    Attributes:
        data: 配置数据字典
        config_path: 配置文件路径

    Examples:
        >>> config = Config()
        >>> config.load("/path/to/config.json")
        >>> provider = config.get("llm.provider")
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """初始化配置管理器

        Args:
            config_path: 配置文件路径，为None时使用默认配置
        """
        self.data: Dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)
        self.config_path: Optional[str] = config_path
        if config_path and os.path.exists(config_path):
            self.load(config_path)

    def load(self, config_path: str) -> None:
        """从JSON文件加载配置

        将文件中的配置与默认配置进行深度合并，
        缺少的配置项将使用默认值。

        Args:
            config_path: JSON配置文件路径

        Raises:
            ConfigError: 配置文件读取或解析失败
        """
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                user_config = json.load(f)
        except FileNotFoundError:
            raise ConfigError(f"配置文件不存在: {config_path}")
        except json.JSONDecodeError as e:
            raise ConfigError(f"配置文件JSON格式错误: {e}")
        except IOError as e:
            raise ConfigError(f"配置文件读取失败: {e}")

        self.data = self._deep_merge(self.data, user_config)
        self.config_path = config_path
        logger.info("配置文件加载成功: %s", config_path)

    def save(self, config_path: Optional[str] = None) -> None:
        """将当前配置保存到JSON文件

        Args:
            config_path: 保存路径，为None时使用当前配置路径

        Raises:
            ConfigError: 保存失败或未指定路径
        """
        path = config_path or self.config_path
        if not path:
            raise ConfigError("未指定配置文件保存路径")
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            logger.info("配置文件保存成功: %s", path)
        except IOError as e:
            raise ConfigError(f"配置文件保存失败: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """使用点号分隔的路径获取配置值

        Args:
            key: 配置键，支持点号分隔的嵌套路径，如 "llm.provider"
            default: 键不存在时的默认值

        Returns:
            配置值，键不存在时返回默认值

        Examples:
            >>> config.get("llm.openai.model")
            'gpt-4o-mini'
        """
        keys = key.split(".")
        value: Any = self.data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """使用点号分隔的路径设置配置值

        Args:
            key: 配置键，支持点号分隔的嵌套路径
            value: 要设置的值

        Examples:
            >>> config.set("llm.provider", "ollama")
        """
        keys = key.split(".")
        data = self.data
        for k in keys[:-1]:
            if k not in data or not isinstance(data[k], dict):
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value
        logger.debug("配置更新: %s = %s", key, value)

    def validate(self) -> bool:
        """验证当前配置是否合法

        检查必要的配置项是否存在，值是否在合法范围内。

        Returns:
            配置是否合法

        Raises:
            ConfigError: 配置验证失败
        """
        # 验证LLM配置
        llm_provider = self.get("llm.provider")
        valid_llm_providers = ["openai", "ollama", "gemini", "claude"]
        if llm_provider not in valid_llm_providers:
            raise ConfigError(
                f"无效的LLM提供商: {llm_provider}，"
                f"可选: {valid_llm_providers}"
            )

        # 验证ASR配置
        asr_provider = self.get("asr.provider")
        valid_asr_providers = ["whisper", "browser", "file"]
        if asr_provider not in valid_asr_providers:
            raise ConfigError(
                f"无效的ASR提供商: {asr_provider}，"
                f"可选: {valid_asr_providers}"
            )

        # 验证TTS配置
        tts_provider = self.get("tts.provider")
        valid_tts_providers = ["openai", "edge", "browser"]
        if tts_provider not in valid_tts_providers:
            raise ConfigError(
                f"无效的TTS提供商: {tts_provider}，"
                f"可选: {valid_tts_providers}"
            )

        # 验证Web配置
        port = self.get("web.port")
        if port is not None and (not isinstance(port, int) or port < 1 or port > 65535):
            raise ConfigError(f"无效的Web端口: {port}")

        # 验证记忆配置
        max_tokens = self.get("memory.max_tokens")
        if max_tokens is not None and (not isinstance(max_tokens, int) or max_tokens < 1):
            raise ConfigError(f"无效的max_tokens: {max_tokens}")

        logger.info("配置验证通过")
        return True

    def get_section(self, section: str) -> Dict[str, Any]:
        """获取配置的某个顶级分区

        Args:
            section: 分区名称，如 "llm", "asr", "tts"

        Returns:
            该分区的配置字典
        """
        return self.data.get(section, {})

    @staticmethod
    def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """深度合并两个字典

        将override字典中的值合并到base字典中，
        对于嵌套字典进行递归合并。

        Args:
            base: 基础字典
            override: 覆盖字典

        Returns:
            合并后的新字典
        """
        result = copy.deepcopy(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = Config._deep_merge(result[key], value)
            else:
                result[key] = copy.deepcopy(value)
        return result

    def to_dict(self) -> Dict[str, Any]:
        """返回配置的字典副本

        Returns:
            配置数据的深拷贝
        """
        return copy.deepcopy(self.data)

    def __repr__(self) -> str:
        """返回配置对象的字符串表示"""
        return f"Config(config_path={self.config_path!r})"
