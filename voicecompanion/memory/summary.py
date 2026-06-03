"""
VoiceCompanion Memory模块 - 摘要记忆实现

自动摘要长对话，保留关键信息，在token限制内维护最大上下文。
"""

import logging
from typing import Dict, List, Optional

from .base import BaseMemory, MemoryError
from .conversation import ConversationMemory

logger = logging.getLogger(__name__)


class SummaryMemory(BaseMemory):
    """摘要记忆管理器

    在ConversationMemory基础上增加自动摘要功能。
    当对话超过摘要阈值时，自动将早期对话摘要为一条system消息，
    保留最近的关键对话。

    Attributes:
        max_tokens: 最大token数量
        summary_threshold: 触发摘要的token阈值
        system_prompt: 系统提示词
        summary: 对话摘要

    Examples:
        >>> memory = SummaryMemory(max_tokens=4000, summary_threshold=3000)
        >>> memory.add_user_message("你好")
        >>> memory.add_assistant_message("你好！")
        >>> messages = memory.get_messages()
    """

    def __init__(
        self,
        max_tokens: int = 4000,
        summary_threshold: int = 3000,
        system_prompt: str = "",
    ) -> None:
        """初始化摘要记忆管理器

        Args:
            max_tokens: 最大token数量限制
            summary_threshold: 触发摘要的token阈值
            system_prompt: 系统提示词
        """
        self.max_tokens = max_tokens
        self.summary_threshold = summary_threshold
        self.system_prompt = system_prompt
        self._summary: str = ""
        self._conversation = ConversationMemory(
            max_tokens=max_tokens,
            system_prompt=system_prompt,
        )

    def add_user_message(self, text: str) -> None:
        """添加用户消息

        添加后检查是否需要触发摘要。

        Args:
            text: 用户消息内容
        """
        self._conversation.add_user_message(text)
        self._check_and_summarize()

    def add_assistant_message(self, text: str) -> None:
        """添加助手回复

        添加后检查是否需要触发摘要。

        Args:
            text: 助手回复内容
        """
        self._conversation.add_assistant_message(text)
        self._check_and_summarize()

    def get_messages(self) -> List[Dict[str, str]]:
        """获取对话消息列表

        如果存在摘要，将其作为system消息添加到列表开头。

        Returns:
            消息列表
        """
        messages = self._conversation.get_messages()

        if self._summary:
            # 将摘要插入到system消息之后
            result = []
            for msg in messages:
                result.append(msg)
                if msg["role"] == "system" and self._summary:
                    result.append({
                        "role": "system",
                        "content": f"[对话摘要] {self._summary}",
                    })
                    # 只插入一次
                    break
            return result

        return messages

    def clear(self) -> None:
        """清除所有记忆，包括摘要"""
        self._summary = ""
        self._conversation.clear()
        logger.info("摘要记忆已清除")

    def get_summary(self) -> str:
        """获取当前对话摘要

        Returns:
            摘要文本
        """
        return self._summary

    def set_summary(self, summary: str) -> None:
        """手动设置对话摘要

        Args:
            summary: 摘要文本
        """
        self._summary = summary
        logger.info("对话摘要已更新: %s", summary[:100])

    def _check_and_summarize(self) -> None:
        """检查是否需要触发摘要

        当token数量超过阈值时，自动摘要早期对话。
        """
        token_count = self._conversation.count_tokens()

        if token_count > self.summary_threshold:
            logger.info(
                "Token数量 (%d) 超过阈值 (%d)，触发摘要",
                token_count,
                self.summary_threshold,
            )
            self._generate_summary()

    def _generate_summary(self) -> None:
        """生成对话摘要

        将早期对话（保留最近几轮）提取关键信息生成摘要。
        使用简单的文本提取方法，不依赖LLM。
        """
        messages = self._conversation.get_messages()
        if len(messages) <= 3:
            return

        # 保留system消息和最近4条消息（2轮对话）
        keep_count = 4
        old_messages = messages[:-keep_count]
        new_messages = messages[-keep_count:]

        # 从旧消息中提取摘要
        summary_parts = []
        user_msgs = []
        assistant_msgs = []

        for msg in old_messages:
            if msg["role"] == "user":
                user_msgs.append(msg["content"])
            elif msg["role"] == "assistant":
                assistant_msgs.append(msg["content"])

        # 构建简单摘要
        if user_msgs:
            topics = []
            for msg in user_msgs[:5]:
                # 提取每条消息的前50个字符作为主题
                topic = msg[:50].strip()
                if len(msg) > 50:
                    topic += "..."
                topics.append(topic)

            summary = f"用户讨论了{len(user_msgs)}个话题: " + "; ".join(topics)

            if self._summary:
                summary = f"{self._summary} | {summary}"

            self._summary = summary

        # 重建对话，只保留system消息和最近的消息
        self._conversation._messages = []
        for msg in new_messages:
            if msg["role"] == "system":
                self._conversation._messages.append(msg)
            else:
                self._conversation._messages.append(msg)

        # 确保system消息在最前面
        if self.system_prompt:
            has_system = any(
                msg["role"] == "system" for msg in self._conversation._messages
            )
            if not has_system:
                self._conversation._messages.insert(0, {
                    "role": "system",
                    "content": self.system_prompt,
                })

        logger.info("摘要生成完成: %s", self._summary[:100])

    def get_stats(self) -> Dict[str, int]:
        """获取记忆统计信息

        Returns:
            包含token数、消息数等统计的字典
        """
        return {
            "token_count": self.count_tokens(),
            "max_tokens": self.max_tokens,
            "summary_threshold": self.summary_threshold,
            "message_count": len(self._conversation._messages),
            "has_summary": bool(self._summary),
            "summary_length": len(self._summary),
        }
