"""
工作流模块测试用例

测试所有工作流类的功能。
"""

import pytest
from unittest.mock import Mock, patch
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestBaseWorkflow:
    """工作流基类测试类"""

    def test_base_workflow_creation(self):
        """测试基类创建"""
        from feishu_orches.workflows.base_workflow import BaseWorkflow

        class TestWorkflow(BaseWorkflow):
            def process(self, page_state, screenshot_path):
                pass

        wf = TestWorkflow("TestWorkflow")
        assert wf.name == "TestWorkflow"

    def test_base_workflow_get_name(self):
        """测试获取工作流名称"""
        from feishu_orches.workflows.base_workflow import BaseWorkflow

        class TestWorkflow(BaseWorkflow):
            def process(self, page_state, screenshot_path):
                pass

        wf = TestWorkflow("MyWorkflow")
        assert wf.get_name() == "MyWorkflow"

    def test_base_workflow_reset(self):
        """测试工作流重置"""
        from feishu_orches.workflows.base_workflow import BaseWorkflow

        class TestWorkflow(BaseWorkflow):
            def process(self, page_state, screenshot_path):
                pass

        wf = TestWorkflow("TestWorkflow")
        wf.reset()  # 不应报错


class TestMonitorWorkflow:
    """监控工作流测试类"""

    def test_monitor_workflow_init(self):
        """测试监控工作流初始化"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow

        wf = MonitorWorkflow()
        assert wf.name == "MonitorWorkflow"

    def test_monitor_workflow_reset(self):
        """测试监控工作流重置"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow

        wf = MonitorWorkflow()
        wf.reset()

        assert wf.consecutive_no_order == 0
        assert len(wf.get_order_count_history()) == 0

    def test_process_no_orders(self):
        """测试无订单时的处理"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = MonitorWorkflow()
        page_state = PageState()  # 默认无订单
        page_state.is_empty = True

        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "MONITORING"
        assert result.order_count == 0
        assert "暂无" in result.message or "0" in result.message

    def test_process_with_orders(self):
        """测试有订单时的处理"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = MonitorWorkflow()
        page_state = PageState()
        page_state.order_count = 5
        page_state.has_order_button = True

        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "DETECTED"
        assert result.order_count == 5
        assert result.success is True

    def test_get_consecutive_no_order_count(self):
        """测试连续无订单计数"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = MonitorWorkflow()

        # 多次无订单调用
        page_state = PageState()
        for _ in range(3):
            wf.process(page_state, "/tmp/test.png")

        assert wf.get_consecutive_no_order_count() == 3

    def test_get_order_count_history(self):
        """测试订单数量历史"""
        from feishu_orches.workflows.monitor_workflow import MonitorWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = MonitorWorkflow()

        page_state = PageState()
        page_state.order_count = 2
        wf.process(page_state, "/tmp/test.png")

        page_state.order_count = 5
        wf.process(page_state, "/tmp/test.png")

        history = wf.get_order_count_history()
        assert 2 in history
        assert 5 in history


class TestAcceptWorkflow:
    """接单工作流测试类"""

    def test_accept_workflow_init(self):
        """测试接单工作流初始化"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow

        wf = AcceptWorkflow(min_delay=0, max_delay=0.1)
        assert wf.name == "AcceptWorkflow"
        assert wf.min_delay == 0
        assert wf.max_delay == 0.1

    def test_accept_workflow_reset(self):
        """测试接单工作流重置"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow

        wf = AcceptWorkflow()
        wf.retry_count = 2

        wf.reset()

        assert wf.retry_count == 0

    def test_process_no_button(self):
        """测试无按钮时的处理"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = AcceptWorkflow(min_delay=0, max_delay=0)
        page_state = PageState()  # 无按钮

        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "ACCEPTING"
        assert result.success is False
        assert "重试" in result.message

    def test_process_with_button(self):
        """测试有按钮时的处理"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = AcceptWorkflow(min_delay=0, max_delay=0)
        page_state = PageState()
        page_state.has_order_button = True

        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "POST_ACCEPT"
        assert result.success is True
        assert result.action_taken == "clicked_order_button"

    def test_process_with_button_click_failure(self):
        """点击处理函数失败时应进入错误恢复"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = AcceptWorkflow(min_delay=0, max_delay=0)
        wf.set_click_handler(lambda: False)

        page_state = PageState(has_order_button=True)
        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "ERROR_RECOVERY"
        assert result.success is False

    def test_get_retry_count(self):
        """测试获取重试次数"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = AcceptWorkflow(min_delay=0, max_delay=0)

        # 模拟重试
        page_state = PageState()
        for _ in range(3):
            wf.process(page_state, "/tmp/test.png")

        assert wf.get_retry_count() == 3

    def test_max_retries_exceeded(self):
        """测试超过最大重试次数"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = AcceptWorkflow(min_delay=0, max_delay=0)
        wf.max_retries = 2

        page_state = PageState()
        for _ in range(3):  # 超过最大重试次数
            result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "ERROR_RECOVERY"
        assert "超出重试次数" in result.message

    def test_set_retry_params(self):
        """测试设置重试参数"""
        from feishu_orches.workflows.accept_workflow import AcceptWorkflow

        wf = AcceptWorkflow()
        wf.set_retry_params(5)

        assert wf.max_retries == 5


class TestEnterWorkflow:
    """进入教室工作流测试类"""

    def test_enter_workflow_init(self):
        """测试进入教室工作流初始化"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow

        wf = EnterWorkflow()
        assert wf.name == "EnterWorkflow"

    def test_enter_workflow_reset(self):
        """测试进入教室工作流重置"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow

        wf = EnterWorkflow()
        wf.retry_count = 1
        wf.enter_success = True

        wf.reset()

        assert wf.retry_count == 0
        assert wf.enter_success is False

    def test_process_no_link(self):
        """测试无链接时的处理"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = EnterWorkflow()
        page_state = PageState()  # 无链接

        result = wf.process(page_state, "/tmp/test.png")

        # 超过重试次数后返回成功（跳过）
        assert result.success is True or result.state == "ENTERING_CLASS"

    def test_process_with_link(self):
        """测试有链接时的处理"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = EnterWorkflow()
        page_state = PageState()
        page_state.has_classroom_link = True

        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "MONITORING"
        assert result.success is True
        assert result.action_taken == "clicked_classroom_link"

    def test_process_with_link_click_failure(self):
        """点击失败时进入错误恢复"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = EnterWorkflow()
        wf.set_click_handler(lambda: False)

        page_state = PageState(has_classroom_link=True)
        result = wf.process(page_state, "/tmp/test.png")

        assert result.state == "ERROR_RECOVERY"
        assert result.success is False
        assert wf.was_successful() is False

    def test_was_successful(self):
        """测试检查是否成功进入"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = EnterWorkflow()

        assert wf.was_successful() is False

        page_state = PageState()
        page_state.has_classroom_link = True
        wf.process(page_state, "/tmp/test.png")

        assert wf.was_successful() is True

    def test_get_retry_count(self):
        """测试获取重试次数"""
        from feishu_orches.workflows.enter_workflow import EnterWorkflow
        from feishu_orches.orchestrator.result import PageState

        wf = EnterWorkflow()

        page_state = PageState()
        wf.process(page_state, "/tmp/test.png")  # 第一次失败

        assert wf.get_retry_count() == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
