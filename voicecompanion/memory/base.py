"""
VoiceCompanion Memory模块 - 记忆管理基类
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class MemoryError(Exception):
    """记忆管理异常"""

    pass


class BaseMemory(ABC):
    """记忆管理器抽象基类

    定义所有记忆管理器必须实现的接口。
    负责管理对话历史和上下文。

    Examples:
        >>> class MyMemory(BaseMemory):
        ...     def add_user_message(self, text):
        ...         pass
        ...     def add_assistant_message(self, text):
        ...         pass
        ...     def get_messages(self):
        ...         return []
        ...     def clear(self):
        ...         pass
    """

    @abstractmethod
    def add_user_message(self, text: str) -> None:
        """添加用户消息

        Args:
            text: 用户消息内容
        """
        raise NotImplementedError

    @abstractmethod
    def add_assistant_message(self, text: str) -> None:
        """添加助手回复

        Args:
            text: 助手回复内容
        """
        raise NotImplementedError

    @abstractmethod
    def get_messages(self) -> List[Dict[str, str]]:
        """获取对话消息列表

        Returns:
            消息列表，每条消息包含role和content字段
        """
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        """清除所有记忆"""
        raise NotImplementedError

    def count_tokens(self) -> int:
        """估算当前记忆的token数量

        Returns:
            估算的token数
        """
        messages = self.get_messages()
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            # 简单估算：中文约1.5字符/token，英文约4字符/token
            chinese_chars = sum(1 for c in content if "\u4e00" <= c <= "\u9fff")
            other_chars = len(content) - chinese_chars
            total += int(chinese_chars / 1.5) + int(other_chars / 4)
        return max(total, 0)
