"""
VoiceCompanion LLM模块 - OpenAI API实现

支持OpenAI API及兼容API（如DeepSeek、通义千问等）。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseLLM, LLMError

logger = logging.getLogger(__name__)


class OpenAILLM(BaseLLM):
    """OpenAI兼容API LLM引擎

    支持OpenAI官方API及所有兼容OpenAI格式的API服务，
    包括DeepSeek、通义千问、Moonshot等。

    Attributes:
        api_key: API密钥
        model: 模型名称
        base_url: API基础URL
        max_retries: 最大重试次数
        temperature: 采样温度

    Examples:
        >>> llm = OpenAILLM(api_key="sk-xxx", model="gpt-4o-mini")
        >>> response = llm.chat([{"role": "user", "content": "你好"}])
    """

    def __init__(
        self,
        api_key: str = "",
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        max_retries: int = 3,
        temperature: float = 0.7,
    ) -> None:
        """初始化OpenAI LLM引擎

        Args:
            api_key: API密钥
            model: 模型名称
            base_url: API基础URL
            max_retries: 最大重试次数
            temperature: 采样温度
        """
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.temperature = temperature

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
            raise LLMError("未设置API密钥")

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stream": False,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                response = urllib.request.urlopen(req, timeout=60)
                result = json.loads(response.read().decode("utf-8"))

                choices = result.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    logger.info("OpenAI LLM回复完成，长度: %d", len(content))
                    return content

                raise LLMError("API返回空回复")

            except urllib.error.HTTPError as e:
                last_error = e
                error_body = e.read().decode("utf-8", errors="replace")
                logger.warning(
                    "OpenAI API错误 %d (尝试 %d/%d): %s",
                    e.code, attempt + 1, self.max_retries, error_body,
                )
                if e.code < 500:
                    break
            except urllib.error.URLError as e:
                last_error = e
                logger.warning(
                    "OpenAI API连接失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e.reason,
                )
            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(
                    "OpenAI API响应解析失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e,
                )

        raise LLMError(f"OpenAI API调用失败（已重试{self.max_retries}次）: {last_error}")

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
            raise LLMError("未设置API密钥")

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stream": True,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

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
                    if data_str == "[DONE]":
                        return

                    try:
                        event = json.loads(data_str)
                        delta = event.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise LLMError(f"OpenAI流式API错误 {e.code}: {error_body}")
        except urllib.error.URLError as e:
            raise LLMError(f"OpenAI流式API连接失败: {e.reason}")

    def health_check(self) -> bool:
        """检查API是否可用

        Returns:
            API密钥是否已配置
        """
        return bool(self.api_key)
