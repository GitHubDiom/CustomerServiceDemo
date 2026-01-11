#!/usr/bin/env python3
"""
配置管理模块
功能：
1. 从环境变量加载配置
2. 提供全局配置单例
3. 配置验证
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# 加载 .env 文件
ROOT_DIR = Path(__file__).parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


class Config:
    """配置类"""

    # ============================================
    # API Keys（必填）
    # ============================================
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # ============================================
    # 数据库配置
    # ============================================
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/ecommerce.db")

    # ============================================
    # LLM 配置
    # ============================================
    LLM_MODEL: str = os.getenv("LLM_MODEL", "claude-3-5-sonnet-20241022")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "2000"))

    # ============================================
    # Agent 配置
    # ============================================
    SQL_AGENT_MAX_ITERATIONS: int = int(os.getenv("SQL_AGENT_MAX_ITERATIONS", "5"))
    SQL_AGENT_VERBOSE: bool = os.getenv("SQL_AGENT_VERBOSE", "true").lower() == "true"

    # Memory 配置
    MEMORY_WINDOW_SIZE: int = int(os.getenv("MEMORY_WINDOW_SIZE", "10"))

    # 性能配置
    QUERY_TIMEOUT: int = int(os.getenv("QUERY_TIMEOUT", "5"))
    MAX_RESULT_ROWS: int = int(os.getenv("MAX_RESULT_ROWS", "50"))

    # ============================================
    # 日志配置
    # ============================================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/app.log")

    # ============================================
    # 默认用户（演示用）
    # ============================================
    DEFAULT_USER_ID: str = "USER000"

    @classmethod
    def validate(cls) -> tuple[bool, Optional[str]]:
        """
        验证配置是否有效

        返回:
            (is_valid, error_message)
        """
        # 检查必填项
        if not cls.ANTHROPIC_API_KEY:
            return False, "缺少 ANTHROPIC_API_KEY，请在 .env 文件中配置"

        if not cls.ANTHROPIC_API_KEY.startswith("sk-ant-"):
            return False, "ANTHROPIC_API_KEY 格式不正确，应以 'sk-ant-' 开头"

        # 检查数据库文件
        db_path = Path(cls.DATABASE_PATH)
        if not db_path.exists():
            return False, f"数据库文件不存在: {db_path.absolute()}"

        return True, None

    @classmethod
    def get_absolute_db_path(cls) -> Path:
        """获取数据库的绝对路径"""
        db_path = Path(cls.DATABASE_PATH)
        if db_path.is_absolute():
            return db_path
        else:
            return (ROOT_DIR / db_path).resolve()

    @classmethod
    def get_absolute_log_path(cls) -> Path:
        """获取日志文件的绝对路径"""
        log_path = Path(cls.LOG_FILE)
        if log_path.is_absolute():
            return log_path
        else:
            return (ROOT_DIR / log_path).resolve()

    @classmethod
    def display(cls):
        """显示当前配置（隐藏敏感信息）"""
        print("=" * 60)
        print("当前配置")
        print("=" * 60)

        # API Keys（脱敏显示）
        api_key_display = cls.ANTHROPIC_API_KEY[:10] + "..." if cls.ANTHROPIC_API_KEY else "未配置"
        print(f"ANTHROPIC_API_KEY: {api_key_display}")

        # 数据库配置
        print(f"\n数据库:")
        print(f"  DATABASE_PATH: {cls.get_absolute_db_path()}")

        # LLM 配置
        print(f"\nLLM 配置:")
        print(f"  MODEL: {cls.LLM_MODEL}")
        print(f"  TEMPERATURE: {cls.LLM_TEMPERATURE}")
        print(f"  MAX_TOKENS: {cls.LLM_MAX_TOKENS}")

        # Agent 配置
        print(f"\nAgent 配置:")
        print(f"  SQL_AGENT_MAX_ITERATIONS: {cls.SQL_AGENT_MAX_ITERATIONS}")
        print(f"  SQL_AGENT_VERBOSE: {cls.SQL_AGENT_VERBOSE}")
        print(f"  MEMORY_WINDOW_SIZE: {cls.MEMORY_WINDOW_SIZE}")

        # 日志配置
        print(f"\n日志配置:")
        print(f"  LOG_LEVEL: {cls.LOG_LEVEL}")
        print(f"  LOG_FILE: {cls.get_absolute_log_path()}")

        print("=" * 60)


# 全局配置实例
config = Config()


if __name__ == "__main__":
    # 测试配置加载
    config.display()

    # 验证配置
    is_valid, error_msg = config.validate()
    if is_valid:
        print("\n✅ 配置验证通过！")
    else:
        print(f"\n❌ 配置验证失败: {error_msg}")
