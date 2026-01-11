#!/usr/bin/env python3
"""
对话路由器（Orchestrator）
功能：
1. 协调各个 Agent 和模块
2. 管理对话流程
3. 处理异常和降级
"""

from typing import Dict, Optional

from .intent_classifier import IntentClassifier
from .sql_agent import SQLAgent
from .memory_manager import MemoryManager
from .utils import config, LoggerMixin


class ConversationOrchestrator(LoggerMixin):
    """
    对话路由器

    负责协调意图识别、SQL Agent、记忆管理等模块
    """

    def __init__(self):
        """初始化对话路由器"""
        self.logger.info("初始化对话路由器...")

        # 初始化各个模块
        self.intent_classifier = IntentClassifier()
        self.sql_agent = SQLAgent()
        self.memory_manager = MemoryManager()

        self.logger.info("对话路由器初始化完成")

    def process(self, user_input: str) -> Dict:
        """
        处理用户输入的主流程

        流程：
        1. 获取对话历史
        2. 意图识别
        3. 路由到对应 Agent
        4. 保存对话历史
        5. 返回结果

        参数:
            user_input: 用户输入

        返回:
            {
                "text": "回复文本",
                "intent": "意图类型",
                "sql": "SQL语句（如果有）",
                "data": "查询结果（如果有）",
                "metadata": {...}
            }
        """
        self.logger.info(f"开始处理用户输入: {user_input[:50]}...")

        try:
            # 1. 获取对话历史
            history = self.memory_manager.get_history(n_turns=5)
            self.logger.debug(f"获取对话历史: {len(history) // 2} 轮")

            # 2. 意图识别
            intent_result = self.intent_classifier.classify(user_input, history=history)
            intent = intent_result["intent"]
            entities = intent_result.get("entities", {})
            confidence = intent_result.get("confidence", 0.0)

            self.logger.info(f"意图识别: {intent} (置信度: {confidence})")

            # 3. 路由到对应 Agent
            response = self._route_to_agent(user_input, intent, entities)

            # 4. 添加意图信息到响应
            response["intent"] = intent
            response["confidence"] = confidence

            # 5. 保存对话历史
            self.memory_manager.add_turn(
                user_input,
                response["text"],
                metadata={
                    "intent": intent,
                    "confidence": confidence,
                    "sql": response.get("sql")
                }
            )

            self.logger.info("处理完成")
            return response

        except Exception as e:
            self.logger.error(f"处理失败: {e}", exc_info=True)
            return self._handle_error(e, user_input)

    def _route_to_agent(self, user_input: str, intent: str, entities: Dict) -> Dict:
        """
        根据意图路由到对应的 Agent

        参数:
            user_input: 用户输入
            intent: 意图类型
            entities: 实体信息

        返回:
            Agent 处理结果
        """
        self.logger.debug(f"路由到 Agent: intent={intent}")

        # 结构化数据查询（订单、商品、用户信息、售后）
        if intent in ["order_query", "product_query", "user_info", "after_sales"]:
            self.logger.info("使用 SQL Agent 处理")
            return self.sql_agent.query(user_input, intent=intent, entities=entities)

        # 通用问答（暂时返回默认回复，后续可以接入 RAG）
        elif intent == "general_qa":
            self.logger.info("使用通用问答处理")
            return self._handle_general_qa(user_input, entities)

        # 未知意图
        else:
            self.logger.warning(f"未知意图: {intent}")
            return {
                "text": "抱歉，我不太理解您的问题。您可以问我关于订单、商品、售后等问题。",
                "sql": None,
                "data": [],
                "metadata": {"success": False}
            }

    def _handle_general_qa(self, user_input: str, entities: Dict) -> Dict:
        """
        处理通用问答

        暂时返回默认回复，后续可以接入 RAG Agent
        """
        topic = entities.get("topic", "")

        # 简单的规则匹配
        if "配送" in user_input or "时效" in topic:
            text = "我们支持多种配送方式：\n1. 标准配送：3-5 个工作日\n2. 快速配送：1-2 个工作日\n3. 当日达：部分城市支持当日送达"
        elif "付款" in user_input or "支付" in user_input:
            text = "我们支持以下付款方式：\n1. 在线支付（微信、支付宝）\n2. 信用卡\n3. 货到付款（部分地区）"
        elif "退换货" in user_input:
            text = "退换货政策：\n1. 7天无理由退货\n2. 15天质量问题换货\n3. 需保持商品完好和包装完整"
        elif "会员" in user_input:
            text = "会员体系：\n1. 普通会员：注册即可\n2. 银卡会员：累计消费满 1000 元\n3. 金卡会员：累计消费满 5000 元\n享受积分、折扣等特权"
        else:
            text = "我是电商智能客服，可以帮您：\n1. 查询订单状态和物流信息\n2. 查询商品库存和价格\n3. 处理售后服务（退款、换货）\n4. 查询用户信息（积分、会员等级）\n请问您需要什么帮助？"

        return {
            "text": text,
            "sql": None,
            "data": [],
            "metadata": {"success": True, "type": "general_qa"}
        }

    def _handle_error(self, error: Exception, user_input: str) -> Dict:
        """
        错误处理

        返回用户友好的错误信息
        """
        error_msg = str(error)
        self.logger.error(f"处理错误: {error_msg}")

        return {
            "text": "抱歉，系统遇到了一些问题，请稍后再试。",
            "intent": "error",
            "sql": None,
            "data": [],
            "metadata": {
                "success": False,
                "error": error_msg
            }
        }

    def reset_conversation(self):
        """重置对话"""
        self.memory_manager.clear()
        self.logger.info("对话已重置")

    def get_conversation_stats(self) -> Dict:
        """获取对话统计信息"""
        return self.memory_manager.get_statistics()

    def export_conversation(self) -> Dict:
        """导出对话历史"""
        return self.memory_manager.export_history()


if __name__ == "__main__":
    # 测试对话路由器
    print("\n" + "=" * 60)
    print("对话路由器测试")
    print("=" * 60 + "\n")

    # 检查配置
    is_valid, error_msg = config.validate()
    if not is_valid:
        print(f"❌ 配置错误: {error_msg}")
        exit(1)

    orchestrator = ConversationOrchestrator()

    # 测试对话
    test_inputs = [
        "你好，我想查询订单",
        "我最近一周的订单有哪些？",
        "iPhone 15 还有货吗？",
        "我的会员等级是什么？",
        "配送时效是多久？",
        "我想退款"
    ]

    for i, user_input in enumerate(test_inputs, 1):
        print(f"\n{'=' * 60}")
        print(f"对话 {i}")
        print(f"{'=' * 60}")
        print(f"用户: {user_input}")

        result = orchestrator.process(user_input)

        print(f"\n助手: {result['text']}")
        print(f"\n意图: {result.get('intent')}")
        print(f"置信度: {result.get('confidence')}")

        if result.get('sql'):
            print(f"SQL: {result['sql']}")

        print(f"元数据: {result.get('metadata')}")

    # 显示统计
    print(f"\n{'=' * 60}")
    print("对话统计")
    print(f"{'=' * 60}")
    stats = orchestrator.get_conversation_stats()
    for key, value in stats.items():
        print(f"{key}: {value}")

    print("\n✅ 测试完成")
