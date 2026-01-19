"""
接单工作流

处理接单操作，包括随机延迟、点击按钮和结果验证。
"""

from .base_workflow import BaseWorkflow
from feishu_orches.orchestrator.result import FeishuResult, PageState
from feishu_orches.orchestrator.state import State
from feishu_orches.tools import random_delay
import asyncio
import logging
from typing import Callable, Optional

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
        self.click_handler: Optional[Callable[[], bool]] = None
        self.reset()

    def _reset(self):
        """重置工作流状态"""
        self.retry_count = 0

    def set_retry_params(self, max_retries: int):
        """设置重试参数

        Args:
            max_retries: 最大重试次数
        """
        self.max_retries = max_retries

    def set_click_handler(self, handler: Callable[[], bool]):
        """设置实际点击处理函数（返回 True/False 表示点击结果）"""
        self.click_handler = handler

    def _perform_delay(self):
        """执行随机延迟，避免阻塞事件循环"""
        if self.min_delay <= 0 and self.max_delay <= 0:
            return
        try:
            asyncio.get_running_loop()
            # 已有事件循环时跳过阻塞式延迟，避免卡住协程
            logger.debug("检测到事件循环正在运行，跳过阻塞式延迟")
            return
        except RuntimeError:
            random_delay(self.min_delay, self.max_delay)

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
        self._perform_delay()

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

        click_success = True
        if self.click_handler is not None:
            try:
                click_success = bool(self.click_handler())
            except Exception as exc:
                logger.error("执行点击处理函数失败: %s", exc)
                click_success = False

        if not click_success:
            return FeishuResult(
                success=False,
                state=State.ERROR_RECOVERY.name,
                message="接单点击失败",
                screenshot_path=screenshot_path,
                action_taken="click_failed"
            )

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
