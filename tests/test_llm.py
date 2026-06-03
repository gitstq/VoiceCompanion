"""
VoiceCompanion LLM模块测试

测试LLM基类和各LLM实现。
"""

import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from voicecompanion.llm.base import BaseLLM, LLMError
from voicecompanion.llm.openai_llm import OpenAILLM
from voicecompanion.llm.ollama_llm import OllamaLLM
from voicecompanion.llm.gemini_llm import GeminiLLM
from voicecompanion.llm.claude_llm import ClaudeLLM


class TestBaseLLM(unittest.TestCase):
    """LLM基类测试"""

    def test_base_llm_abstract(self):
        """测试基类不能直接实例化"""
        with self.assertRaises(TypeError):
            BaseLLM()

    def test_base_llm_subclass(self):
        """测试子类实现"""
        class MockLLM(BaseLLM):
            def chat(self, messages):
                return "response"

        llm = MockLLM()
        result = llm.chat([{"role": "user", "content": "hello"}])
        self.assertEqual(result, "response")

    def test_chat_stream_default(self):
        """测试默认流式输出"""
        class MockLLM(BaseLLM):
            def chat(self, messages):
                return "你好。世界！"

        llm = MockLLM()
        chunks = list(llm.chat_stream([{"role": "user", "content": "hi"}]))
        self.assertTrue(len(chunks) > 0)

    def test_health_check_default(self):
        """测试默认健康检查"""
        class MockLLM(BaseLLM):
            def chat(self, messages):
                return "response"

        llm = MockLLM()
        self.assertTrue(llm.health_check())


class TestOpenAILLM(unittest.TestCase):
    """OpenAI LLM测试"""

    def test_creation(self):
        """测试创建OpenAI LLM"""
        llm = OpenAILLM(api_key="test-key", model="gpt-4o-mini")
        self.assertEqual(llm.api_key, "test-key")
        self.assertEqual(llm.model, "gpt-4o-mini")

    def test_creation_defaults(self):
        """测试默认参数"""
        llm = OpenAILLM()
        self.assertEqual(llm.model, "gpt-4o-mini")
        self.assertEqual(llm.temperature, 0.7)

    def test_chat_no_api_key(self):
        """测试无API密钥"""
        llm = OpenAILLM(api_key="")
        with self.assertRaises(LLMError):
            llm.chat([{"role": "user", "content": "hello"}])

    def test_health_check(self):
        """测试健康检查"""
        llm = OpenAILLM(api_key="test-key")
        self.assertTrue(llm.health_check())
        llm_no_key = OpenAILLM(api_key="")
        self.assertFalse(llm_no_key.health_check())

    @patch("voicecompanion.llm.openai_llm.urllib.request.urlopen")
    def test_chat_success(self, mock_urlopen):
        """测试成功对话"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "你好！"}}]
        }).encode("utf-8")
        mock_urlopen.return_value = mock_response

        llm = OpenAILLM(api_key="test-key")
        result = llm.chat([{"role": "user", "content": "你好"}])
        self.assertEqual(result, "你好！")

    @patch("voicecompanion.llm.openai_llm.urllib.request.urlopen")
    def test_chat_empty_response(self, mock_urlopen):
        """测试空回复"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"choices": []}).encode("utf-8")
        mock_urlopen.return_value = mock_response

        llm = OpenAILLM(api_key="test-key", max_retries=1)
        with self.assertRaises(LLMError):
            llm.chat([{"role": "user", "content": "hello"}])


class TestOllamaLLM(unittest.TestCase):
    """Ollama LLM测试"""

    def test_creation(self):
        """测试创建Ollama LLM"""
        llm = OllamaLLM(base_url="http://localhost:11434", model="llama3")
        self.assertEqual(llm.model, "llama3")

    @patch("voicecompanion.llm.ollama_llm.urllib.request.urlopen")
    def test_chat_success(self, mock_urlopen):
        """测试成功对话"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "message": {"content": "Ollama回复"}
        }).encode("utf-8")
        mock_urlopen.return_value = mock_response

        llm = OllamaLLM()
        result = llm.chat([{"role": "user", "content": "hello"}])
        self.assertEqual(result, "Ollama回复")

    @patch("voicecompanion.llm.ollama_llm.urllib.request.urlopen")
    def test_list_models(self, mock_urlopen):
        """测试列出模型"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "models": [{"name": "llama3"}, {"name": "qwen2"}]
        }).encode("utf-8")
        mock_urlopen.return_value = mock_response

        llm = OllamaLLM()
        models = llm.list_models()
        self.assertEqual(len(models), 2)
        self.assertIn("llama3", models)


class TestGeminiLLM(unittest.TestCase):
    """Gemini LLM测试"""

    def test_creation(self):
        """测试创建Gemini LLM"""
        llm = GeminiLLM(api_key="test-key", model="gemini-pro")
        self.assertEqual(llm.api_key, "test-key")

    def test_convert_messages(self):
        """测试消息格式转换"""
        llm = GeminiLLM(api_key="test-key")
        messages = [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！"},
        ]
        contents = llm._convert_messages(messages)
        self.assertEqual(len(contents), 2)
        self.assertEqual(contents[0]["role"], "user")
        self.assertEqual(contents[1]["role"], "model")

    def test_extract_system_prompt(self):
        """测试提取system prompt"""
        llm = GeminiLLM(api_key="test-key")
        messages = [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
        ]
        prompt = llm._extract_system_prompt(messages)
        self.assertEqual(prompt, "你是助手")

    def test_chat_no_api_key(self):
        """测试无API密钥"""
        llm = GeminiLLM(api_key="")
        with self.assertRaises(LLMError):
            llm.chat([{"role": "user", "content": "hello"}])


class TestClaudeLLM(unittest.TestCase):
    """Claude LLM测试"""

    def test_creation(self):
        """测试创建Claude LLM"""
        llm = ClaudeLLM(api_key="test-key", model="claude-3-haiku-20240307")
        self.assertEqual(llm.api_key, "test-key")

    def test_convert_messages(self):
        """测试消息格式转换"""
        llm = ClaudeLLM(api_key="test-key")
        messages = [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！"},
            {"role": "user", "content": "再见"},
        ]
        converted = llm._convert_messages(messages)
        self.assertEqual(converted["system"], "你是助手")
        self.assertEqual(len(converted["messages"]), 3)

    def test_convert_messages_user_first(self):
        """测试消息以user开头"""
        llm = ClaudeLLM(api_key="test-key")
        messages = [
            {"role": "assistant", "content": "你好！"},
            {"role": "user", "content": "再见"},
        ]
        converted = llm._convert_messages(messages)
        self.assertEqual(converted["messages"][0]["role"], "user")

    def test_chat_no_api_key(self):
        """测试无API密钥"""
        llm = ClaudeLLM(api_key="")
        with self.assertRaises(LLMError):
            llm.chat([{"role": "user", "content": "hello"}])

    @patch("voicecompanion.llm.claude_llm.urllib.request.urlopen")
    def test_chat_success(self, mock_urlopen):
        """测试成功对话"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "content": [{"type": "text", "text": "Claude回复"}]
        }).encode("utf-8")
        mock_urlopen.return_value = mock_response

        llm = ClaudeLLM(api_key="test-key")
        result = llm.chat([
            {"role": "user", "content": "你好"},
        ])
        self.assertEqual(result, "Claude回复")


if __name__ == "__main__":
    unittest.main()
