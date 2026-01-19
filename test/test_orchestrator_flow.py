"""
orchestrator 主流程测试

验证稳定检测、错误恢复以及异步延迟不会阻塞。
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from feishu_orches.orchestrator.orchestrator import FeishuOrchestrator
from feishu_orches.orchestrator.result import PageState
from feishu_orches.orchestrator.state import State
from feishu_orches.tools.config import Config


def build_orchestrator():
    """构造一个可控的 orchestrator 便于测试"""
    cfg = Config()
    cfg.min_delay = 0
    cfg.max_delay = 0

    orch = FeishuOrchestrator(cfg)

    # 避免真实浏览器/截图调用
    orch._take_screenshot = AsyncMock(return_value="dummy.png")  # type: ignore
    orch._async_random_delay = AsyncMock()  # type: ignore
    orch.chrome_tools = SimpleNamespace(
        click_element=AsyncMock(return_value=True)
    )
    return orch


def run(coro):
    """简单协程运行器"""
    return asyncio.run(coro)


def test_click_order_button_builds_stable_detection(monkeypatch):
    """接单时会主动累积检测，满足 min_votes 后再点击"""
    orch = build_orchestrator()

    def fake_detect(_path: str):
        # 每次检测都往过滤器里补一票
        orch.order_filter.push("order_button", 0.9, (1, 1, 3, 3))
        return PageState(
            has_order_button=True,
            order_button_bbox=(1, 1, 3, 3),
            order_count=1
        )

    orch._detect_page_state = fake_detect  # type: ignore

    success = run(orch._click_order_button())

    assert success is True
    assert orch.order_filter.get_stable("order_button") is not None
    assert orch.chrome_tools.click_element.call_count == 1  # type: ignore


def test_click_classroom_link_refreshes_detection(monkeypatch):
    """进入教室前会重新检测并填充 classroom_filter"""
    orch = build_orchestrator()

    def fake_detect(_path: str):
        orch.classroom_filter.push("classroom_link", 0.92, (5, 5, 15, 15))
        return PageState(
            has_classroom_link=True,
            classroom_link_bbox=(5, 5, 15, 15)
        )

    orch._detect_page_state = fake_detect  # type: ignore

    success = run(orch._click_classroom_link())

    assert success is True
    assert orch.classroom_filter.get_stable("classroom_link") is not None
    assert orch.chrome_tools.click_element.call_count == 1  # type: ignore


def test_monitor_cycle_triggers_recovery_on_error(monkeypatch):
    """监控时检测到异常会进入错误恢复并重置过滤器"""
    orch = build_orchestrator()
    orch.state_machine.transition(State.MONITORING)

    # 页面异常
    orch._detect_page_state = lambda _p: PageState(is_error=True)  # type: ignore

    result = run(orch._monitor_cycle())

    assert result.state == "MONITORING"
    assert "错误恢复" in result.message
    assert orch.stats["errors"] == 1
