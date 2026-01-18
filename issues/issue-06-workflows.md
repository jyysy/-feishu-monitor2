# Issue #6: 工作流模块实现

## 概述

实现工作流模块，包括基类、监控工作流、接单工作流和进入教室工作流。

## 任务列表

### 6.1 创建 `workflows/base_workflow.py`

工作流基类。

```python
# workflows/base_workflow.py

from abc import ABC, abstractmethod
from typing import Optional
from orchestrator.result import FeishuResult, PageState
import logging

logger = logging.getLogger(__name__)


class BaseWorkflow(ABC):
    """工作流基类

    所有工作流都需要继承此类并实现 process 方法。
    """

    def __init__(self, name: str = "BaseWorkflow"):
        """初始化工作流

        Args:
            name: 工作流名称
        """
        self.name = name
        self._reset()

    def _reset(self):
        """内部重置方法，子类可覆盖"""
        pass

    @abstractmethod
    def process(
        self,
        page_state: PageState,
        screenshot_path: str
    ) -> FeishuResult:
        """处理工作流

        Args:
            page_state: 当前页面状态
            screenshot_path: 截图路径

        Returns:
            FeishuResult: 处理结果
        """
        pass

    def reset(self):
        """重置工作流状态"""
        self._reset()
        logger.debug(f"工作流 {self.name} 已重置")

    def get_name(self) -> str:
        """获取工作流名称"""
        return self.name
```

### 6.2 创建 `workflows/monitor_workflow.py`

监控工作流，实时检测页面状态。

```python
# workflows/monitor_workflow.py

from workflows.base_workflow import BaseWorkflow
from orchestrator.result import FeishuResult, PageState
from orchestrator.state import State
from typing import List
import logging

logger = logging.getLogger(__name__)


class MonitorWorkflow(BaseWorkflow):
    """监控工作流 - 实时检测模式

    持续检测页面状态，一旦发现订单立即触发接单流程。
    无固定间隔，追求最大响应速度。
    """

    def __init__(self):
        """初始化监控工作流"""
        super().__init__("MonitorWorkflow")
        self.order_count_history: List[int] = []
        self.consecutive_no_order = 0  # 连续无订单计数
        self.stable_detection_threshold = 3  # 稳定检测阈值

    def _reset(self):
        """重置工作流状态"""
        self.order_count_history.clear()
        self.consecutive_no_order = 0

    def process(
        self,
        page_state: PageState,
        screenshot_path: str
    ) -> FeishuResult:
        """实时处理，每次调用都执行检测

        Args:
            page_state: 当前页面状态
            screenshot_path: 截图路径

        Returns:
            FeishuResult: 处理结果
        """
        # 分析订单数量
        has_orders = page_state.order_count > 0

        # 记录历史
        self.order_count_history.append(page_state.order_count)

        # 多数投票确认（防止误检）
        if len(self.order_count_history) >= self.stable_detection_threshold:
            recent_counts = self.order_count_history[-self.stable_detection_threshold:]
            # 至少半数检测到有单才算有效
            positive_count = sum(1 for c in recent_counts if c > 0)
            has_orders = positive_count >= (self.stable_detection_threshold // 2 + 1)

            # 保持历史记录在合理范围内
            self.order_count_history = self.order_count_history[-10:]

        # 跟踪连续无订单状态
        if has_orders:
            self.consecutive_no_order = 0
        else:
            self.consecutive_no_order += 1

        # 判断是否检测到有效工作
        detected_work = has_orders and page_state.has_order_button

        if detected_work:
            logger.info(f"检测到 {page_state.order_count} 个待处理订单")
            return FeishuResult(
                success=True,
                state=State.DETECTED.name,
                message=f"检测到 {page_state.order_count} 个待处理订单",
                screenshot_path=screenshot_path,
                order_count=page_state.order_count,
                action_taken="detected_orders"
            )

        # 构建监控消息
        if page_state.is_loading:
            message = "页面加载中..."
        elif page_state.is_empty:
            message = "暂无待处理工单"
        else:
            message = f"监控中，当前 {page_state.order_count} 单"

        return FeishuResult(
            success=True,
            state=State.MONITORING.name,
            message=message,
            screenshot_path=screenshot_path,
            order_count=page_state.order_count,
            action_taken="none"
        )

    def get_consecutive_no_order_count(self) -> int:
        """获取连续无订单计数"""
        return self.consecutive_no_order

    def get_order_count_history(self) -> List[int]:
        """获取订单数量历史"""
        return self.order_count_history.copy()
```

### 6.3 创建 `workflows/accept_workflow.py`

接单工作流，处理接单操作。

```python
# workflows/accept_workflow.py

from workflows.base_workflow import BaseWorkflow
from orchestrator.result import FeishuResult, PageState
from orchestrator.state import State
from feishu_orches.tools import random_delay
import logging

logger = logging.getLogger(__name__)


class AcceptWorkflow(BaseWorkflow):
    """接单工作流

    处理接单操作，包括随机延迟、点击按钮和结果验证。
    """

    def __init__(self, min_delay: float = 0, max_delay: float = 30):
        """初始化接单工作流

        Args:
            min_delay: 最小延迟（秒）
            max_delay: 最大延迟（秒）
        """
        super().__init__("AcceptWorkflow")
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.retry_count = 0
        self.max_retries = 3

    def _reset(self):
        """重置工作流状态"""
        self.retry_count = 0

    def set_retry_params(self, max_retries: int):
        """设置重试参数

        Args:
            max_retries: 最大重试次数
        """
        self.max_retries = max_retries

    def process(
        self,
        page_state: PageState,
        screenshot_path: str
    ) -> FeishuResult:
        """处理接单

        Args:
            page_state: 当前页面状态
            screenshot_path: 截图路径

        Returns:
            FeishuResult: 处理结果
        """
        # 随机延迟（防封禁）
        random_delay(self.min_delay, self.max_delay)

        # 检查按钮是否存在
        if not page_state.has_order_button:
            if self.retry_count < self.max_retries:
                self.retry_count += 1
                logger.warning(f"按钮未找到，重试 {self.retry_count}/{self.max_retries}")
                return FeishuResult(
                    success=False,
                    state=State.ACCEPTING.name,
                    message=f"按钮未找到，重试 {self.retry_count}/{self.max_retries}",
                    screenshot_path=screenshot_path,
                    action_taken="retry"
                )
            else:
                logger.error("按钮未找到，超出重试次数")
                return FeishuResult(
                    success=False,
                    state=State.ERROR_RECOVERY.name,
                    message="按钮未找到，超出重试次数",
                    screenshot_path=screenshot_path,
                    action_taken="failed"
                )

        # 点击接单按钮（由 orchestrator 执行实际点击）
        self.retry_count = 0
        logger.info("接单按钮已找到，准备点击")

        return FeishuResult(
            success=True,
            state=State.POST_ACCEPT.name,
            message="接单成功",
            screenshot_path=screenshot_path,
            action_taken="clicked_order_button"
        )

    def get_retry_count(self) -> int:
        """获取当前重试次数"""
        return self.retry_count
```

### 6.4 创建 `workflows/enter_workflow.py`

进入教室工作流。

```python
# workflows/enter_workflow.py

from workflows.base_workflow import BaseWorkflow
from orchestrator.result import FeishuResult, PageState
from orchestrator.state import State
from feishu_orches.tools import human_like_delay
import logging

logger = logging.getLogger(__name__)


class EnterWorkflow(BaseWorkflow):
    """进入教室工作流

    处理进入教室操作，包括查找教室链接、点击和验证。
    """

    def __init__(self):
        """初始化进入教室工作流"""
        super().__init__("EnterWorkflow")
        self.retry_count = 0
        self.max_retries = 2
        self.enter_success = False

    def _reset(self):
        """重置工作流状态"""
        self.retry_count = 0
        self.enter_success = False

    def process(
        self,
        page_state: PageState,
        screenshot_path: str
    ) -> FeishuResult:
        """处理进入教室

        Args:
            page_state: 当前页面状态
            screenshot_path: 截图路径

        Returns:
            FeishuResult: 处理结果
        """
        # 模拟人类操作延迟
        human_like_delay()

        # 检查教室链接是否存在
        if not page_state.has_classroom_link:
            if self.retry_count < self.max_retries:
                self.retry_count += 1
                logger.warning(f"教室链接未找到，重试 {self.retry_count}/{self.max_retries}")
                return FeishuResult(
                    success=False,
                    state=State.ENTERING_CLASS.name,
                    message=f"教室链接未找到，重试 {self.retry_count}/{self.max_retries}",
                    screenshot_path=screenshot_path,
                    action_taken="retry"
                )
            else:
                logger.warning("教室链接未找到，跳过进入教室")
                return FeishuResult(
                    success=True,
                    state=State.MONITORING.name,
                    message="教室链接未找到，继续监控",
                    screenshot_path=screenshot_path,
                    action_taken="skipped"
                )

        # 找到教室链接，准备点击
        self.retry_count = 0
        self.enter_success = True
        logger.info("教室链接已找到，准备进入")

        return FeishuResult(
            success=True,
            state=State.MONITORING.name,
            message="已转入教室，继续监控",
            screenshot_path=screenshot_path,
            action_taken="clicked_classroom_link"
        )

    def was_successful(self) -> bool:
        """检查是否成功进入教室"""
        return self.enter_success

    def get_retry_count(self) -> int:
        """获取当前重试次数"""
        return self.retry_count
```

### 6.5 编写测试用例

创建 `test/test_workflows.py`，编写单元测试和集成测试：

```python
# test/test_workflows.py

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
```

### 6.6 运行测试

```bash
# 运行所有测试
pytest test/test_workflows.py -v

# 运行并检查覆盖率
pytest test/test_workflows.py --cov=feishu_orches.workflows --cov-report=html

# 运行特定工作流测试
pytest test/test_workflows.py::TestMonitorWorkflow -v
```

## 验收标准

- [ ] `workflows/base_workflow.py` 实现工作流基类
- [ ] `workflows/monitor_workflow.py` 实现监控工作流
- [ ] `workflows/accept_workflow.py` 实现接单工作流
- [ ] `workflows/enter_workflow.py` 实现进入教室工作流
- [ ] 所有工作流实现 `process()` 和 `reset()` 方法
- [ ] 监控工作流支持多数投票防止误检
- [ ] 接单工作流支持随机延迟和重试机制
- [ ] 单元测试覆盖率达到 80% 以上
- [ ] 所有工作流状态转换正确

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第5章

## 依赖

- Issue #5: 状态机核心模块

## 预计工时

6 小时
