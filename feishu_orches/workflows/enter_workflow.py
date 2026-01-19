"""
进入教室工作流

处理进入教室操作，包括查找教室链接、点击和验证。
"""

from .base_workflow import BaseWorkflow
from feishu_orches.orchestrator.result import FeishuResult, PageState
from feishu_orches.orchestrator.state import State
from feishu_orches.tools import human_like_delay
import asyncio
import logging
from typing import Callable, Optional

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
        self.click_handler: Optional[Callable[[], bool]] = None
        self.reset()

    def _reset(self):
        """重置工作流状态"""
        self.retry_count = 0
        self.enter_success = False

    def set_click_handler(self, handler: Callable[[], bool]):
        """设置进入教室点击处理函数"""
        self.click_handler = handler

    def _perform_delay(self):
        """模拟人类操作延迟，避免阻塞事件循环"""
        try:
            asyncio.get_running_loop()
            logger.debug("检测到事件循环正在运行，跳过阻塞式人类延迟")
            return
        except RuntimeError:
            human_like_delay()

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
        self._perform_delay()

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

        click_success = True
        if self.click_handler is not None:
            try:
                click_success = bool(self.click_handler())
            except Exception as exc:
                logger.error("执行进入教室点击失败: %s", exc)
                click_success = False

        if not click_success:
            self.enter_success = False
            return FeishuResult(
                success=False,
                state=State.ERROR_RECOVERY.name,
                message="进入教室点击失败",
                screenshot_path=screenshot_path,
                action_taken="click_failed"
            )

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
