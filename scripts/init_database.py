#!/usr/bin/env python3
"""
数据库初始化脚本
功能：
1. 创建 SQLite 数据库文件
2. 执行 schema.sql 创建表结构
3. 验证表创建成功
"""

import sqlite3
import os
from pathlib import Path

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent
DB_PATH = ROOT_DIR / "data" / "ecommerce.db"
SCHEMA_PATH = ROOT_DIR / "scripts" / "schema.sql"


def init_database():
    """初始化数据库"""
    print("=" * 60)
    print("电商智能客服数据库初始化")
    print("=" * 60)

    # 1. 确保 data 目录存在
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 2. 删除旧数据库（如果存在）
    if DB_PATH.exists():
        print(f"\n⚠️  检测到已存在的数据库: {DB_PATH}")
        response = input("是否删除并重新创建？(y/n): ")
        if response.lower() == 'y':
            os.remove(DB_PATH)
            print("✅ 已删除旧数据库")
        else:
            print("❌ 取消操作")
            return

    # 3. 创建数据库连接
    print(f"\n📦 创建数据库: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 4. 读取并执行 schema.sql
    print(f"📄 读取 Schema: {SCHEMA_PATH}")
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        schema_sql = f.read()

    print("🔧 执行 Schema...")
    cursor.executescript(schema_sql)
    conn.commit()

    # 5. 验证表创建成功
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table'
        ORDER BY name
    """)
    tables = cursor.fetchall()

    print("\n✅ 数据库初始化完成！")
    print("\n📊 已创建的表：")
    for table in tables:
        print(f"   - {table[0]}")

        # 统计每个表的列数
        cursor.execute(f"PRAGMA table_info({table[0]})")
        columns = cursor.fetchall()
        print(f"     (包含 {len(columns)} 个字段)")

    # 6. 显示索引信息
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='index'
        ORDER BY name
    """)
    indexes = cursor.fetchall()

    print("\n🔍 已创建的索引：")
    for index in indexes:
        if not index[0].startswith('sqlite_'):  # 排除系统索引
            print(f"   - {index[0]}")

    # 7. 显示触发器信息
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='trigger'
        ORDER BY name
    """)
    triggers = cursor.fetchall()

    print("\n⚡ 已创建的触发器：")
    for trigger in triggers:
        print(f"   - {trigger[0]}")

    conn.close()

    print("\n" + "=" * 60)
    print("🎉 数据库初始化成功！")
    print(f"📍 数据库位置: {DB_PATH.absolute()}")
    print("=" * 60)
    print("\n下一步：运行 python scripts/generate_mock_data.py 生成测试数据")


if __name__ == "__main__":
    try:
        init_database()
    except Exception as e:
        print(f"\n❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
