"""
VoiceCompanion LLM模块 - 大语言模型基类
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Generator, List, Optional


class LLMError(Exception):
    """LLM异常基类"""

    pass


class BaseLLM(ABC):
    """LLM引擎抽象基类

    定义所有LLM引擎必须实现的接口。
    子类需要实现chat和chat_stream方法。

    Examples:
        >>> class MyLLM(BaseLLM):
        ...     def chat(self, messages):
        ...         return "回复内容"
        ...     def chat_stream(self, messages):
        ...         yield "回复"
        ...         yield "内容"
    """

    @abstractmethod
    def chat(self, messages: List[Dict[str, str]]) -> str:
        """发送对话消息并获取回复

        Args:
            messages: 对话消息列表，每条消息包含role和content字段

        Returns:
            LLM回复文本

        Raises:
            LLMError: 调用失败
        """
        raise NotImplementedError

    def chat_stream(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """流式发送对话消息并获取回复

        默认实现将chat方法的结果按字符yield。
        子类可以重写此方法以支持真正的流式输出。

        Args:
            messages: 对话消息列表

        Yields:
            回复文本的片段

        Raises:
            LLMError: 调用失败
        """
        response = self.chat(messages)
        # 模拟流式输出：按句子分割
        sentences = []
        current = ""
        for char in response:
            current += char
            if char in ("。", "！", "？", ".", "!", "?", "\n"):
                sentences.append(current)
                current = ""
        if current:
            sentences.append(current)

        for sentence in sentences:
            yield sentence

    def health_check(self) -> bool:
        """检查LLM引擎是否可用

        Returns:
            引擎是否健康可用
        """
        return True
