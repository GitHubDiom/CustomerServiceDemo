#!/usr/bin/env python3
"""
对话记忆管理
功能：
1. 维护对话历史（最近 N 轮）
2. 支持多轮对话上下文
3. 会话状态管理
"""

from typing import List, Dict, Optional
from datetime import datetime

from .utils import config, LoggerMixin


class MemoryManager(LoggerMixin):
    """
    对话记忆管理器

    维护对话历史，支持多轮对话
    """

    def __init__(self, window_size: Optional[int] = None):
        """
        初始化记忆管理器

        参数:
            window_size: 对话窗口大小（保留最近 N 轮对话）
        """
        self.window_size = window_size or config.MEMORY_WINDOW_SIZE
        self.history: List[Dict] = []
        self.session_id = self._generate_session_id()

        self.logger.info(f"记忆管理器初始化完成, 窗口大小: {self.window_size}")

    def add_turn(self, user_input: str, assistant_output: str, metadata: Optional[Dict] = None):
        """
        添加一轮对话

        参数:
            user_input: 用户输入
            assistant_output: 助手输出
            metadata: 元数据（可选）
        """
        turn = {
            "timestamp": datetime.now().isoformat(),
            "role": "user",
            "content": user_input
        }
        self.history.append(turn)

        turn = {
            "timestamp": datetime.now().isoformat(),
            "role": "assistant",
            "content": assistant_output,
            "metadata": metadata or {}
        }
        self.history.append(turn)

        # 保持窗口大小
        if len(self.history) > self.window_size * 2:  # 每轮2条消息
            self.history = self.history[-(self.window_size * 2):]

        self.logger.debug(f"添加对话轮次, 当前历史长度: {len(self.history) // 2}")

    def get_history(self, n_turns: Optional[int] = None) -> List[Dict]:
        """
        获取对话历史

        参数:
            n_turns: 获取最近 N 轮（默认全部）

        返回:
            对话历史列表
        """
        if n_turns is None:
            return self.history.copy()

        # 每轮包含 2 条消息（user + assistant）
        return self.history[-(n_turns * 2):].copy()

    def get_recent_messages(self, n: int = 5) -> List[Dict]:
        """
        获取最近的 N 条消息（不区分轮次）

        参数:
            n: 消息数量

        返回:
            最近的 N 条消息
        """
        return self.history[-n:].copy() if self.history else []

    def clear(self):
        """清空对话历史"""
        self.history.clear()
        self.session_id = self._generate_session_id()
        self.logger.info("对话历史已清空")

    def get_context_summary(self) -> str:
        """
        获取上下文摘要（用于传递给 LLM）

        返回:
            格式化的对话历史字符串
        """
        if not self.history:
            return "无对话历史"

        lines = []
        for msg in self.history[-10:]:  # 最近 10 条消息
            role = msg["role"]
            content = msg["content"][:100]  # 限制长度
            lines.append(f"{role}: {content}")

        return "\n".join(lines)

    def get_user_inputs(self, n: int = 3) -> List[str]:
        """
        获取最近的用户输入

        参数:
            n: 数量

        返回:
            用户输入列表
        """
        user_messages = [msg["content"] for msg in self.history if msg["role"] == "user"]
        return user_messages[-n:] if user_messages else []

    def get_statistics(self) -> Dict:
        """
        获取对话统计信息

        返回:
            统计信息字典
        """
        total_turns = len(self.history) // 2
        user_messages = [msg for msg in self.history if msg["role"] == "user"]
        assistant_messages = [msg for msg in self.history if msg["role"] == "assistant"]

        return {
            "session_id": self.session_id,
            "total_turns": total_turns,
            "total_messages": len(self.history),
            "user_messages": len(user_messages),
            "assistant_messages": len(assistant_messages),
            "window_size": self.window_size
        }

    def _generate_session_id(self) -> str:
        """生成会话 ID"""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    def export_history(self) -> List[Dict]:
        """
        导出对话历史（用于保存或分析）

        返回:
            完整的对话历史
        """
        return {
            "session_id": self.session_id,
            "window_size": self.window_size,
            "total_turns": len(self.history) // 2,
            "history": self.history.copy(),
            "statistics": self.get_statistics()
        }

    def import_history(self, history_data: Dict):
        """
        导入对话历史

        参数:
            history_data: 历史数据（来自 export_history）
        """
        self.session_id = history_data.get("session_id", self._generate_session_id())
        self.window_size = history_data.get("window_size", self.window_size)
        self.history = history_data.get("history", [])

        self.logger.info(f"导入对话历史: {len(self.history) // 2} 轮")


if __name__ == "__main__":
    # 测试记忆管理器
    print("\n" + "=" * 60)
    print("记忆管理器测试")
    print("=" * 60 + "\n")

    manager = MemoryManager(window_size=5)

    # 模拟对话
    conversations = [
        ("我的订单什么时候发货？", "您的订单已发货，预计明天到达。"),
        ("物流单号是多少？", "物流单号是 SF1234567890。"),
        ("我上周买了什么？", "您上周购买了 iPhone 15 和 AirPods。"),
        ("iPhone 15 还有货吗？", "iPhone 15 目前有货，库存充足。"),
        ("我想退款", "请提供您的订单号，我们将为您处理退款。")
    ]

    for i, (user_msg, assistant_msg) in enumerate(conversations, 1):
        print(f"\n轮次 {i}:")
        print(f"用户: {user_msg}")
        print(f"助手: {assistant_msg}")

        manager.add_turn(user_msg, assistant_msg, metadata={"turn": i})

    # 测试获取历史
    print("\n" + "=" * 60)
    print("对话历史")
    print("=" * 60)

    history = manager.get_history()
    for msg in history:
        role = msg["role"]
        content = msg["content"]
        print(f"{role}: {content}")

    # 测试统计
    print("\n" + "=" * 60)
    print("统计信息")
    print("=" * 60)

    stats = manager.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")

    # 测试上下文摘要
    print("\n" + "=" * 60)
    print("上下文摘要")
    print("=" * 60)
    print(manager.get_context_summary())

    # 测试最近用户输入
    print("\n" + "=" * 60)
    print("最近 3 次用户输入")
    print("=" * 60)
    for i, input_text in enumerate(manager.get_user_inputs(3), 1):
        print(f"{i}. {input_text}")

    # 测试导出
    print("\n" + "=" * 60)
    print("导出历史")
    print("=" * 60)
    exported = manager.export_history()
    print(f"会话ID: {exported['session_id']}")
    print(f"总轮次: {exported['total_turns']}")

    print("\n✅ 测试完成")
