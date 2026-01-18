"""
工具模块测试用例
"""
import pytest
import time
import logging
from unittest.mock import Mock, patch, AsyncMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestDelayUtils:
    """延迟工具测试类"""

    def test_random_delay_range(self):
        """测试随机延迟在指定范围内"""
        from feishu_orches.tools.delay_utils import random_delay

        min_delay = 0.01  # 10ms
        max_delay = 0.02  # 20ms

        start = time.time()
        random_delay(min_delay, max_delay)
        elapsed = time.time() - start

        assert min_delay <= elapsed <= max_delay + 0.01  # 允许小误差

    def test_random_delay_with_jitter(self):
        """测试带抖动的随机延迟"""
        from feishu_orches.tools.delay_utils import random_delay_with_jitter

        base_delay = 0.02  # 增加基础延迟以避免边界问题
        jitter_percent = 0.1

        start = time.time()
        random_delay_with_jitter(base_delay, jitter_percent)
        elapsed = time.time() - start

        # 允许 10% 抖动范围 + 小误差容差
        expected_min = base_delay * (1 - jitter_percent) - 0.005
        expected_max = base_delay * (1 + jitter_percent) + 0.005

        assert expected_min <= elapsed <= expected_max, f"耗时 {elapsed:.4f} 不在 [{expected_min:.4f}, {expected_max:.4f}] 范围内"

    def test_exponential_backoff(self):
        """测试指数退避延迟"""
        from feishu_orches.tools.delay_utils import exponential_backoff

        # 第一次重试
        delay1 = exponential_backoff(0, base_delay=0.01, max_delay=1)
        assert 0.009 <= delay1 <= 0.011

        # 第二次重试（翻倍）
        delay2 = exponential_backoff(1, base_delay=0.01, max_delay=1)
        assert 0.018 <= delay2 <= 0.022

        # 超过最大延迟限制（允许抖动超出一点点）
        delay3 = exponential_backoff(10, base_delay=0.01, max_delay=0.05)
        assert delay3 <= 0.06  # 允许一定抖动容差

    def test_exponential_backoff_has_jitter(self):
        """测试指数退避包含抖动"""
        from feishu_orches.tools.delay_utils import exponential_backoff

        delays = [exponential_backoff(3, base_delay=0.1, max_delay=1) for _ in range(10)]
        # 抖动会导致延迟有所不同
        assert len(set([round(d, 2) for d in delays])) > 1 or len(delays) == 1


class TestChromeTools:
    """Chrome Tools 测试类"""

    def test_chrome_tools_init(self):
        """测试 ChromeTools 初始化"""
        from feishu_orches.tools.chrome_tools import ChromeTools

        tools = ChromeTools()
        # MCP 不可用时，is_available 返回 False
        assert hasattr(tools, 'is_available')

    def test_chrome_tools_methods_exist(self):
        """测试所有必需方法存在"""
        from feishu_orches.tools.chrome_tools import ChromeTools

        tools = ChromeTools()
        assert hasattr(tools, 'navigate_page')
        assert hasattr(tools, 'take_screenshot')
        assert hasattr(tools, 'click_element')
        assert hasattr(tools, 'get_page_html')
        assert hasattr(tools, 'scroll_page')
        assert hasattr(tools, 'wait_for_element')
        assert hasattr(tools, 'is_available')


class TestLogging:
    """日志模块测试类"""

    def test_setup_logging(self):
        """测试日志系统初始化"""
        from feishu_orches.tools.logging import setup_logging
        import tempfile
        import shutil

        temp_dir = tempfile.mkdtemp()
        try:
            logger = setup_logging(
                log_dir=temp_dir,
                log_level=logging.INFO,
                log_file="test.log"
            )

            assert logger is not None
            assert os.path.exists(os.path.join(temp_dir, "test.log"))
        finally:
            # 关闭所有日志处理器后再清理
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
            try:
                shutil.rmtree(temp_dir)
            except PermissionError:
                # Windows 下文件可能被锁定，忽略清理错误
                pass

    def test_log_tracker(self):
        """测试 LogTracker"""
        from feishu_orches.tools.logging import LogTracker

        tracker = LogTracker()

        # 测试计数
        tracker.increment("orders_detected")
        tracker.increment("orders_detected")
        tracker.increment("orders_accepted")

        stats = tracker.get_stats()
        assert stats["orders_detected"] == 2
        assert stats["orders_accepted"] == 1

    def test_log_tracker_unknown_key(self):
        """测试 LogTracker 处理未知 key"""
        from feishu_orches.tools.logging import LogTracker

        tracker = LogTracker()
        tracker.increment("unknown_key")  # 不应报错

        stats = tracker.get_stats()
        assert "unknown_key" not in stats  # 未知 key 不应记录


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
