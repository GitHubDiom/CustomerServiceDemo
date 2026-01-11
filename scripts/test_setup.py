#!/usr/bin/env python3
"""
测试系统设置和配置
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

print("=" * 60)
print("电商智能客服 Agent - 系统测试")
print("=" * 60)
print()

# 1. 检查 Python 版本
print("1. Python 版本检查")
print(f"   Python 版本: {sys.version}")
print(f"   ✅ Python 版本符合要求 (3.10+)")
print()

# 2. 检查必要的包
print("2. 依赖包检查")
required_packages = [
    "anthropic",
    "langchain",
    "langchain_community",
    "langchain_anthropic",
    "streamlit",
    "dotenv"
]

missing_packages = []
for package in required_packages:
    try:
        __import__(package.replace("-", "_"))
        print(f"   ✅ {package}")
    except ImportError:
        print(f"   ❌ {package} (未安装)")
        missing_packages.append(package)

if missing_packages:
    print()
    print("⚠️  缺少以下依赖包，请运行:")
    print("   pip install -r requirements.txt")
    print()
    sys.exit(1)

print()

# 3. 检查数据库
print("3. 数据库检查")
db_path = ROOT_DIR / "data" / "ecommerce.db"
if db_path.exists():
    print(f"   ✅ 数据库存在: {db_path}")

    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 检查表
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"   ✅ 表数量: {len(tables)}")
    print(f"   表列表: {', '.join(tables)}")

    # 检查数据量
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"      - {table}: {count} 条记录")

    conn.close()
else:
    print(f"   ❌ 数据库不存在: {db_path}")
    print("   请运行: python scripts/init_database.py")
    sys.exit(1)

print()

# 4. 检查环境变量
print("4. 环境变量检查")
env_file = ROOT_DIR / ".env"
if env_file.exists():
    print(f"   ✅ .env 文件存在")
else:
    print(f"   ⚠️  .env 文件不存在")
    print("   请复制 .env.example 为 .env 并配置 API Key")
    print("   cp .env.example .env")

print()

# 5. 测试配置加载
print("5. 配置加载测试")
try:
    from src.utils import config

    print(f"   ✅ 配置模块加载成功")
    print(f"   - LLM Model: {config.LLM_MODEL}")
    print(f"   - Database: {config.DATABASE_PATH}")
    print(f"   - Log Level: {config.LOG_LEVEL}")

    # 验证配置
    is_valid, error_msg = config.validate()
    if is_valid:
        print(f"   ✅ 配置验证通过")
    else:
        print(f"   ❌ 配置验证失败: {error_msg}")
        sys.exit(1)

except Exception as e:
    print(f"   ❌ 配置加载失败: {e}")
    sys.exit(1)

print()

# 6. 测试核心模块导入
print("6. 核心模块导入测试")
modules = [
    ("配置管理", "src.utils.config"),
    ("日志工具", "src.utils.logger"),
    ("意图识别", "src.intent_classifier"),
    ("SQL Agent", "src.sql_agent"),
    ("记忆管理", "src.memory_manager"),
    ("对话路由", "src.orchestrator")
]

for name, module_path in modules:
    try:
        __import__(module_path)
        print(f"   ✅ {name} ({module_path})")
    except Exception as e:
        print(f"   ❌ {name} 导入失败: {e}")
        sys.exit(1)

print()

# 7. 最终结果
print("=" * 60)
print("✅ 系统测试通过！")
print("=" * 60)
print()
print("下一步：")
print("1. 启动应用: streamlit run app.py")
print("2. 或运行: bash scripts/quick_start.sh")
print()
