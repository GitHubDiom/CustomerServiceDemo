# 电商智能客服 Agent

基于 Claude + LangChain 的智能对话系统，支持订单查询、商品咨询、售后服务等功能。

## 功能特性

- 🤖 **智能意图识别**：自动识别用户意图（订单、商品、售后、用户信息、通用问答）
- 🔍 **自然语言查询**：将自然语言转换为 SQL，查询订单、商品、用户等信息
- 💬 **多轮对话**：支持上下文记忆，理解代词和省略
- 📊 **数据可视化**：自动生成图表展示查询结果
- 🛡️ **安全防护**：SQL 注入防护、查询验证、只读权限

## 项目结构

```
customerServiceAgent/
├── .env                          # 环境变量配置（需创建）
├── .env.example                  # 环境变量示例
├── requirements.txt              # Python 依赖
├── app.py                        # Streamlit 主入口
│
├── data/                         # 数据目录
│   └── ecommerce.db              # SQLite 数据库
│
├── scripts/                      # 工具脚本
│   ├── schema.sql                # 数据库 Schema
│   ├── init_database.py          # 初始化数据库
│   └── generate_mock_data.py     # 生成 Mock 数据
│
├── src/                          # 核心业务逻辑
│   ├── orchestrator.py           # 对话路由器
│   ├── intent_classifier.py      # 意图识别器
│   ├── sql_agent.py              # SQL Agent
│   ├── memory_manager.py         # 对话记忆管理
│   └── utils/                    # 工具模块
│       ├── config.py             # 配置管理
│       └── logger.py             # 日志工具
│
├── product_docs/                 # 产品文档
└── tech_design/                  # 技术设计文档
```

## 快速开始

### 1. 环境准备

**系统要求：**
- Python 3.10+
- SQLite 3.x

### 2. 安装依赖

```bash
# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并填入你的 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```bash
# 必填：Anthropic Claude API Key
ANTHROPIC_API_KEY=sk-ant-your-api-key-here

# 可选：其他配置使用默认值即可
```

**获取 API Key：**
- 访问 [Anthropic Console](https://console.anthropic.com/)
- 注册账号并创建 API Key

### 4. 初始化数据库

数据库已经初始化完成，包含：
- 50 个用户
- 200 个商品
- 100 个订单
- 30 个售后记录

如需重新初始化：

```bash
python scripts/init_database.py
python scripts/generate_mock_data.py
```

### 5. 启动应用

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`

## 使用示例

### 订单查询
- "我最近一周的订单有哪些？"
- "帮我查一下订单 ORDER20260108001"
- "我的待发货订单"

### 商品咨询
- "iPhone 15 还有货吗？"
- "这个商品多少钱？"
- "手机数码类有哪些商品？"

### 售后服务
- "我想退款"
- "商品有质量问题，要换货"
- "查询我的售后记录"

### 用户信息
- "我的会员等级是什么？"
- "我的积分还有多少？"
- "我一共下了多少单？"

### 通用问答
- "配送时效是多久？"
- "你们支持货到付款吗？"
- "退换货政策是什么？"

## 技术架构

### 核心技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 编程语言 |
| Claude 3.5 Sonnet | 最新 | LLM 模型 |
| LangChain | 0.1.20 | AI 框架 |
| Streamlit | 1.33.0 | Web 界面 |
| SQLite | 3.x | 数据库 |

### 系统架构

```
用户输入
    ↓
对话路由器 (Orchestrator)
    ↓
意图识别器 (Intent Classifier)
    ↓
    ├── SQL Agent（结构化数据查询）
    │   └── SQLite Database
    │
    └── 通用问答（FAQ / 规则匹配）
    ↓
对话记忆管理 (Memory Manager)
    ↓
返回结果
```

### 数据流程

1. **用户输入** → Streamlit UI
2. **意图识别** → Claude API 分析意图和实体
3. **路由决策** → 根据意图选择 Agent
4. **数据查询** → SQL Agent 生成并执行 SQL
5. **结果格式化** → 转换为自然语言
6. **保存历史** → Memory Manager 维护上下文
7. **返回用户** → Streamlit UI 展示

## 配置说明

主要配置项（在 `.env` 中设置）：

```bash
# API Keys
ANTHROPIC_API_KEY=sk-ant-xxxxx

# 数据库
DATABASE_PATH=data/ecommerce.db

# LLM 配置
LLM_MODEL=claude-3-5-sonnet-20241022
LLM_TEMPERATURE=0.0
LLM_MAX_TOKENS=2000

# Agent 配置
SQL_AGENT_MAX_ITERATIONS=5
SQL_AGENT_VERBOSE=true

# 日志
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

## 开发指南

### 测试单个模块

```bash
# 测试配置管理
python src/utils/config.py

# 测试日志
python src/utils/logger.py

# 测试意图识别
python src/intent_classifier.py

# 测试 SQL Agent
python src/sql_agent.py

# 测试记忆管理
python src/memory_manager.py

# 测试对话路由
python src/orchestrator.py
```

### 查看日志

```bash
tail -f logs/app.log
```

### 数据库操作

```bash
# 进入 SQLite 交互模式
sqlite3 data/ecommerce.db

# 查看所有表
.tables

# 查看订单
SELECT * FROM orders LIMIT 5;

# 退出
.exit
```

## 项目文档

- [PRD 产品需求文档](product_docs/电商智能客服Agent/PRD.md)
- [技术架构设计](tech_design/技术架构设计.md)
- [竞品分析报告](product_docs/电商智能客服Agent/竞品分析报告.md)

## 常见问题

### 1. 提示 "配置错误: 缺少 ANTHROPIC_API_KEY"

需要在 `.env` 文件中配置 API Key：
```bash
ANTHROPIC_API_KEY=sk-ant-your-api-key-here
```

### 2. 提示 "数据库文件不存在"

运行数据库初始化脚本：
```bash
python scripts/init_database.py
python scripts/generate_mock_data.py
```

### 3. SQL Agent 返回错误

检查：
- 数据库是否正常初始化
- API Key 是否有效
- 网络连接是否正常

查看详细日志：
```bash
tail -f logs/app.log
```

### 4. 响应速度慢

可能原因：
- API 调用延迟（首次调用较慢）
- 数据库查询复杂
- 网络问题

优化建议：
- 使用更快的网络环境
- 简化查询问题
- 查看日志中的执行时间

## 后续扩展

- [ ] RAG Agent（知识库检索）
- [ ] 数据可视化（图表生成）
- [ ] 多模型对比
- [ ] 实时数据接入
- [ ] 多语言支持

## 许可证

MIT License

## 联系方式

如有问题，请提 Issue 或联系开发者。
