# Issue #5: 状态机核心模块

## 概述

实现状态机核心模块，包括状态枚举、结果数据结构和主 orchestrator 类。

## 任务列表

### 5.1 创建 `orchestrator/state.py`

状态枚举定义。

```python
# orchestrator/state.py

from enum import Enum, auto


class State(Enum):
    """系统状态枚举"""
    IDLE = auto()           # 空闲，等待启动
    MONITORING = auto()     # 监控中，定期检查
    DETECTED = auto()       # 发现订单，准备接单
    ACCEPTING = auto()      # 正在接单
    POST_ACCEPT = auto()    # 接单后等待
    ENTERING_CLASS = auto() # 进入教室
    ERROR_RECOVERY = auto() # 错误恢复
    PAUSED = auto()         # 暂停


# 状态转换矩阵
STATE_TRANSITIONS = {
    State.IDLE: [State.MONITORING, State.PAUSED],
    State.MONITORING: [State.DETECTED, State.ERROR_RECOVERY, State.PAUSED, State.IDLE],
    State.DETECTED: [State.ACCEPTING, State.MONITORING, State.ERROR_RECOVERY],
    State.ACCEPTING: [State.POST_ACCEPT, State.ERROR_RECOVERY],
    State.POST_ACCEPT: [State.ENTERING_CLASS, State.MONITORING, State.ERROR_RECOVERY],
    State.ENTERING_CLASS: [State.MONITORING, State.ERROR_RECOVERY],
    State.ERROR_RECOVERY: [State.MONITORING, State.IDLE],
    State.PAUSED: [State.IDLE, State.MONITORING],
}


class StateMachine:
    """状态机"""

    def __init__(self):
        self._current_state = State.IDLE
        self._state_history = []

    @property
    def current_state(self) -> State:
        """获取当前状态"""
        return self._current_state

    def can_transition(self, new_state: State) -> bool:
        """检查是否可以从当前状态转换到目标状态"""
        allowed_states = STATE_TRANSITIONS.get(self._current_state, [])
        return new_state in allowed_states

    def transition(self, new_state: State) -> bool:
        """执行状态转换

        Args:
            new_state: 目标状态

        Returns:
            是否转换成功
        """
        if not self.can_transition(new_state):
            logger = __import__('logging').getLogger(__name__)
            logger.warning(
                f"无效的状态转换: {self._current_state.name} -> {new_state.name}"
            )
            return False

        old_state = self._current_state
        self._current_state = new_state
        self._state_history.append((old_state, new_state))

        logger = __import__('logging').getLogger(__name__)
        logger.info(f"状态转换: {old_state.name} -> {new_state.name}")

        return True

    def get_state_history(self) -> list:
        """获取状态转换历史"""
        return self._state_history.copy()

    def reset(self):
        """重置状态机"""
        self._current_state = State.IDLE
        self._state_history.clear()
```

### 5.2 创建 `orchestrator/result.py`

结果数据结构和页面状态。

```python
# orchestrator/result.py

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ResultStatus(Enum):
    """结果状态"""
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"


@dataclass
class FeishuResult:
    """统一的 orchestrator 返回结果

    Attributes:
        success: 操作是否成功
        state: 当前系统状态
        message: 结果消息
        screenshot_path: 截图路径
        annotated_image: 标注图像路径
        order_count: 订单数量
        action_taken: 执行的动作
        timestamp: 时间戳
        extras: 额外信息
    """
    success: bool
    state: str
    message: str
    screenshot_path: Optional[str] = None
    annotated_image: Optional[str] = None
    order_count: int = 0
    action_taken: str = "none"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    extras: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "success": self.success,
            "state": self.state,
            "message": self.message,
            "screenshot_path": self.screenshot_path,
            "annotated_image": self.annotated_image,
            "order_count": self.order_count,
            "action_taken": self.action_taken,
            "timestamp": self.timestamp,
            "extras": self.extras,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FeishuResult":
        """从字典创建"""
        return cls(
            success=data.get("success", False),
            state=data.get("state", "UNKNOWN"),
            message=data.get("message", ""),
            screenshot_path=data.get("screenshot_path"),
            annotated_image=data.get("annotated_image"),
            order_count=data.get("order_count", 0),
            action_taken=data.get("action_taken", "none"),
            timestamp=data.get("timestamp", datetime.now().isoformat()),
            extras=data.get("extras", {}),
        )


@dataclass
class PageState:
    """页面视觉状态"""
    has_order_button: bool = False
    order_button_bbox: Optional[tuple] = None
    has_classroom_link: bool = False
    classroom_link_bbox: Optional[tuple] = None
    order_count: int = 0
    is_loading: bool = False
    is_success: bool = False
    is_error: bool = False
    is_empty: bool = False

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "has_order_button": self.has_order_button,
            "order_button_bbox": self.order_button_bbox,
            "has_classroom_link": self.has_classroom_link,
            "classroom_link_bbox": self.classroom_link_bbox,
            "order_count": self.order_count,
            "is_loading": self.is_loading,
            "is_success": self.is_success,
            "is_error": self.is_error,
            "is_empty": self.is_empty,
        }

    def has_work(self) -> bool:
        """是否有待处理工作"""
        return self.order_count > 0 and self.has_order_button

    def needs_recovery(self) -> bool:
        """是否需要错误恢复"""
        return self.is_error or (self.is_loading and self.order_count == 0)
```

### 5.3 创建 `orchestrator/orchestrator.py`

主 orchestrator 类。

```python
# orchestrator/orchestrator.py

import os
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import logging

from .state import State, StateMachine
from .result import FeishuResult, PageState
from .filter import StabilityFilter
from feishu_orches.tools import (
    ChromeTools,
    YOLODetector,
    Config,
    setup_logging,
    random_delay,
)


logger = logging.getLogger(__name__)


class FeishuOrchestrator:
    """飞书工单监控 Orchestrator

    核心调度器，管理整个自动化流程。
    """

    def __init__(self, config: Optional[Config] = None):
        """初始化 Orchestrator

        Args:
            config: 配置对象
        """
        self.config = config or Config.from_env()
        self.state_machine = StateMachine()

        # 初始化工具
        self.chrome_tools = ChromeTools()
        self.detector = YOLODetector(
            model_path=self.config.yolo_model,
            conf_threshold=self.config.detect_conf,
            iou_threshold=self.config.detect_iou,
            device=self.config.device
        )

        # 初始化过滤器
        self.order_filter = StabilityFilter(
            history_size=self.config.stability_history,
            min_votes=self.config.stability_min_votes
        )
        self.classroom_filter = StabilityFilter(
            history_size=self.config.stability_history,
            min_votes=self.config.stability_min_votes
        )

        # 状态统计
        self.stats = {
            "total_orders": 0,
            "accepted_orders": 0,
            "entered_classrooms": 0,
            "errors": 0,
            "start_time": None,
        }

        # 工作流（后续实现）
        self.current_workflow = None

    def start(self):
        """启动监控"""
        logger.info("启动飞书工单监控...")
        self.stats["start_time"] = datetime.now()
        self.state_machine.transition(State.MONITORING)

    def pause(self):
        """暂停监控"""
        logger.info("暂停飞书工单监控")
        self.state_machine.transition(State.PAUSED)

    def resume(self):
        """恢复监控"""
        logger.info("恢复飞书工单监控")
        if self.state_machine.current_state == State.PAUSED:
            self.state_machine.transition(State.MONITORING)

    def stop(self):
        """停止监控"""
        logger.info("停止飞书工单监控")
        self.state_machine.transition(State.IDLE)
        self._log_stats()

    def _log_stats(self):
        """输出统计信息"""
        logger.info("=== 运行统计 ===")
        for key, value in self.stats.items():
            if key != "start_time":
                logger.info(f"  {key}: {value}")

        if self.stats["start_time"]:
            duration = datetime.now() - self.stats["start_time"]
            logger.info(f"  运行时间: {duration}")

    async def run_cycle(self) -> FeishuResult:
        """执行一个监控周期

        Returns:
            FeishuResult: 周期执行结果
        """
        current_state = self.state_machine.current_state

        # 状态机处理
        if current_state == State.IDLE:
            return FeishuResult(
                success=True,
                state="IDLE",
                message="系统空闲，等待启动"
            )

        elif current_state == State.PAUSED:
            return FeishuResult(
                success=True,
                state="PAUSED",
                message="系统暂停"
            )

        elif current_state == State.MONITORING:
            return await self._monitor_cycle()

        elif current_state == State.DETECTED:
            return await self._detected_cycle()

        elif current_state == State.ACCEPTING:
            return await self._accept_cycle()

        elif current_state == State.POST_ACCEPT:
            return await self._post_accept_cycle()

        elif current_state == State.ENTERING_CLASS:
            return await self._enter_class_cycle()

        elif current_state == State.ERROR_RECOVERY:
            return self._error_recovery_cycle()

        return FeishuResult(
            success=False,
            state="UNKNOWN",
            message=f"未知状态: {current_state}"
        )

    async def _monitor_cycle(self) -> FeishuResult:
        """监控周期"""
        # 截图
        screenshot_path = await self._take_screenshot()

        # 检测页面状态
        page_state = self._detect_page_state(screenshot_path)

        if page_state.has_work():
            # 检测到工作，转入 DETECTED 状态
            self.state_machine.transition(State.DETECTED)
            return FeishuResult(
                success=True,
                state="DETECTED",
                message=f"检测到 {page_state.order_count} 个待处理订单",
                screenshot_path=screenshot_path,
                order_count=page_state.order_count
            )

        return FeishuResult(
            success=True,
            state="MONITORING",
            message=f"监控中，当前 {page_state.order_count} 单",
            screenshot_path=screenshot_path,
            order_count=page_state.order_count
        )

    async def _detected_cycle(self) -> FeishuResult:
        """检测到订单周期"""
        # 转入 ACCEPTING 状态
        self.state_machine.transition(State.ACCEPTING)
        return FeishuResult(
            success=True,
            state="ACCEPTING",
            message="准备接单"
        )

    async def _accept_cycle(self) -> FeishuResult:
        """接单周期"""
        # 随机延迟（防封禁）
        random_delay(self.config.min_delay, self.config.max_delay)

        # 执行点击
        success = await self._click_order_button()

        if success:
            self.stats["accepted_orders"] += 1
            self.stats["total_orders"] += 1
            self.state_machine.transition(State.POST_ACCEPT)
            return FeishuResult(
                success=True,
                state="POST_ACCEPT",
                message="接单成功",
                action_taken="clicked_order_button"
            )
        else:
            self.state_machine.transition(State.ERROR_RECOVERY)
            return FeishuResult(
                success=False,
                state="ERROR_RECOVERY",
                message="接单失败"
            )

    async def _post_accept_cycle(self) -> FeishuResult:
        """接单后周期"""
        # 转入 ENTERING_CLASS 状态
        self.state_machine.transition(State.ENTERING_CLASS)
        return FeishuResult(
            success=True,
            state="ENTERING_CLASS",
            message="准备进入教室"
        )

    async def _enter_class_cycle(self) -> FeishuResult:
        """进入教室周期"""
        # 查找并点击教室链接
        success = await self._click_classroom_link()

        if success:
            self.stats["entered_classrooms"] += 1
            self.state_machine.transition(State.MONITORING)
            return FeishuResult(
                success=True,
                state="MONITORING",
                message="已转入教室，继续监控",
                action_taken="clicked_classroom_link"
            )
        else:
            # 未能进入教室，仍然返回监控状态
            logger.warning("未找到教室链接，返回监控状态")
            self.state_machine.transition(State.MONITORING)
            return FeishuResult(
                success=True,
                state="MONITORING",
                message="未找到教室链接，继续监控"
            )

    def _error_recovery_cycle(self) -> FeishuResult:
        """错误恢复周期"""
        self.stats["errors"] += 1

        # 重置过滤器
        self.order_filter.reset()
        self.classroom_filter.reset()

        # 返回监控状态
        self.state_machine.transition(State.MONITORING)

        return FeishuResult(
            success=True,
            state="MONITORING",
            message="错误恢复，重新开始监控"
        )

    async def _take_screenshot(self) -> str:
        """截取屏幕截图

        Returns:
            截图文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"screenshot_{timestamp}.png"
        save_path = os.path.join(self.config.screenshots_dir, filename)

        await self.chrome_tools.take_screenshot(save_path)
        return save_path

    def _detect_page_state(self, screenshot_path: str) -> PageState:
        """检测页面状态

        Args:
            screenshot_path: 截图路径

        Returns:
            PageState: 页面状态
        """
        import cv2

        image = cv2.imread(screenshot_path)
        page_state = self.detector.get_page_state(image)

        # 使用过滤器稳定检测
        if page_state.has_order_button:
            self.order_filter.push(
                "order_button",
                0.9,  # 使用检测置信度
                page_state.order_button_bbox
            )

        if page_state.has_classroom_link:
            self.classroom_filter.push(
                "classroom_link",
                0.9,
                page_state.classroom_link_bbox
            )

        return page_state

    async def _click_order_button(self) -> bool:
        """点击接单按钮

        Returns:
            是否点击成功
        """
        stable_detection = self.order_filter.get_stable("order_button")

        if stable_detection is None:
            logger.warning("未能稳定检测到接单按钮")
            return False

        # 计算中心点
        x1, y1, x2, y2 = stable_detection.bbox
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        # 点击
        return await self.chrome_tools.click_element(center_x, center_y)

    async def _click_classroom_link(self) -> bool:
        """点击教室链接

        Returns:
            是否点击成功
        """
        stable_detection = self.classroom_filter.get_stable("classroom_link")

        if stable_detection is None:
            logger.warning("未能稳定检测到教室链接")
            return False

        # 计算中心点
        x1, y1, x2, y2 = stable_detection.bbox
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        # 点击
        return await self.chrome_tools.click_element(center_x, center_y)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self.stats.copy()
        if stats["start_time"]:
            stats["duration"] = (datetime.now() - stats["start_time"]).total_seconds()
        return stats

    def get_state(self) -> str:
        """获取当前状态名称"""
        return self.state_machine.current_state.name
```

## 验收标准

- [ ] `orchestrator/state.py` 实现状态枚举和状态机
- [ ] `orchestrator/result.py` 实现结果数据结构
- [ ] `orchestrator/orchestrator.py` 实现主 orchestrator 类
- [ ] 状态机支持所有设计的状态转换
- [ ] 实现完整的监控周期处理逻辑
- [ ] 实现错误恢复机制

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第3章
- [CLAUDE.md](../CLAUDE.md) - 任务概述

## 依赖

- Issue #3: 工具层实现
- Issue #4: 视觉检测模块

## 预计工时

8 小时
