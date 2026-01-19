"""
监控工作流

实时检测页面状态，发现订单立即触发接单流程。
"""

from .base_workflow import BaseWorkflow
from feishu_orches.orchestrator.result import FeishuResult, PageState
from feishu_orches.orchestrator.state import State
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
        self.reset()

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
        # 页面异常时立即触发恢复
        if page_state.needs_recovery():
            logger.warning("检测到页面异常，建议进入错误恢复")
            return FeishuResult(
                success=False,
                state=State.ERROR_RECOVERY.name,
                message="检测到页面异常，准备恢复",
                screenshot_path=screenshot_path,
                order_count=page_state.order_count,
                action_taken="recovery_needed"
            )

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
