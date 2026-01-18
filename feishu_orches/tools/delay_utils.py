"""
延迟工具模块
提供多种随机延迟策略，用于防封禁策略
"""
import random
import time
import logging

logger = logging.getLogger(__name__)


def random_delay(min_seconds: float = 0, max_seconds: float = 30):
    """随机延迟（防封禁）

    在指定范围内生成随机延迟时间，模拟人类操作间隔。

    Args:
        min_seconds: 最小延迟（秒）
        max_seconds: 最大延迟（秒）
    """
    delay = random.uniform(min_seconds, max_seconds)
    logger.info(f"随机延迟: {delay:.2f} 秒")
    time.sleep(delay)


def random_delay_with_jitter(base_delay: float, jitter_percent: float = 0.1):
    """带抖动的随机延迟

    Args:
        base_delay: 基础延迟（秒）
        jitter_percent: 抖动百分比
    """
    jitter = base_delay * jitter_percent
    delay = random.uniform(base_delay - jitter, base_delay + jitter)
    delay = max(0, delay)  # 确保不为负数
    logger.debug(f"带抖动延迟: {delay:.2f} 秒")
    time.sleep(delay)


def exponential_backoff(
    attempt: int,
    base_delay: float = 1,
    max_delay: float = 60,
    jitter_percent: float = 0.1
) -> float:
    """指数退避延迟

    用于重试场景，每次失败后延迟时间指数增长。

    Args:
        attempt: 重试次数
        base_delay: 基础延迟
        max_delay: 最大延迟
        jitter_percent: 抖动百分比

    Returns:
        延迟时间（秒）
    """
    delay = min(base_delay * (2 ** attempt), max_delay)
    # 添加随机抖动
    jitter = delay * jitter_percent
    final_delay = random.uniform(delay - jitter, delay + jitter)
    final_delay = max(0, final_delay)

    logger.debug(f"指数退避 #{attempt}: {final_delay:.2f} 秒")
    time.sleep(final_delay)
    return final_delay


def human_like_delay():
    """人类-like 延迟

    生成更自然的延迟分布，模拟人类操作习惯。
    多数操作间隔在 0.5-3 秒之间，偶尔会有较长延迟。
    """
    # 使用指数分布模拟人类操作间隔
    if random.random() < 0.9:  # 90% 的概率是短延迟
        delay = random.expovariate(1 / 1.5)  # 平均 1.5 秒
        delay = min(delay, 5)  # 最多 5 秒
    else:  # 10% 的概率是长延迟
        delay = random.uniform(5, 15)

    delay = max(0.3, delay)  # 至少 0.3 秒
    logger.debug(f"人类-like 延迟: {delay:.2f} 秒")
    time.sleep(delay)
