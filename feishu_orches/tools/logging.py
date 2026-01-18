"""
日志配置模块
提供日志系统配置和日志跟踪功能
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_logging(
    log_dir: str = "./logs",
    log_level: int = logging.INFO,
    log_format: Optional[str] = None,
    log_file: Optional[str] = None
) -> logging.Logger:
    """配置日志系统

    Args:
        log_dir: 日志目录
        log_level: 日志级别
        log_format: 日志格式
        log_file: 日志文件名，默认自动生成

    Returns:
        配置好的根日志器
    """
    # 确保日志目录存在
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    # 默认日志格式
    if log_format is None:
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # 默认日志文件名
    if log_file is None:
        log_file = f"feishu_monitor_{datetime.now().strftime('%Y%m%d')}.log"

    log_path = os.path.join(log_dir, log_file)

    # 配置根日志器
    logger = logging.getLogger()
    logger.setLevel(log_level)

    # 清除已有处理器
    logger.handlers.clear()

    # 文件处理器
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(log_level)
    file_handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(file_handler)

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(console_handler)

    logger.info(f"日志系统已初始化，文件: {log_path}")

    return logger


class LogTracker:
    """日志跟踪器，用于跟踪操作次数和状态"""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.stats = {
            "orders_detected": 0,
            "orders_accepted": 0,
            "orders_entered_class": 0,
            "errors": 0,
            "screenshots": 0,
        }

    def increment(self, key: str):
        """增加计数器"""
        if key in self.stats:
            self.stats[key] += 1

    def get_stats(self) -> dict:
        """获取统计信息"""
        return self.stats.copy()

    def log_stats(self):
        """输出统计信息"""
        self.logger.info("=== 运行统计 ===")
        for key, value in self.stats.items():
            self.logger.info(f"  {key}: {value}")
