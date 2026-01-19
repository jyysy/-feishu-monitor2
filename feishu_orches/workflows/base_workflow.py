"""
工作流基类

所有工作流的基类，定义统一的接口和行为。
"""

from abc import ABC, abstractmethod
from typing import Optional
from feishu_orches.orchestrator.result import FeishuResult, PageState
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
        # 子类应在初始化完自己的属性后调用 reset()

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
