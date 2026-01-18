"""
日志配置模块
"""
import logging
import os


def setup_logging(logs_dir: str = "./logs", level: int = logging.INFO):
    """
    配置日志系统

    Args:
        logs_dir: 日志目录
        level: 日志级别
    """
    os.makedirs(logs_dir, exist_ok=True)

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(logs_dir, "app.log")),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger("feishu_monitor")
