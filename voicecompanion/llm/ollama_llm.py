"""
VoiceCompanion LLM模块 - Ollama本地LLM实现

通过Ollama本地推理引擎进行对话。
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List

from .base import BaseLLM, LLMError

logger = logging.getLogger(__name__)


class OllamaLLM(BaseLLM):
    """Ollama本地LLM引擎

    通过Ollama本地推理引擎进行对话，支持流式输出。
    无需API密钥，完全本地运行。

    Attributes:
        base_url: Ollama服务地址
        model: 模型名称
        max_retries: 最大重试次数

    Examples:
        >>> llm = OllamaLLM(model="llama3")
        >>> response = llm.chat([{"role": "user", "content": "你好"}])
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        max_retries: int = 3,
    ) -> None:
        """初始化Ollama LLM引擎

        Args:
            base_url: Ollama API地址
            model: 模型名称
            max_retries: 最大重试次数
        """
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_retries = max_retries

    def chat(self, messages: List[Dict[str, str]]) -> str:
        """发送对话消息并获取回复

        Args:
            messages: 对话消息列表

        Returns:
            LLM回复文本

        Raises:
            LLMError: 调用失败
        """
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        headers = {"Content-Type": "application/json"}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                response = urllib.request.urlopen(req, timeout=120)
                result = json.loads(response.read().decode("utf-8"))

                content = result.get("message", {}).get("content", "")
                if content:
                    logger.info("Ollama回复完成，长度: %d", len(content))
                    return content

                raise LLMError("Ollama返回空回复")

            except urllib.error.URLError as e:
                last_error = e
                logger.warning(
                    "Ollama连接失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e.reason,
                )
            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(
                    "Ollama响应解析失败 (尝试 %d/%d): %s",
                    attempt + 1, self.max_retries, e,
                )

        raise LLMError(f"Ollama调用失败（已重试{self.max_retries}次）: {last_error}")

    def chat_stream(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """流式发送对话消息

        Args:
            messages: 对话消息列表

        Yields:
            回复文本片段

        Raises:
            LLMError: 调用失败
        """
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }

        headers = {"Content-Type": "application/json"}

        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            response = urllib.request.urlopen(req, timeout=120)

            buffer = ""
            while True:
                chunk = response.read(1)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="replace")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        event = json.loads(line)
                        content = event.get("message", {}).get("content", "")
                        if content:
                            yield content
                        if event.get("done", False):
                            return
                    except json.JSONDecodeError:
                        continue

        except urllib.error.URLError as e:
            raise LLMError(f"Ollama流式连接失败: {e.reason}")

    def list_models(self) -> List[str]:
        """列出可用的模型

        Returns:
            模型名称列表

        Raises:
            LLMError: 获取模型列表失败
        """
        try:
            url = f"{self.base_url}/api/tags"
            req = urllib.request.Request(url, method="GET")
            response = urllib.request.urlopen(req, timeout=10)
            result = json.loads(response.read().decode("utf-8"))
            models = [m.get("name", "") for m in result.get("models", [])]
            return models
        except Exception as e:
            raise LLMError(f"获取Ollama模型列表失败: {e}")

    def health_check(self) -> bool:
        """检查Ollama服务是否可用

        Returns:
            Ollama服务是否正在运行
        """
        try:
            url = f"{self.base_url}/api/tags"
            req = urllib.request.Request(url, method="GET")
            urllib.request.urlopen(req, timeout=5)
            return True
        except Exception:
            return False
