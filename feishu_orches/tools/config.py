"""
配置管理模块
"""
import os
from dotenv import load_dotenv


class Config:
    """配置管理类"""

    def __init__(self, env_file: str = ".env"):
        load_dotenv(env_file)

    @property
    def yolo_model(self) -> str:
        return os.getenv("FEISHU_YOLO_MODEL", "./model/feishu_buttons.pt")

    @property
    def detect_conf(self) -> float:
        return float(os.getenv("FEISHU_DETECT_CONF", "0.5"))

    @property
    def detect_iou(self) -> float:
        return float(os.getenv("FEISHU_DETECT_IOU", "0.45"))

    @property
    def device(self) -> str:
        return os.getenv("FEISHU_DEVICE", "cpu")

    @property
    def min_delay(self) -> float:
        return float(os.getenv("FEISHU_MIN_DELAY", "0"))

    @property
    def max_delay(self) -> float:
        return float(os.getenv("FEISHU_MAX_DELAY", "30"))

    @property
    def screenshots_dir(self) -> str:
        return os.getenv("FEISHU_SCREENSHOTS_DIR", "./screenshots")

    @property
    def debug_dir(self) -> str:
        return os.getenv("FEISHU_DEBUG_DIR", "./debug_detections")

    @property
    def logs_dir(self) -> str:
        return os.getenv("FEISHU_LOGS_DIR", "./logs")
