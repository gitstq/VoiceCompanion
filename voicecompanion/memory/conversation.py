"""
VoiceCompanion Memory模块 - 对话记忆实现

管理完整的对话历史，支持token计数和窗口滑动。
"""

import logging
from typing import Dict, List, Optional

from .base import BaseMemory, MemoryError

logger = logging.getLogger(__name__)


class ConversationMemory(BaseMemory):
    """对话记忆管理器

    管理完整的对话历史记录，支持token计数和窗口滑动。
    当对话超过最大token限制时，自动裁剪最早的消息。

    Attributes:
        max_tokens: 最大token数量
        system_prompt: 系统提示词
        messages: 对话消息列表

    Examples:
        >>> memory = ConversationMemory(max_tokens=4000, system_prompt="你是助手")
        >>> memory.add_user_message("你好")
        >>> memory.add_assistant_message("你好！有什么可以帮你的？")
        >>> messages = memory.get_messages()
    """

    def __init__(
        self,
        max_tokens: int = 4000,
        system_prompt: str = "",
    ) -> None:
        """初始化对话记忆管理器

        Args:
            max_tokens: 最大token数量限制
            system_prompt: 系统提示词（始终保留在消息列表开头）
        """
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self._messages: List[Dict[str, str]] = []

        if system_prompt:
            self._messages.append({
                "role": "system",
                "content": system_prompt,
            })

    def add_user_message(self, text: str) -> None:
        """添加用户消息

        添加后自动检查token数量，必要时裁剪历史。

        Args:
            text: 用户消息内容
        """
        self._messages.append({
            "role": "user",
            "content": text,
        })
        logger.debug("添加用户消息: %s", text[:50])
        self._trim_if_needed()

    def add_assistant_message(self, text: str) -> None:
        """添加助手回复

        添加后自动检查token数量，必要时裁剪历史。

        Args:
            text: 助手回复内容
        """
        self._messages.append({
            "role": "assistant",
            "content": text,
        })
        logger.debug("添加助手消息: %s", text[:50])
        self._trim_if_needed()

    def get_messages(self) -> List[Dict[str, str]]:
        """获取对话消息列表

        Returns:
            包含所有消息的列表（深拷贝）
        """
        return [msg.copy() for msg in self._messages]

    def get_last_n_messages(self, n: int) -> List[Dict[str, str]]:
        """获取最近N条消息

        Args:
            n: 消息数量

        Returns:
            最近N条消息的列表
        """
        return [msg.copy() for msg in self._messages[-n:]]

    def clear(self) -> None:
        """清除所有对话历史，保留系统提示词"""
        self._messages = []
        if self.system_prompt:
            self._messages.append({
                "role": "system",
                "content": self.system_prompt,
            })
        logger.info("对话历史已清除")

    def _trim_if_needed(self) -> None:
        """检查并裁剪消息以保持在token限制内

        始终保留system消息，从最早的非system消息开始裁剪。
        """
        while self.count_tokens() > self.max_tokens and len(self._messages) > 1:
            # 找到第一条非system消息并移除
            for i, msg in enumerate(self._messages):
                if msg["role"] != "system":
                    removed = self._messages.pop(i)
                    logger.debug(
                        "裁剪消息 (token超限): role=%s, content=%s",
                        removed["role"],
                        removed["content"][:30],
                    )
                    break
            else:
                break

    def get_message_count(self) -> int:
        """获取消息数量

        Returns:
            消息总数（包括system消息）
        """
        return len(self._messages)

    def get_context_length(self) -> int:
        """获取上下文长度（字符数）

        Returns:
            所有消息内容的总字符数
        """
        return sum(len(msg.get("content", "")) for msg in self._messages)
