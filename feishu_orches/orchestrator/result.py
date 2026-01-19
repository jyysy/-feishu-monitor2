"""
结果处理模块

定义统一的返回结果和页面状态数据结构。
"""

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
        """转换为字典

        Returns:
            字典表示
        """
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
        """从字典创建

        Args:
            data: 字典数据

        Returns:
            FeishuResult 实例
        """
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
    """页面视觉状态

    描述当前页面的视觉检测结果。
    """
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
        """转换为字典

        Returns:
            字典表示
        """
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
        """是否有待处理工作

        Returns:
            是否有待处理工作
        """
        return self.order_count > 0 and self.has_order_button

    def needs_recovery(self) -> bool:
        """是否需要错误恢复

        Returns:
            是否需要错误恢复
        """
        return self.is_error or (self.is_loading and self.order_count == 0)
