"""
核心调度器模块

飞书工单监控 Orchestrator，核心调度器管理整个自动化流程。
"""

import os
import asyncio
import logging
import random
from datetime import datetime
from typing import Optional, Dict, Any

from .state import State, StateMachine
from .result import FeishuResult, PageState
from .filter import StabilityFilter
from feishu_orches.tools import (
    ChromeTools,
    YOLODetector,
    Config,
    setup_logging,
)


logger = logging.getLogger(__name__)


class FeishuOrchestrator:
    """飞书工单监控 Orchestrator

    核心调度器，管理整个自动化流程。
    """

    def __init__(self, config: Optional[Config] = None, headless: bool = False):
        """初始化 Orchestrator

        Args:
            config: 配置对象
            headless: 是否使用无头模式运行浏览器
        """
        self.config = config or Config.from_env()
        self.state_machine = StateMachine()

        # 初始化工具
        self.chrome_tools = ChromeTools(headless=headless)
        self.detector = YOLODetector(
            model_path=self.config.yolo_model,
            conf_threshold=self.config.detect_conf,
            iou_threshold=self.config.detect_iou,
            device=self.config.device,
            allow_mock=self.config.yolo_allow_mock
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
        """启动监控（非异步入口）"""
        self.stats["start_time"] = datetime.now()
        self.state_machine.transition(State.MONITORING)

    async def async_run(self):
        """异步启动并运行监控循环"""
        logger.info("启动飞书工单监控...")
        self.stats["start_time"] = datetime.now()
        self.state_machine.transition(State.MONITORING)

        try:
            while self.state_machine.current_state != State.IDLE:
                result = await self.run_cycle()
                logger.debug("周期结果: %s", result.message)
                # 短暂休眠避免CPU过载
                await asyncio.sleep(0.1)
        finally:
            await self.chrome_tools.close()
            self._log_stats()
            logger.info("监控已停止，浏览器已关闭")

    def pause(self):
        """暂停监控"""
        logger.info("暂停飞书工单监控")
        self.state_machine.transition(State.PAUSED)

    def resume(self):
        """恢复监控"""
        logger.info("恢复监控")
        if self.state_machine.current_state == State.PAUSED:
            self.state_machine.transition(State.MONITORING)

    def stop(self):
        """停止监控"""
        logger.info("停止飞书工单监控")
        self.state_machine.transition(State.IDLE)
        self._log_stats()

    async def async_stop(self):
        """异步停止监控并关闭浏览器"""
        logger.info("停止飞书工单监控")
        self.state_machine.transition(State.IDLE)
        await self.chrome_tools.close()
        self._log_stats()
        logger.info("监控已停止，浏览器已关闭")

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

        if current_state == State.PAUSED:
            return FeishuResult(
                success=True,
                state="PAUSED",
                message="系统暂停"
            )

        if current_state == State.MONITORING:
            return await self._monitor_cycle()

        if current_state == State.DETECTED:
            return await self._detected_cycle()

        if current_state == State.ACCEPTING:
            return await self._accept_cycle()

        if current_state == State.POST_ACCEPT:
            return await self._post_accept_cycle()

        if current_state == State.ENTERING_CLASS:
            return await self._enter_class_cycle()

        if current_state == State.ERROR_RECOVERY:
            return self._error_recovery_cycle()

        return FeishuResult(
            success=False,
            state="UNKNOWN",
            message=f"未知状态: {current_state}"
        )

    async def _monitor_cycle(self) -> FeishuResult:
        """监控周期 - 使用YOLO检测"""
        # 首次启动时导航到工单页面
        if not hasattr(self, '_navigated') or not self._navigated:
            await self.chrome_tools.navigate_page(self.config.feishu_board_url)
            self._navigated = True
            await asyncio.sleep(3)

        screenshot_path = await self._take_screenshot()

        # 检测页面状态
        page_state = self._detect_page_state(screenshot_path)

        if page_state.has_work():
            self.state_machine.transition(State.DETECTED)
            return FeishuResult(
                success=True,
                state="DETECTED",
                message="检测到待处理订单",
                screenshot_path=screenshot_path,
                order_count=1
            )

        return FeishuResult(
            success=True,
            state="MONITORING",
            message="监控中..."
        )

    async def _detected_cycle(self) -> FeishuResult:
        """检测到订单周期"""
        self.state_machine.transition(State.ACCEPTING)
        return FeishuResult(
            success=True,
            state="ACCEPTING",
            message="准备接单"
        )

    async def _accept_cycle(self) -> FeishuResult:
        """接单周期"""
        await self._async_random_delay()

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

        self.state_machine.transition(State.ERROR_RECOVERY)
        return FeishuResult(
            success=False,
            state="ERROR_RECOVERY",
            message="接单失败"
        )

    async def _post_accept_cycle(self) -> FeishuResult:
        """接单后周期"""
        self.state_machine.transition(State.ENTERING_CLASS)
        return FeishuResult(
            success=True,
            state="ENTERING_CLASS",
            message="准备进入教室"
        )

    async def _enter_class_cycle(self) -> FeishuResult:
        """进入教室周期"""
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
        if image is None:
            logger.warning("无法读取截图: %s", screenshot_path)
            return PageState()

        detector_state = self.detector.get_page_state(image)
        # 将 YOLO 检测结果转为 orchestrator 的 PageState，保证接口一致
        page_state = PageState(
            has_order_button=detector_state.has_order_button,
            order_button_bbox=detector_state.order_button_bbox,
            has_classroom_link=detector_state.has_classroom_link,
            classroom_link_bbox=detector_state.classroom_link_bbox,
            order_count=detector_state.order_count,
            is_loading=detector_state.is_loading,
            is_success=detector_state.is_success,
            is_error=detector_state.is_error,
            is_empty=detector_state.is_empty,
        )

        # 使用过滤器稳定检测
        if page_state.has_order_button and page_state.order_button_bbox:
            self.order_filter.push(
                "order_button",
                0.9,  # 使用检测置信度
                page_state.order_button_bbox
            )

        if page_state.has_classroom_link and page_state.classroom_link_bbox:
            self.classroom_filter.push(
                "classroom_link",
                0.9,
                page_state.classroom_link_bbox
            )

        return page_state

    async def _ensure_stable_detection(self, target_class: str, filter_obj, attempts: int = 3):
        """通过重复检测获取稳定结果"""
        for _ in range(attempts):
            stable = filter_obj.get_stable(target_class)
            if stable:
                return stable
            screenshot_path = await self._take_screenshot()
            self._detect_page_state(screenshot_path)
        return filter_obj.get_stable(target_class)

    async def _click_order_button(self) -> bool:
        """点击接单按钮"""
        stable_detection = await self._ensure_stable_detection("order_button", self.order_filter)

        if stable_detection is None:
            return False

        x1, y1, x2, y2 = stable_detection.bbox
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        return await self.chrome_tools.click_element(center_x, center_y)

    async def _click_classroom_link(self) -> bool:
        """点击教室链接"""
        stable_detection = await self._ensure_stable_detection("classroom_link", self.classroom_filter)

        if stable_detection is None:
            return False

        x1, y1, x2, y2 = stable_detection.bbox
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        return await self.chrome_tools.click_element(center_x, center_y)

    async def _async_random_delay(self):
        """异步随机延迟，避免阻塞事件循环"""
        delay = random.uniform(self.config.min_delay, self.config.max_delay)
        await asyncio.sleep(delay)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息

        Returns:
            统计信息字典
        """
        stats = self.stats.copy()
        if stats["start_time"]:
            stats["duration"] = (datetime.now() - stats["start_time"]).total_seconds()
        return stats

    def get_state(self) -> str:
        """获取当前状态名称

        Returns:
            状态名称
        """
        return self.state_machine.current_state.name
