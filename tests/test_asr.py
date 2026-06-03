"""
VoiceCompanion ASR模块测试

测试ASR基类、Whisper ASR、浏览器ASR和文件ASR。
"""

import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock, PropertyMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from voicecompanion.asr.base import BaseASR, ASRError
from voicecompanion.asr.whisper import WhisperASR
from voicecompanion.asr.browser_asr import BrowserASR
from voicecompanion.asr.file_asr import FileASR


class TestBaseASR(unittest.TestCase):
    """ASR基类测试"""

    def test_base_asr_abstract(self):
        """测试基类不能直接实例化"""
        with self.assertRaises(TypeError):
            BaseASR()

    def test_base_asr_subclass(self):
        """测试子类必须实现transcribe"""
        class MockASR(BaseASR):
            def transcribe(self, audio_data, language=None):
                return "result"

        asr = MockASR()
        self.assertEqual(asr.transcribe(b"audio"), "result")

    def test_health_check_default(self):
        """测试默认健康检查"""
        class MockASR(BaseASR):
            def transcribe(self, audio_data, language=None):
                return "result"

        asr = MockASR()
        self.assertTrue(asr.health_check())


class TestWhisperASR(unittest.TestCase):
    """Whisper ASR测试"""

    def test_creation(self):
        """测试创建Whisper ASR"""
        asr = WhisperASR(api_key="test-key", model="whisper-1", language="zh")
        self.assertEqual(asr.api_key, "test-key")
        self.assertEqual(asr.model, "whisper-1")
        self.assertEqual(asr.language, "zh")

    def test_creation_defaults(self):
        """测试默认参数创建"""
        asr = WhisperASR()
        self.assertEqual(asr.model, "whisper-1")
        self.assertEqual(asr.language, "zh")
        self.assertEqual(asr.base_url, "https://api.openai.com/v1")

    def test_transcribe_no_api_key(self):
        """测试无API密钥时抛出异常"""
        asr = WhisperASR(api_key="")
        with self.assertRaises(ASRError):
            asr.transcribe(b"audio data")

    def test_health_check_with_key(self):
        """测试有API密钥时健康检查"""
        asr = WhisperASR(api_key="test-key")
        self.assertTrue(asr.health_check())

    def test_health_check_without_key(self):
        """测试无API密钥时健康检查"""
        asr = WhisperASR(api_key="")
        self.assertFalse(asr.health_check())

    @patch("voicecompanion.asr.whisper.urllib.request.urlopen")
    def test_transcribe_success(self, mock_urlopen):
        """测试成功识别"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"text": "你好世界"}).encode("utf-8")
        mock_urlopen.return_value = mock_response

        asr = WhisperASR(api_key="test-key")
        result = asr.transcribe(b"audio data")
        self.assertEqual(result, "你好世界")

    @patch("voicecompanion.asr.whisper.urllib.request.urlopen")
    def test_transcribe_with_language_override(self, mock_urlopen):
        """测试语言覆盖"""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"text": "hello"}).encode("utf-8")
        mock_urlopen.return_value = mock_response

        asr = WhisperASR(api_key="test-key", language="zh")
        result = asr.transcribe(b"audio data", language="en")
        self.assertEqual(result, "hello")


class TestBrowserASR(unittest.TestCase):
    """浏览器ASR测试"""

    def test_creation(self):
        """测试创建浏览器ASR"""
        asr = BrowserASR(language="zh-CN")
        self.assertEqual(asr.language, "zh-CN")

    def test_transcribe_returns_pending_text(self):
        """测试返回待处理文本"""
        asr = BrowserASR()
        asr.set_text("你好世界")
        result = asr.transcribe(b"")
        self.assertEqual(result, "你好世界")

    def test_transcribe_clears_pending(self):
        """测试识别后清空缓冲"""
        asr = BrowserASR()
        asr.set_text("第一次")
        asr.transcribe(b"")
        result = asr.transcribe(b"")
        self.assertEqual(result, "")

    def test_set_text(self):
        """测试设置文本"""
        asr = BrowserASR()
        asr.set_text("测试文本")
        self.assertEqual(asr._pending_text, "测试文本")

    def test_get_config(self):
        """测试获取配置"""
        asr = BrowserASR(language="en-US")
        config = asr.get_config()
        self.assertEqual(config["type"], "browser")
        self.assertEqual(config["language"], "en-US")

    def test_health_check(self):
        """测试健康检查"""
        asr = BrowserASR()
        self.assertTrue(asr.health_check())


class TestFileASR(unittest.TestCase):
    """文件ASR测试"""

    def test_creation(self):
        """测试创建文件ASR"""
        asr = FileASR(api_key="test-key")
        self.assertIsNotNone(asr.whisper)

    def test_supported_formats(self):
        """测试支持的格式"""
        self.assertIn(".wav", FileASR.SUPPORTED_FORMATS)
        self.assertIn(".mp3", FileASR.SUPPORTED_FORMATS)
        self.assertIn(".ogg", FileASR.SUPPORTED_FORMATS)

    def test_transcribe_file_not_found(self):
        """测试文件不存在"""
        asr = FileASR(api_key="test-key")
        with self.assertRaises(ASRError):
            asr.transcribe_file("/nonexistent/file.wav")

    def test_transcribe_file_unsupported_format(self):
        """测试不支持的格式"""
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"not audio")
            f.flush()
            asr = FileASR(api_key="test-key")
            with self.assertRaises(ASRError):
                asr.transcribe_file(f.name)
            os.unlink(f.name)

    def test_health_check(self):
        """测试健康检查"""
        asr = FileASR(api_key="test-key")
        self.assertTrue(asr.health_check())
        asr_no_key = FileASR(api_key="")
        self.assertFalse(asr_no_key.health_check())


if __name__ == "__main__":
    unittest.main()
