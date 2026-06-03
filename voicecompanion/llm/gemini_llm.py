"""
VoiceCompanion LLM模块 - Google Gemini API实现

通过Google Gemini API进行对话。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseLLM, LLMError

logger = logging.getLogger(__name__)


class GeminiLLM(BaseLLM):
    """Google Gemini LLM引擎

    使用Google Gemini API进行对话，支持流式输出。

    Attributes:
        api_key: Google API密钥
        model: 模型名称
        max_retries: 最大重试次数

    Examples:
        >>> llm = GeminiLLM(api_key="xxx", model="gemini-pro")
        >>> response = llm.chat([{"role": "user", "content": "你好"}])
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(
        self,
        api_key: str = "",
        model: str = "gemini-pro",
        max_retries: int = 3,
    ) -> None:
        """初始化Gemini LLM引擎

        Args:
            api_key: Google API密钥
            model: 模型名称
            max_retries: 最大重试次数
        """
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """将OpenAI格式的消息转换为Gemini格式

        Args:
            messages: OpenAI格式的消息列表

        Returns:
            Gemini格式的内容列表
        """
        contents = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                # Gemini将system instruction单独处理
                continue
            elif role == "assistant":
                gemini_role = "model"
            else:
                gemini_role = "user"

            contents.append({
                "role": gemini_role,
                "parts": [{"text": content}],
            })

        return contents

    def _extract_system_prompt(self, messages: List[Dict[str, str]]) -> str:
        """从消息列表中提取system prompt

        Args:
            messages: 消息列表

        Returns:
            system prompt文本
        """
        for msg in messages:
            if msg.get("role") == "system":
                return msg.get("content", "")
        return ""

    def chat(self, messages: List[Dict[str, str]]) -> str:
        """发送对话消息并获取回复

        Args:
            messages: 对话消息列表

        Returns:
            LLM回复文本

        Raises:
            LLMError: API调用失败
        """
        if not self.api_key:
            raise LLMError("未设置Google API密钥")

        url = f"{self.BASE_URL}/models/{self.model}:generateContent?key={self.api_key}"
        contents = self._convert_messages(messages)
        system_prompt = self._extract_system_prompt(messages)

        payload: Dict[str, Any] = {"contents": contents}
        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        headers = {"Content-Type": "application/json"}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                response = urllib.request.urlopen(req, timeout=60)
                result = json.loads(response.read().decode("utf-8"))

                candidates = result.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        text = parts[0].get("text", "")
                        logger.info("Gemini回复完成，长度: %d", len(text))
                        return text

                raise LLMError("Gemini返回空回复")

            except urllib.error.HTTPError as e:
                last_error = e
                error_body = e.read().decode("utf-8", errors="replace")
                logger.warning(
                    "Gemini API错误 %d (尝试 %d/%d): %s",
                    e.code, attempt + 1, self.max_retries, error_body,
                )
                if e.code < 500:
                    break
            except urllib.error.URLError as e:
                last_error = e
                logger.warning(
                    "Gemini连接失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e.reason,
                )

        raise LLMError(f"Gemini API调用失败（已重试{self.max_retries}次）: {last_error}")

    def chat_stream(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """流式发送对话消息

        Args:
            messages: 对话消息列表

        Yields:
            回复文本片段

        Raises:
            LLMError: API调用失败
        """
        if not self.api_key:
            raise LLMError("未设置Google API密钥")

        url = f"{self.BASE_URL}/models/{self.model}:streamGenerateContent?alt=sse&key={self.api_key}"
        contents = self._convert_messages(messages)
        system_prompt = self._extract_system_prompt(messages)

        payload: Dict[str, Any] = {"contents": contents}
        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        headers = {"Content-Type": "application/json"}

        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            response = urllib.request.urlopen(req, timeout=60)

            buffer = ""
            while True:
                chunk = response.read(1)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="replace")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line or not line.startswith("data: "):
                        continue

                    data_str = line[6:]
                    try:
                        event = json.loads(data_str)
                        candidates = event.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            if parts:
                                text = parts[0].get("text", "")
                                if text:
                                    yield text
                    except json.JSONDecodeError:
                        continue

        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise LLMError(f"Gemini流式API错误 {e.code}: {error_body}")
        except urllib.error.URLError as e:
            raise LLMError(f"Gemini流式连接失败: {e.reason}")

    def health_check(self) -> bool:
        """检查API是否可用

        Returns:
            API密钥是否已配置
        """
        return bool(self.api_key)
