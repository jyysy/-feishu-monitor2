"""
配置管理模块

提供统一的配置管理，支持从环境变量读取配置，提供默认值和类型转换功能。
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional, Union
from dataclasses import dataclass, field


@dataclass
class Config:
    """飞书自动接单系统配置类"""

    # ============ YOLO 模型配置 ============
    yolo_model: str = "./model/feishu_buttons.pt"
    detect_conf: float = 0.5
    detect_iou: float = 0.45
    device: str = "cpu"
    yolo_allow_mock: bool = True  # 允许在模型缺失时使用模拟检测

    # ============ 稳定检测配置 ============
    stability_history: int = 3
    stability_min_votes: int = 2

    # ============ 实时监控配置 ============
    realtime_enabled: bool = True
    frame_rate_limit: int = 20
    min_delay: float = 0
    max_delay: float = 30

    # ============ Web服务配置 (可选) ============
    web_host: str = "0.0.0.0"
    web_port: int = 8080

    # ============ 路径配置 ============
    screenshots_dir: str = "./screenshots"
    debug_dir: str = "./debug_detections"
    logs_dir: str = "./logs"

    # ============ 飞书看板配置 ============
    feishu_board_url: str = (
        "https://khi-tech.feishu.cn/base/OMlybJU6iaXdC1sdSLCcjdWLnld"
        "?table=tblJXtptiag6Bc5w&view=vewBks9ypZ"
    )

    def __post_init__(self):
        """初始化后处理"""
        # 确保路径存在
        self.screenshots_dir = self._ensure_dir(self.screenshots_dir)
        self.debug_dir = self._ensure_dir(self.debug_dir)
        self.logs_dir = self._ensure_dir(self.logs_dir)

    def _ensure_dir(self, path: str) -> str:
        """确保目录存在"""
        Path(path).mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "Config":
        """从环境变量加载配置

        Args:
            env_file: .env 文件路径，默认查找项目根目录

        Returns:
            Config 实例
        """
        if env_file is None:
            env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

        if os.path.exists(env_file):
            load_dotenv(env_file)

        def get_env(key: str, default, type_cast=None):
            value = os.getenv(key)
            if value is None:
                return default
            if type_cast is not None:
                try:
                    return type_cast(value)
                except (ValueError, TypeError):
                    return default
            return value

        return cls(
            yolo_model=get_env("FEISHU_YOLO_MODEL", cls().yolo_model),
            detect_conf=get_env("FEISHU_DETECT_CONF", cls().detect_conf, float),
            detect_iou=get_env("FEISHU_DETECT_IOU", cls().detect_iou, float),
            device=get_env("FEISHU_DEVICE", cls().device),
            yolo_allow_mock=get_env("FEISHU_YOLO_ALLOW_MOCK", cls().yolo_allow_mock, lambda x: x.lower() == "true"),
            stability_history=get_env("FEISHU_STABILITY_HISTORY", cls().stability_history, int),
            stability_min_votes=get_env("FEISHU_STABILITY_MIN", cls().stability_min_votes, int),
            realtime_enabled=get_env("FEISHU_REALTIME_ENABLED", cls().realtime_enabled, lambda x: x.lower() == "true"),
            frame_rate_limit=get_env("FEISHU_FRAME_RATE_LIMIT", cls().frame_rate_limit, int),
            min_delay=get_env("FEISHU_MIN_DELAY", cls().min_delay, float),
            max_delay=get_env("FEISHU_MAX_DELAY", cls().max_delay, float),
            web_host=get_env("FEISHU_WEB_HOST", cls().web_host),
            web_port=get_env("FEISHU_WEB_PORT", cls().web_port, int),
            screenshots_dir=get_env("FEISHU_SCREENSHOTS_DIR", cls().screenshots_dir),
            debug_dir=get_env("FEISHU_DEBUG_DIR", cls().debug_dir),
            logs_dir=get_env("FEISHU_LOGS_DIR", cls().logs_dir),
        )

    def validate(self) -> tuple[bool, list[str]]:
        """验证配置有效性

        Returns:
            (is_valid, error_messages)
        """
        errors = []

        # 检查模型文件是否存在
        if not os.path.exists(self.yolo_model):
            errors.append(f"YOLO模型文件不存在: {self.yolo_model}")

        # 检查检测置信度范围
        if not 0 < self.detect_conf <= 1:
            errors.append(f"检测置信度无效: {self.detect_conf}，应在 0-1 之间")

        # 检查检测 IOU 范围
        if not 0 < self.detect_iou <= 1:
            errors.append(f"检测 IOU 无效: {self.detect_iou}，应在 0-1 之间")

        # 检查延迟范围
        if self.min_delay < 0:
            errors.append(f"最小延迟不能为负: {self.min_delay}")
        if self.max_delay < self.min_delay:
            errors.append(f"最大延迟({self.max_delay})必须大于最小延迟({self.min_delay})")

        # 检查帧率限制
        if self.frame_rate_limit <= 0:
            errors.append(f"帧率限制必须大于0: {self.frame_rate_limit}")

        return len(errors) == 0, errors

    def to_dict(self) -> dict:
        """将配置转换为字典"""
        return {
            "yolo_model": self.yolo_model,
            "detect_conf": self.detect_conf,
            "detect_iou": self.detect_iou,
            "device": self.device,
            "yolo_allow_mock": self.yolo_allow_mock,
            "stability_history": self.stability_history,
            "stability_min_votes": self.stability_min_votes,
            "realtime_enabled": self.realtime_enabled,
            "frame_rate_limit": self.frame_rate_limit,
            "min_delay": self.min_delay,
            "max_delay": self.max_delay,
            "web_host": self.web_host,
            "web_port": self.web_port,
            "screenshots_dir": self.screenshots_dir,
            "debug_dir": self.debug_dir,
            "logs_dir": self.logs_dir,
            "feishu_board_url": self.feishu_board_url,
        }
