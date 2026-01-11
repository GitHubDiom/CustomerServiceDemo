#!/usr/bin/env python3
"""
日志工具模块
功能：
1. 统一日志格式
2. 支持文件和控制台输出
3. 日志轮转（避免单文件过大）
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

from .config import config


def setup_logger(
    name: str = "customerServiceAgent",
    level: Optional[str] = None,
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    设置日志记录器

    参数:
        name: 日志记录器名称
        level: 日志级别（DEBUG/INFO/WARNING/ERROR）
        log_file: 日志文件路径

    返回:
        配置好的日志记录器
    """
    # 获取日志记录器
    logger = logging.getLogger(name)

    # 如果已经配置过，直接返回
    if logger.handlers:
        return logger

    # 设置日志级别
    log_level = level or config.LOG_LEVEL
    logger.setLevel(getattr(logging, log_level.upper()))

    # 日志格式
    formatter = logging.Formatter(
        fmt="[%(asctime)s] %(levelname)-8s [%(name)s.%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 控制台处理器（简化格式）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        fmt="%(levelname)-8s %(message)s"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # 文件处理器（完整格式 + 轮转）
    log_file_path = log_file or config.LOG_FILE
    log_path = Path(log_file_path)

    # 确保日志目录存在
    log_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = RotatingFileHandler(
        filename=log_path,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,  # 保留 5 个备份文件
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 防止日志向上传播
    logger.propagate = False

    return logger


# 全局日志实例
logger = setup_logger()


class LoggerMixin:
    """日志混入类，方便其他类使用日志功能"""

    @property
    def logger(self) -> logging.Logger:
        """获取类专用的日志记录器"""
        class_name = self.__class__.__name__
        return logging.getLogger(f"customerServiceAgent.{class_name}")


def log_function_call(func):
    """
    装饰器：记录函数调用

    用法:
        @log_function_call
        def my_function(arg1, arg2):
            pass
    """
    def wrapper(*args, **kwargs):
        func_logger = logging.getLogger(f"customerServiceAgent.{func.__name__}")
        func_logger.debug(f"调用函数: {func.__name__}")
        func_logger.debug(f"参数: args={args}, kwargs={kwargs}")

        try:
            result = func(*args, **kwargs)
            func_logger.debug(f"函数返回: {result}")
            return result
        except Exception as e:
            func_logger.error(f"函数执行失败: {e}", exc_info=True)
            raise

    return wrapper


if __name__ == "__main__":
    # 测试日志功能
    test_logger = setup_logger()

    print("\n" + "=" * 60)
    print("日志功能测试")
    print("=" * 60 + "\n")

    test_logger.debug("这是 DEBUG 级别日志（仅文件）")
    test_logger.info("这是 INFO 级别日志")
    test_logger.warning("这是 WARNING 级别日志")
    test_logger.error("这是 ERROR 级别日志")

    print("\n✅ 日志测试完成")
    print(f"📄 日志文件位置: {config.get_absolute_log_path()}")

    # 测试装饰器
    @log_function_call
    def test_function(x, y):
        return x + y

    result = test_function(1, 2)
    print(f"\n装饰器测试结果: {result}")
