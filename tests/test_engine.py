"""
VoiceCompanion 引擎测试

测试核心引擎的初始化、文本处理、音频处理等功能。
"""

import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from voicecompanion.config import Config, ConfigError
from voicecompanion.engine import PipelineEngine, EngineError


class TestConfig(unittest.TestCase):
    """配置管理测试"""

    def test_default_config(self):
        """测试默认配置加载"""
        config = Config()
        self.assertIsNotNone(config.data)
        self.assertEqual(config.get("llm.provider"), "openai")
        self.assertEqual(config.get("tts.provider"), "edge")
        self.assertEqual(config.get("asr.provider"), "whisper")

    def test_get_nested_value(self):
        """测试嵌套配置获取"""
        config = Config()
        self.assertEqual(config.get("llm.openai.model"), "gpt-4o-mini")
        self.assertEqual(config.get("web.port"), 8080)
        self.assertIsNone(config.get("nonexistent.key"))

    def test_get_with_default(self):
        """测试带默认值的配置获取"""
        config = Config()
        self.assertEqual(config.get("missing.key", "default"), "default")

    def test_set_value(self):
        """测试配置设置"""
        config = Config()
        config.set("llm.provider", "ollama")
        self.assertEqual(config.get("llm.provider"), "ollama")

    def test_set_nested_value(self):
        """测试嵌套配置设置"""
        config = Config()
        config.set("llm.ollama.model", "qwen2")
        self.assertEqual(config.get("llm.ollama.model"), "qwen2")

    def test_validate_valid_config(self):
        """测试有效配置验证"""
        config = Config()
        self.assertTrue(config.validate())

    def test_validate_invalid_llm_provider(self):
        """测试无效LLM提供商验证"""
        config = Config()
        config.set("llm.provider", "invalid")
        with self.assertRaises(ConfigError):
            config.validate()

    def test_validate_invalid_port(self):
        """测试无效端口验证"""
        config = Config()
        config.set("web.port", 99999)
        with self.assertRaises(ConfigError):
            config.validate()

    def test_to_dict(self):
        """测试配置转字典"""
        config = Config()
        d = config.to_dict()
        self.assertIsInstance(d, dict)
        self.assertIn("llm", d)
        self.assertIn("asr", d)

    def test_deep_merge(self):
        """测试深度合并"""
        base = {"a": {"b": 1, "c": 2}, "d": 3}
        override = {"a": {"b": 10, "e": 5}, "f": 6}
        result = Config._deep_merge(base, override)
        self.assertEqual(result["a"]["b"], 10)
        self.assertEqual(result["a"]["c"], 2)
        self.assertEqual(result["a"]["e"], 5)
        self.assertEqual(result["d"], 3)
        self.assertEqual(result["f"], 6)

    def test_load_from_file(self):
        """测试从文件加载配置"""
        import tempfile
        config_data = {"llm": {"provider": "ollama"}}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            f.flush()
            config = Config(f.name)
            self.assertEqual(config.get("llm.provider"), "ollama")
            os.unlink(f.name)

    def test_save_config(self):
        """测试保存配置"""
        import tempfile
        config = Config()
        config.set("llm.provider", "claude")
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        config.save(path)
        with open(path, "r") as f:
            saved = json.load(f)
        self.assertEqual(saved["llm"]["provider"], "claude")
        os.unlink(path)

    def test_load_nonexistent_file(self):
        """测试加载不存在的配置文件"""
        with self.assertRaises(ConfigError):
            Config("/nonexistent/path/config.json").load("/nonexistent/path/config.json")


class TestEngine(unittest.TestCase):
    """引擎核心测试"""

    def setUp(self):
        """设置测试环境"""
        self.config = Config()

    def test_engine_creation(self):
        """测试引擎创建"""
        engine = PipelineEngine(self.config)
        self.assertIsNotNone(engine)
        self.assertFalse(engine._initialized)

    def test_engine_initialize(self):
        """测试引擎初始化"""
        engine = PipelineEngine(self.config)
        engine.initialize()
        self.assertTrue(engine._initialized)
        self.assertIsNotNone(engine.asr)
        self.assertIsNotNone(engine.llm)
        self.assertIsNotNone(engine.tts)
        self.assertIsNotNone(engine.memory)

    def test_engine_status(self):
        """测试引擎状态"""
        engine = PipelineEngine(self.config)
        status = engine.get_status()
        self.assertFalse(status["initialized"])
        self.assertIsNone(status["asr"])
        self.assertIsNone(status["llm"])

    def test_engine_initialize_and_status(self):
        """测试初始化后状态"""
        engine = PipelineEngine(self.config)
        engine.initialize()
        status = engine.get_status()
        self.assertTrue(status["initialized"])
        self.assertIsNotNone(status["asr"])
        self.assertIsNotNone(status["llm"])
        self.assertIsNotNone(status["tts"])
        self.assertIsNotNone(status["session_id"])

    def test_engine_shutdown(self):
        """测试引擎关闭"""
        engine = PipelineEngine(self.config)
        engine.initialize()
        engine.shutdown()
        self.assertFalse(engine._initialized)

    def test_engine_clear_history(self):
        """测试清除历史"""
        engine = PipelineEngine(self.config)
        engine.initialize()
        engine.memory.add_user_message("test")
        engine.clear_history()
        messages = engine.get_history()
        # 只有system消息
        self.assertEqual(len([m for m in messages if m["role"] != "system"]), 0)

    def test_engine_uninitialized_process(self):
        """测试未初始化时处理文本"""
        engine = PipelineEngine(self.config)
        with self.assertRaises(EngineError):
            engine.process_text("hello")

    def test_engine_get_history_empty(self):
        """测试空历史"""
        engine = PipelineEngine(self.config)
        history = engine.get_history()
        self.assertEqual(history, [])


if __name__ == "__main__":
    unittest.main()
