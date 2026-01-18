"""
延迟工具模块
"""
import random
import time


def random_delay(min_sec: float = 0, max_sec: float = 30) -> float:
    """
    随机延迟指定时间范围

    Args:
        min_sec: 最小延迟秒数
        max_sec: 最大延迟秒数

    Returns:
        实际延迟的秒数
    """
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)
    return delay


def exponential_backoff(
    base_delay: float = 1,
    max_delay: float = 60,
    max_retries: int = 5
) -> float:
    """
    指数退避延迟

    Args:
        base_delay: 基础延迟秒数
        max_delay: 最大延迟秒数
        max_retries: 最大重试次数

    Returns:
        延迟秒数
    """
    delay = min(base_delay * (2 ** max_retries), max_delay)
    time.sleep(delay)
    return delay
