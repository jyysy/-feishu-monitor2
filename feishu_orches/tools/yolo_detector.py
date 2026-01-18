"""
YOLO 目标检测工具
"""
from ultralytics import YOLO


class YOLODetector:
    """YOLO 按钮检测器"""

    def __init__(self, model_path: str, conf: float = 0.5):
        self.model = YOLO(model_path)
        self.conf = conf

    def detect(self, image_path: str) -> list:
        """检测图片中的目标"""
        results = self.model(image_path, conf=self.conf)
        return results

    def detect_from_array(self, image_array) -> list:
        """从数组检测目标"""
        pass
