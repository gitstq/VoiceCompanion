"""
VoiceCompanion LLM模块 - Anthropic Claude API实现

通过Anthropic Claude API进行对话。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseLLM, LLMError

logger = logging.getLogger(__name__)


class ClaudeLLM(BaseLLM):
    """Anthropic Claude LLM引擎

    使用Anthropic Claude API进行对话，支持流式输出。

    Attributes:
        api_key: Anthropic API密钥
        model: 模型名称
        max_retries: 最大重试次数
        anthropic_version: API版本

    Examples:
        >>> llm = ClaudeLLM(api_key="sk-ant-xxx", model="claude-3-haiku-20240307")
        >>> response = llm.chat([{"role": "user", "content": "你好"}])
    """

    BASE_URL = "https://api.anthropic.com"

    def __init__(
        self,
        api_key: str = "",
        model: str = "claude-3-haiku-20240307",
        max_retries: int = 3,
        anthropic_version: str = "2023-06-01",
    ) -> None:
        """初始化Claude LLM引擎

        Args:
            api_key: Anthropic API密钥
            model: 模型名称
            max_retries: 最大重试次数
            anthropic_version: API版本号
        """
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.anthropic_version = anthropic_version

    def _convert_messages(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """将OpenAI格式的消息转换为Claude格式

        Claude API要求system字段单独传递，消息只有user和assistant两种角色。

        Args:
            messages: OpenAI格式的消息列表

        Returns:
            包含system和converted_messages的字典
        """
        system_prompt = ""
        converted = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                system_prompt = content
            elif role == "assistant":
                converted.append({"role": "assistant", "content": content})
            elif role == "user":
                converted.append({"role": "user", "content": content})

        # Claude要求消息以user开头
        if converted and converted[0]["role"] != "user":
            converted.insert(0, {"role": "user", "content": "你好"})

        return {"system": system_prompt, "messages": converted}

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
            raise LLMError("未设置Anthropic API密钥")

        url = f"{self.BASE_URL}/v1/messages"
        converted = self._convert_messages(messages)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": converted["messages"],
            "max_tokens": 4096,
        }
        if converted["system"]:
            payload["system"] = converted["system"]

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.anthropic_version,
            "Content-Type": "application/json",
        }

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                response = urllib.request.urlopen(req, timeout=60)
                result = json.loads(response.read().decode("utf-8"))

                content_blocks = result.get("content", [])
                text_parts = [
                    block.get("text", "")
                    for block in content_blocks
                    if block.get("type") == "text"
                ]
                full_text = "".join(text_parts)

                if full_text:
                    logger.info("Claude回复完成，长度: %d", len(full_text))
                    return full_text

                raise LLMError("Claude返回空回复")

            except urllib.error.HTTPError as e:
                last_error = e
                error_body = e.read().decode("utf-8", errors="replace")
                logger.warning(
                    "Claude API错误 %d (尝试 %d/%d): %s",
                    e.code, attempt + 1, self.max_retries, error_body,
                )
                if e.code < 500:
                    break
            except urllib.error.URLError as e:
                last_error = e
                logger.warning(
                    "Claude连接失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e.reason,
                )

        raise LLMError(f"Claude API调用失败（已重试{self.max_retries}次）: {last_error}")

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
            raise LLMError("未设置Anthropic API密钥")

        url = f"{self.BASE_URL}/v1/messages"
        converted = self._convert_messages(messages)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": converted["messages"],
            "max_tokens": 4096,
            "stream": True,
        }
        if converted["system"]:
            payload["system"] = converted["system"]

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.anthropic_version,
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
                    try:
                        event = json.loads(data_str)
                        event_type = event.get("type", "")

                        if event_type == "content_block_delta":
                            delta = event.get("delta", {})
                            if delta.get("type") == "text_delta":
                                text = delta.get("text", "")
                                if text:
                                    yield text
                        elif event_type == "message_stop":
                            return
                    except json.JSONDecodeError:
                        continue

        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise LLMError(f"Claude流式API错误 {e.code}: {error_body}")
        except urllib.error.URLError as e:
            raise LLMError(f"Claude流式连接失败: {e.reason}")

    def health_check(self) -> bool:
        """检查API是否可用

        Returns:
            API密钥是否已配置
        """
        return bool(self.api_key)
