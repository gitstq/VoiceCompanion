"""
VoiceCompanion Memory模块测试

测试记忆管理基类、对话记忆和摘要记忆。
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from voicecompanion.memory.base import BaseMemory, MemoryError
from voicecompanion.memory.conversation import ConversationMemory
from voicecompanion.memory.summary import SummaryMemory


class TestBaseMemory(unittest.TestCase):
    """记忆基类测试"""

    def test_base_memory_abstract(self):
        """测试基类不能直接实例化"""
        with self.assertRaises(TypeError):
            BaseMemory()

    def test_base_memory_subclass(self):
        """测试子类实现"""
        class MockMemory(BaseMemory):
            def __init__(self):
                self._messages = []
            def add_user_message(self, text):
                self._messages.append({"role": "user", "content": text})
            def add_assistant_message(self, text):
                self._messages.append({"role": "assistant", "content": text})
            def get_messages(self):
                return self._messages
            def clear(self):
                self._messages = []

        mem = MockMemory()
        mem.add_user_message("hello")
        self.assertEqual(len(mem.get_messages()), 1)

    def test_count_tokens_empty(self):
        """测试空记忆token计数"""
        class MockMemory(BaseMemory):
            def add_user_message(self, text): pass
            def add_assistant_message(self, text): pass
            def get_messages(self): return []
            def clear(self): pass

        mem = MockMemory()
        self.assertEqual(mem.count_tokens(), 0)


class TestConversationMemory(unittest.TestCase):
    """对话记忆测试"""

    def test_creation_with_system_prompt(self):
        """测试带system prompt创建"""
        mem = ConversationMemory(system_prompt="你是助手")
        messages = mem.get_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "system")

    def test_creation_without_system_prompt(self):
        """测试不带system prompt创建"""
        mem = ConversationMemory()
        messages = mem.get_messages()
        self.assertEqual(len(messages), 0)

    def test_add_user_message(self):
        """测试添加用户消息"""
        mem = ConversationMemory()
        mem.add_user_message("你好")
        messages = mem.get_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[0]["content"], "你好")

    def test_add_assistant_message(self):
        """测试添加助手消息"""
        mem = ConversationMemory()
        mem.add_assistant_message("你好！")
        messages = mem.get_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "assistant")

    def test_message_order(self):
        """测试消息顺序"""
        mem = ConversationMemory(system_prompt="你是助手")
        mem.add_user_message("问题1")
        mem.add_assistant_message("回答1")
        mem.add_user_message("问题2")
        messages = mem.get_messages()
        self.assertEqual(len(messages), 4)
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[1]["role"], "user")
        self.assertEqual(messages[2]["role"], "assistant")
        self.assertEqual(messages[3]["role"], "user")

    def test_clear(self):
        """测试清除历史"""
        mem = ConversationMemory(system_prompt="你是助手")
        mem.add_user_message("你好")
        mem.add_assistant_message("你好！")
        mem.clear()
        messages = mem.get_messages()
        # system消息应保留
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "system")

    def test_clear_without_system_prompt(self):
        """测试无system prompt时清除"""
        mem = ConversationMemory()
        mem.add_user_message("你好")
        mem.clear()
        messages = mem.get_messages()
        self.assertEqual(len(messages), 0)

    def test_get_last_n_messages(self):
        """测试获取最近N条消息"""
        mem = ConversationMemory()
        mem.add_user_message("msg1")
        mem.add_assistant_message("msg2")
        mem.add_user_message("msg3")
        mem.add_assistant_message("msg4")
        last_2 = mem.get_last_n_messages(2)
        self.assertEqual(len(last_2), 2)
        self.assertEqual(last_2[0]["content"], "msg3")

    def test_trim_on_token_limit(self):
        """测试token限制裁剪"""
        mem = ConversationMemory(
            max_tokens=50,
            system_prompt="你是助手",
        )
        # 添加大量消息触发裁剪
        for i in range(20):
            mem.add_user_message(f"这是第{i}条用户消息，内容比较长")
            mem.add_assistant_message(f"这是第{i}条助手回复，内容也比较长")

        # system消息应保留
        messages = mem.get_messages()
        self.assertTrue(any(m["role"] == "system" for m in messages))

    def test_message_count(self):
        """测试消息计数"""
        mem = ConversationMemory(system_prompt="你是助手")
        self.assertEqual(mem.get_message_count(), 1)
        mem.add_user_message("hello")
        self.assertEqual(mem.get_message_count(), 2)

    def test_context_length(self):
        """测试上下文长度"""
        mem = ConversationMemory()
        mem.add_user_message("你好世界")
        self.assertEqual(mem.get_context_length(), 4)

    def test_get_messages_deep_copy(self):
        """测试返回深拷贝"""
        mem = ConversationMemory()
        mem.add_user_message("hello")
        messages = mem.get_messages()
        messages[0]["content"] = "modified"
        # 原始消息不应被修改
        original = mem.get_messages()
        self.assertEqual(original[0]["content"], "hello")


class TestSummaryMemory(unittest.TestCase):
    """摘要记忆测试"""

    def test_creation(self):
        """测试创建摘要记忆"""
        mem = SummaryMemory(
            max_tokens=4000,
            summary_threshold=3000,
            system_prompt="你是助手",
        )
        messages = mem.get_messages()
        self.assertEqual(len(messages), 1)

    def test_add_and_get(self):
        """测试添加和获取消息"""
        mem = SummaryMemory()
        mem.add_user_message("你好")
        mem.add_assistant_message("你好！")
        messages = mem.get_messages()
        self.assertEqual(len(messages), 2)

    def test_clear(self):
        """测试清除"""
        mem = SummaryMemory(system_prompt="你是助手")
        mem.add_user_message("你好")
        mem.clear()
        messages = mem.get_messages()
        self.assertEqual(len(messages), 1)

    def test_get_summary_empty(self):
        """测试空摘要"""
        mem = SummaryMemory()
        self.assertEqual(mem.get_summary(), "")

    def test_set_summary(self):
        """测试手动设置摘要"""
        mem = SummaryMemory()
        mem.set_summary("用户讨论了天气")
        self.assertEqual(mem.get_summary(), "用户讨论了天气")

    def test_get_stats(self):
        """测试统计信息"""
        mem = SummaryMemory(max_tokens=4000, summary_threshold=3000)
        mem.add_user_message("你好")
        stats = mem.get_stats()
        self.assertIn("token_count", stats)
        self.assertIn("max_tokens", stats)
        self.assertIn("summary_threshold", stats)
        self.assertEqual(stats["max_tokens"], 4000)

    def test_messages_with_summary(self):
        """测试带摘要的消息列表"""
        mem = SummaryMemory(system_prompt="你是助手")
        mem.set_summary("之前讨论了天气")
        messages = mem.get_messages()
        # 应有system消息和摘要消息
        self.assertTrue(len(messages) >= 2)
        has_summary = any("对话摘要" in m.get("content", "") for m in messages)
        self.assertTrue(has_summary)

    def test_small_conversation_no_summary(self):
        """测试小对话不触发摘要"""
        mem = SummaryMemory(
            max_tokens=4000,
            summary_threshold=3000,
        )
        mem.add_user_message("hi")
        mem.add_assistant_message("hello")
        self.assertEqual(mem.get_summary(), "")


if __name__ == "__main__":
    unittest.main()
