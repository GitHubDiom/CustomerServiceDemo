#!/usr/bin/env python3
"""
意图识别器
功能：
1. 识别用户意图（5 种分类）
2. 抽取实体信息
3. 基于 Claude API 的 Few-shot 分类
"""

import json
from typing import Dict, List, Optional
from anthropic import Anthropic

from .utils import config, LoggerMixin


class IntentClassifier(LoggerMixin):
    """
    意图识别器

    支持的意图类型：
    - order_query: 订单查询
    - product_query: 商品咨询
    - after_sales: 售后服务
    - user_info: 用户信息
    - general_qa: 通用问答
    """

    INTENTS = [
        "order_query",      # 订单查询
        "product_query",    # 商品咨询
        "after_sales",      # 售后服务
        "user_info",        # 用户信息
        "general_qa"        # 通用问答
    ]

    def __init__(self):
        """初始化意图识别器"""
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.logger.info("意图识别器初始化完成")

    def classify(self, user_input: str, history: Optional[List] = None) -> Dict:
        """
        意图分类 + 实体抽取

        参数:
            user_input: 用户输入
            history: 对话历史（用于上下文理解）

        返回:
            {
                "intent": "order_query",
                "confidence": 0.95,
                "entities": {
                    "order_id": "ORDER20260108001",
                    "time_range": "last_week",
                    "product_name": None
                }
            }
        """
        self.logger.info(f"开始意图识别: {user_input[:50]}...")

        try:
            # 构建 Prompt
            prompt = self._build_prompt(user_input, history)

            # 调用 Claude API
            response = self.client.messages.create(
                model=config.LLM_MODEL,
                max_tokens=500,
                temperature=0.0,  # 确定性输出
                messages=[{"role": "user", "content": prompt}]
            )

            # 解析 JSON 输出
            result_text = response.content[0].text.strip()

            # 尝试提取 JSON（可能包含额外文字）
            if "```json" in result_text:
                # 提取 JSON 代码块
                json_start = result_text.find("```json") + 7
                json_end = result_text.find("```", json_start)
                result_text = result_text[json_start:json_end].strip()
            elif "```" in result_text:
                # 提取普通代码块
                json_start = result_text.find("```") + 3
                json_end = result_text.find("```", json_start)
                result_text = result_text[json_start:json_end].strip()

            # 解析 JSON
            result = json.loads(result_text)

            self.logger.info(f"意图识别结果: intent={result['intent']}, confidence={result['confidence']}")
            self.logger.debug(f"实体抽取: {result['entities']}")

            return result

        except json.JSONDecodeError as e:
            self.logger.error(f"JSON 解析失败: {e}, 原始输出: {result_text}")
            # 返回默认结果
            return {
                "intent": "general_qa",
                "confidence": 0.5,
                "entities": {}
            }

        except Exception as e:
            self.logger.error(f"意图识别失败: {e}", exc_info=True)
            # 返回默认结果
            return {
                "intent": "general_qa",
                "confidence": 0.5,
                "entities": {}
            }

    def _build_prompt(self, user_input: str, history: Optional[List] = None) -> str:
        """
        构建意图识别 Prompt

        使用 Few-shot 学习 + 结构化输出
        """
        history_str = self._format_history(history) if history else "无"

        prompt = f"""你是一个电商客服意图识别系统。分析用户问题，返回 JSON 格式。

可能的意图类型：
1. order_query: 订单查询（订单状态、物流信息、历史订单）
2. product_query: 商品咨询（库存、价格、商品详情）
3. after_sales: 售后服务（退款、换货、投诉）
4. user_info: 用户信息（积分、会员等级、优惠券）
5. general_qa: 通用问答（政策、流程、FAQ）

Few-shot 示例：

输入: "我的订单什么时候发货？"
输出: {{"intent": "order_query", "confidence": 0.98, "entities": {{"order_id": null, "time_range": null}}}}

输入: "我上周买了什么？"
输出: {{"intent": "order_query", "confidence": 0.97, "entities": {{"order_id": null, "time_range": "last_week"}}}}

输入: "iPhone 15 还有货吗？"
输出: {{"intent": "product_query", "confidence": 0.97, "entities": {{"product_name": "iPhone 15", "category": null}}}}

输入: "这个商品多少钱？"
输出: {{"intent": "product_query", "confidence": 0.95, "entities": {{"product_name": null, "info_type": "price"}}}}

输入: "我想退款"
输出: {{"intent": "after_sales", "confidence": 0.99, "entities": {{"type": "退款", "order_id": null}}}}

输入: "商品有质量问题，要换货"
输出: {{"intent": "after_sales", "confidence": 0.98, "entities": {{"type": "换货", "reason": "质量问题"}}}}

输入: "我的积分还有多少？"
输出: {{"intent": "user_info", "confidence": 0.96, "entities": {{"info_type": "积分"}}}}

输入: "我是什么会员等级？"
输出: {{"intent": "user_info", "confidence": 0.97, "entities": {{"info_type": "会员等级"}}}}

输入: "配送时效是多久？"
输出: {{"intent": "general_qa", "confidence": 0.95, "entities": {{"topic": "配送时效"}}}}

输入: "你们支持货到付款吗？"
输出: {{"intent": "general_qa", "confidence": 0.94, "entities": {{"topic": "付款方式"}}}}

---

对话历史（用于上下文理解）：
{history_str}

当前用户问题: "{user_input}"

请分析意图并以 JSON 格式输出，只输出 JSON，不要有其他文字。
JSON 格式要求：
{{
    "intent": "意图类型（必须是上述5种之一）",
    "confidence": 置信度（0-1之间的浮点数）,
    "entities": {{实体字典，可为空}}
}}
"""

        return prompt

    def _format_history(self, history: List) -> str:
        """格式化对话历史"""
        if not history or len(history) == 0:
            return "无"

        lines = []
        for turn in history[-5:]:  # 只取最近 5 轮
            role = turn.get("role", "user")
            content = turn.get("content", "")
            lines.append(f"{role}: {content}")

        return "\n".join(lines)


if __name__ == "__main__":
    # 测试意图识别器
    print("\n" + "=" * 60)
    print("意图识别器测试")
    print("=" * 60 + "\n")

    # 检查配置
    is_valid, error_msg = config.validate()
    if not is_valid:
        print(f"❌ 配置错误: {error_msg}")
        exit(1)

    classifier = IntentClassifier()

    # 测试用例
    test_cases = [
        "我的订单什么时候发货？",
        "我上周买了什么？",
        "iPhone 15 还有货吗？",
        "我想退款",
        "我的积分还有多少？",
        "配送时效是多久？",
        "帮我查一下订单 ORDER20260108001",
        "最近有什么优惠活动吗？"
    ]

    for i, test_input in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test_input}")
        result = classifier.classify(test_input)
        print(f"结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        print("-" * 60)

    print("\n✅ 测试完成")
