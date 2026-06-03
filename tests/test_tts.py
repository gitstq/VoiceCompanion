"""
VoiceCompanion TTS模块测试

测试TTS基类和各TTS实现。
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from voicecompanion.tts.base import BaseTTS, TTSError
from voicecompanion.tts.openai_tts import OpenAITTS
from voicecompanion.tts.edge_tts import EdgeTTS
from voicecompanion.tts.browser_tts import BrowserTTS


class TestBaseTTS(unittest.TestCase):
    """TTS基类测试"""

    def test_base_tts_abstract(self):
        """测试基类不能直接实例化"""
        with self.assertRaises(TypeError):
            BaseTTS()

    def test_base_tts_subclass(self):
        """测试子类实现"""
        class MockTTS(BaseTTS):
            def synthesize(self, text, voice=None):
                return b"audio"

        tts = MockTTS()
        result = tts.synthesize("hello")
        self.assertEqual(result, b"audio")

    def test_health_check_default(self):
        """测试默认健康检查"""
        class MockTTS(BaseTTS):
            def synthesize(self, text, voice=None):
                return b"audio"

        tts = MockTTS()
        self.assertTrue(tts.health_check())


class TestOpenAITTS(unittest.TestCase):
    """OpenAI TTS测试"""

    def test_creation(self):
        """测试创建OpenAI TTS"""
        tts = OpenAITTS(api_key="test-key", voice="alloy")
        self.assertEqual(tts.api_key, "test-key")
        self.assertEqual(tts.voice, "alloy")

    def test_creation_defaults(self):
        """测试默认参数"""
        tts = OpenAITTS()
        self.assertEqual(tts.model, "tts-1")
        self.assertEqual(tts.voice, "alloy")

    def test_synthesize_no_api_key(self):
        """测试无API密钥"""
        tts = OpenAITTS(api_key="")
        with self.assertRaises(TTSError):
            tts.synthesize("hello")

    def test_synthesize_empty_text(self):
        """测试空文本"""
        tts = OpenAITTS(api_key="test-key")
        result = tts.synthesize("")
        self.assertEqual(result, b"")

    def test_health_check(self):
        """测试健康检查"""
        tts = OpenAITTS(api_key="test-key")
        self.assertTrue(tts.health_check())
        tts_no_key = OpenAITTS(api_key="")
        self.assertFalse(tts_no_key.health_check())

    @patch("voicecompanion.tts.openai_tts.urllib.request.urlopen")
    def test_synthesize_success(self, mock_urlopen):
        """测试成功合成"""
        mock_response = MagicMock()
        mock_response.read.return_value = b"fake_audio_data"
        mock_urlopen.return_value = mock_response

        tts = OpenAITTS(api_key="test-key")
        result = tts.synthesize("hello")
        self.assertEqual(result, b"fake_audio_data")

    @patch("voicecompanion.tts.openai_tts.urllib.request.urlopen")
    def test_synthesize_with_voice_override(self, mock_urlopen):
        """测试语音覆盖"""
        mock_response = MagicMock()
        mock_response.read.return_value = b"audio_data"
        mock_urlopen.return_value = mock_response

        tts = OpenAITTS(api_key="test-key", voice="alloy")
        result = tts.synthesize("hello", voice="nova")
        self.assertEqual(result, b"audio_data")


class TestEdgeTTS(unittest.TestCase):
    """Edge TTS测试"""

    def test_creation(self):
        """测试创建Edge TTS"""
        tts = EdgeTTS(voice="zh-CN-XiaoxiaoNeural", rate="+10%")
        self.assertEqual(tts.voice, "zh-CN-XiaoxiaoNeural")
        self.assertEqual(tts.rate, "+10%")

    def test_creation_defaults(self):
        """测试默认参数"""
        tts = EdgeTTS()
        self.assertEqual(tts.voice, "zh-CN-XiaoxiaoNeural")
        self.assertEqual(tts.rate, "+0%")

    def test_synthesize_empty_text(self):
        """测试空文本"""
        tts = EdgeTTS()
        result = tts.synthesize("")
        self.assertEqual(result, b"")

    def test_health_check(self):
        """测试健康检查"""
        tts = EdgeTTS()
        self.assertTrue(tts.health_check())

    @patch("voicecompanion.tts.edge_tts.urllib.request.urlopen")
    def test_synthesize_success(self, mock_urlopen):
        """测试成功合成"""
        mock_response = MagicMock()
        mock_response.read.return_value = b"edge_audio_data"
        mock_urlopen.return_value = mock_response

        tts = EdgeTTS()
        result = tts.synthesize("你好世界")
        self.assertEqual(result, b"edge_audio_data")


class TestBrowserTTS(unittest.TestCase):
    """浏览器TTS测试"""

    def test_creation(self):
        """测试创建浏览器TTS"""
        tts = BrowserTTS(voice="zh-CN", rate=1.2)
        self.assertEqual(tts.voice, "zh-CN")
        self.assertEqual(tts.rate, 1.2)

    def test_creation_defaults(self):
        """测试默认参数"""
        tts = BrowserTTS()
        self.assertEqual(tts.rate, 1.0)
        self.assertEqual(tts.pitch, 1.0)

    def test_synthesize(self):
        """测试合成（返回空字节）"""
        tts = BrowserTTS()
        result = tts.synthesize("hello")
        self.assertEqual(result, b"")

    def test_get_pending_text(self):
        """测试获取待合成文本"""
        tts = BrowserTTS()
        tts.synthesize("你好")
        text = tts.get_pending_text()
        self.assertEqual(text, "你好")

    def test_get_config(self):
        """测试获取配置"""
        tts = BrowserTTS(voice="en-US", rate=1.5)
        config = tts.get_config()
        self.assertEqual(config["type"], "browser")
        self.assertEqual(config["voice"], "en-US")
        self.assertEqual(config["rate"], 1.5)

    def test_health_check(self):
        """测试健康检查"""
        tts = BrowserTTS()
        self.assertTrue(tts.health_check())


if __name__ == "__main__":
    unittest.main()
