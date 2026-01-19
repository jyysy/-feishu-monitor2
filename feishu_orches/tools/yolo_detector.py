"""
YOLO 目标检测工具

用于检测飞书工单页面中的关键元素（接单按钮、教室链接等）。
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
import cv2
import numpy as np

logger = __import__('logging').getLogger(__name__)


class DetectionClass(Enum):
    """检测类别枚举"""
    ORDER_BUTTON = "order_button"       # "接单"按钮
    CLASSROOM_LINK = "classroom_link"   # "教室链接"按钮
    ORDER_COUNT = "order_count"         # 待处理订单数量区域
    LOADING = "loading_spinner"         # 加载中动画
    SUCCESS = "success_toast"           # 操作成功提示
    ERROR = "error_dialog"              # 错误弹窗
    EMPTY = "empty_state"               # 空状态/无订单


@dataclass
class Detection:
    """检测结果"""
    class_name: str
    class_id: int
    confidence: float
    bbox: tuple  # (x1, y1, x2, y2)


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

    def has_work(self) -> bool:
        """是否有待处理工作"""
        return self.order_count > 0 and self.has_order_button

    def needs_recovery(self) -> bool:
        """是否需要恢复/重试"""
        return self.is_error


class YOLODetector:
    """YOLOv8 检测器

    用于检测飞书工单页面中的关键元素。
    """

    # 类别名称映射（索引到名称）
    CLASS_NAMES = {
        0: "order_button",
        1: "classroom_link",
        2: "order_count",
        3: "loading_spinner",
        4: "success_toast",
        5: "error_dialog",
        6: "empty_state",
    }

    def __init__(
        self,
        model_path: str = "./model/feishu_buttons.pt",
        conf_threshold: float = 0.5,
        iou_threshold: float = 0.45,
        device: str = "cpu",
        allow_mock: bool = True
    ):
        """初始化检测器

        Args:
            model_path: 模型文件路径
            conf_threshold: 置信度阈值
            iou_threshold: IOU 阈值
            device: 推理设备 (cpu/cuda:0)
            allow_mock: 模型不可用时是否允许进入模拟模式
        """
        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.device = device
        self.allow_mock = allow_mock
        self.model = None
        self.model_error: Optional[str] = None
        self.class_names = self.CLASS_NAMES
        self._load_model()

    def _load_model(self):
        """加载 YOLOv8 模型"""
        if not self.model_path.exists():
            self.model_error = f"YOLOv8 模型文件不存在: {self.model_path}"
            logger.warning(self.model_error)
            if not self.allow_mock:
                raise FileNotFoundError(self.model_error)
            logger.warning("将使用模拟检测模式")
            return

        try:
            from ultralytics import YOLO
            self.model = YOLO(str(self.model_path))
            # 如果模型中包含类别名称，则使用模型自带名称
            model_names = getattr(self.model, "names", None)
            if isinstance(model_names, dict) and model_names:
                self.class_names = {int(k): v for k, v in model_names.items()}
            logger.info(f"YOLOv8 模型已加载: {self.model_path}")
        except Exception as e:
            self.model_error = str(e)
            logger.warning(f"YOLOv8 模型加载失败: {e}")
            if not self.allow_mock:
                raise
            logger.warning("将使用模拟检测模式")
            self.model = None

    def detect(self, image_path: str) -> List[Detection]:
        """检测图像中的目标

        Args:
            image_path: 图像文件路径

        Returns:
            检测结果列表
        """
        if not os.path.exists(image_path):
            logger.error(f"图像文件不存在: {image_path}")
            return []

        image = cv2.imread(image_path)
        if image is None:
            logger.error(f"无法读取图像: {image_path}")
            return []

        return self.detect_image(image)

    def detect_image(self, image: np.ndarray) -> List[Detection]:
        """检测图像中的目标

        Args:
            image: OpenCV 图像 (BGR 格式)

        Returns:
            检测结果列表
        """
        if not isinstance(image, np.ndarray):
            logger.error("detect_image 期望 numpy.ndarray 作为输入")
            return []

        # 统一转为 BGR 三通道
        if image.ndim == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        if image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)

        if self.model is None:
            if not self.allow_mock:
                logger.error("YOLO 模型不可用且未启用模拟模式")
                return []
            return self._mock_detect(image)

        # 转换为 RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # YOLOv8 推理
        results = self.model.predict(
            image_rgb,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            device=self.device,
            verbose=False
        )

        # 解析结果
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # 获取边界框
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()
                bbox = (int(x1), int(y1), int(x2), int(y2))

                # 获取类别
                class_id = int(box.cls[0].cpu().numpy())
                class_name = self.class_names.get(class_id, f"unknown_{class_id}")

                # 获取置信度
                confidence = float(box.conf[0].cpu().numpy())

                detections.append(Detection(
                    class_name=class_name,
                    class_id=class_id,
                    confidence=confidence,
                    bbox=bbox
                ))

        logger.debug(f"检测到 {len(detections)} 个目标")
        return detections

    def _mock_detect(self, image: np.ndarray) -> List[Detection]:
        """模拟检测（用于开发测试）

        当模型未加载时，返回模拟检测结果。
        """
        import random

        # 随机返回一些模拟结果用于测试
        detections = []

        # 模拟检测到接单按钮
        if random.random() > 0.5:
            h, w = image.shape[:2]
            detections.append(Detection(
                class_name="order_button",
                class_id=0,
                confidence=0.85,
                bbox=(w // 2 - 50, h - 100, w // 2 + 50, h - 60)
            ))

        # 模拟检测到订单数量
        if random.random() > 0.7:
            detections.append(Detection(
                class_name="order_count",
                class_id=2,
                confidence=0.92,
                bbox=(100, 50, 200, 80)
            ))

        return detections

    def get_page_state(self, image: np.ndarray) -> PageState:
        """获取页面视觉状态

        Args:
            image: OpenCV 图像

        Returns:
            PageState: 页面状态
        """
        detections = self.detect_image(image)
        state = PageState()

        for det in detections:
            if det.class_name == "order_button":
                state.has_order_button = True
                state.order_button_bbox = det.bbox
            elif det.class_name == "classroom_link":
                state.has_classroom_link = True
                state.classroom_link_bbox = det.bbox
            elif det.class_name == "order_count":
                # 后续通过 OCR 或其他方式解析具体数量
                state.order_count = 1  # 简化处理
            elif det.class_name == "loading_spinner":
                state.is_loading = True
            elif det.class_name == "success_toast":
                state.is_success = True
            elif det.class_name == "error_dialog":
                state.is_error = True
            elif det.class_name == "empty_state":
                state.is_empty = True

        return state

    def annotate_image(
        self,
        image: np.ndarray,
        detections: List[Detection],
        save_path: Optional[str] = None
    ) -> np.ndarray:
        """在图像上标注检测结果

        Args:
            image: OpenCV 图像
            detections: 检测结果列表
            save_path: 保存路径，为 None 则不保存

        Returns:
            标注后的图像
        """
        annotated = image.copy()

        for det in detections:
            x1, y1, x2, y2 = det.bbox

            # 根据类别设置颜色
            colors = {
                "order_button": (255, 0, 0),      # 蓝色
                "classroom_link": (0, 255, 0),   # 绿色
                "order_count": (0, 255, 255),    # 黄色
                "loading_spinner": (128, 128, 128),  # 灰色
                "success_toast": (0, 255, 0),    # 绿色
                "error_dialog": (0, 0, 255),     # 红色
                "empty_state": (128, 128, 128),  # 灰色
            }
            color = colors.get(det.class_name, (255, 255, 255))

            # 绘制边界框
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

            # 绘制标签
            label = f"{det.class_name}: {det.confidence:.2f}"
            cv2.putText(
                annotated, label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, color, 2
            )

        if save_path:
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(save_path, annotated)
            logger.debug(f"标注图像已保存: {save_path}")

        return annotated

    def is_available(self) -> bool:
        """检查检测器是否可用"""
        return self.model is not None
