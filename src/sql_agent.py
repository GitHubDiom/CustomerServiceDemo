#!/usr/bin/env python3
"""
SQL Agent - 自然语言转 SQL 查询
功能：
1. 使用 LangChain SQL Agent 将自然语言转换为 SQL
2. SQL 安全验证
3. 查询执行与错误处理
4. 结果格式化
"""

import time
import re
from typing import Dict, List, Optional
from pathlib import Path

from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain.agents import create_sql_agent, AgentType
from langchain_anthropic import ChatAnthropic

from .utils import config, LoggerMixin


class SecurityError(Exception):
    """SQL 安全错误"""
    pass


class SQLAgent(LoggerMixin):
    """
    SQL Agent - 结构化数据查询

    使用 LangChain SQL Agent 实现自然语言到 SQL 的转换
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        初始化 SQL Agent

        参数:
            db_path: 数据库路径（默认使用配置中的路径）
        """
        # 数据库路径
        if db_path is None:
            db_path = config.get_absolute_db_path()
        else:
            db_path = Path(db_path)

        self.logger.info(f"初始化 SQL Agent, 数据库: {db_path}")

        # 初始化数据库连接（只读模式）
        self.db = SQLDatabase.from_uri(
            f"sqlite:///{db_path}",
            include_tables=["orders", "products", "users", "after_sales"],
            sample_rows_in_table_info=3
        )

        # 初始化 LLM
        self.llm = ChatAnthropic(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
            api_key=config.ANTHROPIC_API_KEY
        )

        # 创建 SQL Toolkit
        self.toolkit = SQLDatabaseToolkit(db=self.db, llm=self.llm)

        # 自定义 System Prompt（简化并强调使用工具）
        system_prompt = """You are an e-commerce database assistant. You MUST query the database to answer questions.

CRITICAL PERFORMANCE RULE:
- ALL schema information is provided below - DO NOT waste time calling sql_db_list_tables or sql_db_schema
- DIRECTLY write SQL and call sql_db_query to execute it
- ONLY use schema exploration tools if the query fails or you need additional information

Database: SQLite 3.x

Database tables and columns:
- products: product_id, name, category, price, stock, brand, rating, description
- orders: order_id, user_id, order_date, status, total_amount, products, shipping_address, tracking_number
- users: user_id, username, email, phone, member_level, points, register_date, total_orders, total_spent
- after_sales: ticket_id, order_id, user_id, type, reason, status, created_at, resolved_at

Product categories (CRITICAL - Use exact values):
- '手机数码': Smartphones and digital products (手机, iPhone, 平板, 耳机, 充电器)
- '电脑办公': Computers and office equipment (电脑, 笔记本, 键盘, 鼠标, 显示器)
- '家用电器': Home appliances (冰箱, 空调, 洗衣机, 电视, 空气净化器)
- '服饰': Clothing (T恤, 衬衫, 卫衣, 羽绒服)
- '食品': Food (零食, 坚果, 薯片)

Order status values:
- '待付款', '待发货', '已发货', '已完成', '已取消'

After-sales type values:
- '退款', '换货', '投诉'

After-sales status values:
- '待审核', '已通过', '已拒绝', '处理中', '已完成'

Member levels:
- '普通会员', '银卡会员', '金卡会员'

CRITICAL RULES:
1. ALWAYS use sql_db_query tool to query the database
2. This is SQLite - use SQLite date functions: date('now'), date('now', '-7 days'), datetime()
3. For product categories, MUST use EXACT values: '手机数码', '电脑办公', '家用电器', '服饰', '食品'
4. For product names, use: WHERE name LIKE '%keyword%'
5. When user asks about "手机" or "iPhone", use: WHERE category = '手机数码'
6. Always add: LIMIT 5 (unless user specifies otherwise)
7. Default user_id is 'USER000'
8. Only SELECT queries allowed
9. Your Final Answer MUST be in Chinese (中文)
10. Your Final Answer MUST include ALL detailed information, NOT just a summary
11. NEVER say "详细信息如上" or "as shown above" - include all details in Final Answer
12. If you get a syntax error, fix the SQL and execute again with sql_db_query

Example 1 - Category query:
Question: "手机有什么库存"
Action: sql_db_query
Action Input: SELECT product_id, name, brand, stock, price FROM products WHERE category = '手机数码' AND stock > 0 ORDER BY stock DESC LIMIT 5
Observation: [('P125', 'OPPO AirPods 937', 'OPPO', 500, 7369.37), ('P033', 'Samsung AirPods 228', 'Samsung', 487, 8206.47)]
Thought: I found phones in stock. I must write ALL details in Final Answer.
Final Answer: 为您找到以下手机数码产品有货：

1. OPPO AirPods 937
   品牌：OPPO
   库存：500 件
   价格：7369.37 元

2. Samsung AirPods 228
   品牌：Samsung
   库存：487 件
   价格：8206.47 元

这些商品库存充足，可以立即下单购买。

Example 2 - Order query with details:
Question: "我的订单有哪些未完成的"
Action: sql_db_query
Action Input: SELECT order_id, status, order_date, total_amount, products FROM orders WHERE user_id = 'USER000' AND status != '已完成' ORDER BY order_date DESC LIMIT 5
Observation: [('ORDER001', '待发货', '2025-12-25', 1299.00, 'product data'), ('ORDER002', '已发货', '2025-12-20', 2999.00, 'product data')]
Thought: I found 2 incomplete orders. I must include ALL details in Final Answer.
Final Answer: 为您找到 2 个未完成的订单：

1. 订单号：ORDER001
   状态：待发货
   下单时间：2025-12-25
   总金额：¥1,299.00
   商品：iPhone 15 × 1

2. 订单号：ORDER002
   状态：已发货
   下单时间：2025-12-20
   总金额：¥2,999.00
   商品：iPad Pro × 1

其中 1 个订单待发货，1 个订单已发货但未完成。

IMPORTANT Notes:
- SQLite date functions: date('now'), date('now', '-7 days'), date('now', '-1 month'), date('now', '-1 year')
- Product category: MUST use '手机数码' NOT '手机'
- Always include ORDER BY for consistent results"""

        # Suffix 强制 Agent 直接执行查询,跳过探索步骤
        suffix = """Begin!

Question: {input}
Thought: All database schema is already provided above. I will directly construct and execute the SQL query using sql_db_query tool.
{agent_scratchpad}

CRITICAL PERFORMANCE RULES:
- My FIRST action MUST be sql_db_query (not list_tables or schema)
- Schema info is ALREADY in the system prompt - NO exploration needed
- If query fails, THEN I can use schema tools to debug
- Final Answer MUST be detailed Chinese (中文) with ALL data from query results"""

        # 创建 SQL Agent（使用 prefix 和 suffix 参数）
        self.agent = create_sql_agent(
            llm=self.llm,
            toolkit=self.toolkit,
            agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            verbose=config.SQL_AGENT_VERBOSE,
            handle_parsing_errors=True,
            max_iterations=config.SQL_AGENT_MAX_ITERATIONS,
            prefix=system_prompt,
            suffix=suffix,
            agent_executor_kwargs={
                "return_intermediate_steps": True
            }
        )

        self.logger.info("SQL Agent 初始化完成")

    def query(self, user_input: str, intent: str = None, entities: Dict = None) -> Dict:
        """
        执行自然语言查询

        参数:
            user_input: 用户输入
            intent: 意图类型（可选）
            entities: 实体信息（可选）

        返回:
            {
                "text": "自然语言回复",
                "sql": "生成的 SQL 语句",
                "data": [...],  # 原始查询结果
                "metadata": {
                    "execution_time": 0.5,
                    "rows_returned": 3
                }
            }
        """
        self.logger.info(f"开始 SQL 查询: {user_input[:50]}...")
        start_time = time.time()

        try:
            # 构建增强的查询
            enhanced_query = self._enhance_query(user_input, intent, entities)
            self.logger.debug(f"增强后的查询: {enhanced_query}")

            # 执行 Agent
            result = self.agent.invoke({"input": enhanced_query})

            # 解析结果
            response = self._parse_result(result)

            # 添加元数据
            execution_time = time.time() - start_time
            response["metadata"] = {
                "execution_time": round(execution_time, 2),
                "rows_returned": len(response.get("data", [])),
                "success": True
            }

            self.logger.info(f"查询成功, 耗时: {execution_time:.2f}s, 返回 {len(response.get('data', []))} 行")

            return response

        except Exception as e:
            self.logger.error(f"查询失败: {e}", exc_info=True)
            return self._handle_error(e, user_input)

    def _enhance_query(self, user_input: str, intent: str, entities: Dict) -> str:
        """
        增强查询：加入意图和实体信息，并强制要求查询数据库

        例如：
        原始: "iPhone 15 还有货吗？"
        增强: "Query database for: iPhone 15 还有货吗？\nProduct name: iPhone 15\nYou MUST use sql_db_query tool."
        """
        parts = [f"Query database for: {user_input}"]

        # 添加实体信息（英文）
        if entities:
            if entities.get("product_name"):
                parts.append(f"Product name: {entities['product_name']}")
            if entities.get("order_id"):
                parts.append(f"Order ID: {entities['order_id']}")
            if entities.get("time_range"):
                parts.append(f"Time range: {entities['time_range']}")
            if entities.get("category"):
                parts.append(f"Category: {entities['category']}")

        # 强制要求使用数据库查询工具
        parts.append("You MUST use sql_db_query tool to query the database.")
        parts.append(f"Default user_id: {config.DEFAULT_USER_ID}")

        return "\n".join(parts)

    def _parse_result(self, result: Dict) -> Dict:
        """
        解析 Agent 执行结果

        从 intermediate_steps 中提取 SQL 和数据
        """
        output_text = result.get("output", "")
        intermediate_steps = result.get("intermediate_steps", [])

        # 调试日志：查看 Agent 返回的原始 output
        self.logger.debug(f"Agent output (前100字符): {output_text[:100] if output_text else 'None'}")
        self.logger.debug(f"Agent output 长度: {len(output_text) if output_text else 0}")

        # 提取 SQL 语句和查询结果
        sql_statement = None
        query_result = None

        # 反向遍历，获取最后一次 sql_db_query 调用
        for step in reversed(intermediate_steps):
            action, observation = step
            tool_name = action.tool

            # 找到 sql_db_query 工具的调用
            if tool_name == "sql_db_query" and sql_statement is None:
                sql_statement = action.tool_input
                query_result = observation
                break

        # 解析查询结果
        data = self._parse_query_result(query_result) if query_result else []

        # 检查是否需要增强输出（如果返回的是英文或中文比例太低）
        needs_fallback = False

        if output_text:
            # 统计中文字符数量
            chinese_char_count = sum(1 for char in output_text if '\u4e00' <= char <= '\u9fff')
            total_chars = len(output_text.replace(' ', '').replace('\n', ''))
            chinese_ratio = chinese_char_count / total_chars if total_chars > 0 else 0

            # 判断是否主要是中文（中文字符占比 > 30%）
            is_mainly_chinese = chinese_ratio > 0.3

            # 检查是否包含不允许的引用词汇
            forbidden_phrases = ['以上', '如上', '上述', 'as shown above', 'above information', '详细信息如上']
            has_forbidden_phrase = any(phrase in output_text for phrase in forbidden_phrases)

            # 检查输出是否太短（少于50个字符认为太简略）
            is_too_short = len(output_text.strip()) < 50

            # 需要后备的条件：不是中文、包含禁用词汇、或太简短
            needs_fallback = not is_mainly_chinese or has_forbidden_phrase or is_too_short
        else:
            needs_fallback = True

        # 如果需要后备机制，使用 LLM 生成详细的中文摘要
        if needs_fallback:
            self.logger.warning(f"检测到 Final Answer 不符合要求，触发后备机制。原始输出: {output_text[:100] if output_text else 'None'}")
            if query_result and query_result != "[]":
                # 使用 LLM 生成中文摘要
                output_text = self._generate_chinese_summary(query_result, sql_statement)
                self.logger.info(f"后备机制生成的摘要 (前100字符): {output_text[:100]}")
            elif data:
                output_text = f"查询成功，找到 {len(data)} 条记录。"
            else:
                output_text = "查询完成，但没有找到符合条件的记录。"

        return {
            "text": output_text,
            "sql": sql_statement,
            "data": data
        }

    def _generate_chinese_summary(self, query_result: str, sql: str) -> str:
        """
        使用 LLM 生成查询结果的中文摘要
        """
        try:
            prompt = f"""请将以下数据库查询结果转换为详细、友好的中文回复给用户。

SQL 查询：
{sql}

查询结果：
{query_result}

CRITICAL要求：
1. 必须使用清晰、友好的中文
2. 必须列出**每一条记录**的**所有字段**，不能省略任何信息
3. 对于订单查询，必须包含：订单号、日期、状态、金额、商品、物流单号等所有字段
4. 对于商品查询，必须包含：商品名、品牌、库存、价格、评分等所有字段
5. 使用编号列表格式（1. 2. 3.）清晰展示每条记录
6. 每个字段单独一行，格式为"字段名：值"
7. 禁止使用"等"、"..."等省略符号
8. 禁止只写总结性描述，必须写出具体数据

示例格式（订单）：
为您找到 X 个订单：

1. 订单号：ORDER001
   下单时间：2025-12-25
   订单状态：待发货
   总金额：¥1,299.00
   商品：iPhone 15 × 1
   收货地址：北京市朝阳区xxx
   物流单号：暂无

2. 订单号：ORDER002
   ...（同样详细）

请直接输出详细的中文回复，不要有其他解释："""

            response = self.llm.invoke(prompt)
            summary = response.content.strip()

            self.logger.debug(f"生成的中文摘要: {summary[:100]}...")
            return summary

        except Exception as e:
            self.logger.warning(f"生成中文摘要失败: {e}")
            return f"查询成功，找到相关数据。\n\n原始结果：\n{query_result[:500]}"

    def _parse_query_result(self, query_result: str) -> List[Dict]:
        """
        解析查询结果字符串为结构化数据

        输入示例: "[(1, 'value1'), (2, 'value2')]"
        """
        if not query_result or query_result == "[]":
            return []

        try:
            # 简单解析（实际情况可能需要更复杂的解析）
            # 这里返回原始字符串，由前端处理
            return [{"raw": query_result}]
        except Exception as e:
            self.logger.warning(f"解析查询结果失败: {e}")
            return []

    def _handle_error(self, error: Exception, user_input: str) -> Dict:
        """
        错误处理

        返回用户友好的错误信息
        """
        error_msg = str(error)

        # 根据错误类型返回不同的提示
        if "no such table" in error_msg.lower():
            friendly_msg = "抱歉，该数据不在系统中。"
        elif "timeout" in error_msg.lower():
            friendly_msg = "查询超时，请简化您的问题。"
        elif "syntax error" in error_msg.lower():
            friendly_msg = "抱歉，我无法理解您的问题，请换个方式描述。"
        else:
            friendly_msg = "抱歉，查询失败，请稍后再试。"

        return {
            "text": friendly_msg,
            "sql": None,
            "data": [],
            "metadata": {
                "success": False,
                "error": error_msg
            }
        }

    def _validate_sql(self, sql: str) -> bool:
        """
        SQL 安全验证

        检查项：
        1. 只允许 SELECT
        2. 禁止 DROP, DELETE, UPDATE, INSERT
        3. 禁止多语句执行
        """
        sql_upper = sql.upper().strip()

        # 白名单检查
        if not sql_upper.startswith("SELECT"):
            raise SecurityError("只允许 SELECT 查询")

        # 黑名单检查
        forbidden_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "EXEC"]
        for keyword in forbidden_keywords:
            if keyword in sql_upper:
                raise SecurityError(f"禁止使用 {keyword} 操作")

        # 多语句检查
        if sql.count(";") > 1:
            raise SecurityError("禁止执行多条 SQL 语句")

        return True


if __name__ == "__main__":
    # 测试 SQL Agent
    print("\n" + "=" * 60)
    print("SQL Agent 测试")
    print("=" * 60 + "\n")

    # 检查配置
    is_valid, error_msg = config.validate()
    if not is_valid:
        print(f"❌ 配置错误: {error_msg}")
        exit(1)

    agent = SQLAgent()

    # 测试用例
    test_cases = [
        {
            "input": "我最近一周的订单有哪些？",
            "intent": "order_query",
            "entities": {"time_range": "last_week"}
        },
        {
            "input": "iPhone 15 还有多少库存？",
            "intent": "product_query",
            "entities": {"product_name": "iPhone 15"}
        },
        {
            "input": "我的会员等级是什么？",
            "intent": "user_info",
            "entities": {"info_type": "会员等级"}
        }
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test_case['input']}")
        print(f"意图: {test_case['intent']}")
        print(f"实体: {test_case['entities']}")

        result = agent.query(
            test_case["input"],
            intent=test_case["intent"],
            entities=test_case["entities"]
        )

        print(f"\n回复: {result['text']}")
        print(f"SQL: {result['sql']}")
        print(f"元数据: {result['metadata']}")
        print("-" * 60)

    print("\n✅ 测试完成")
