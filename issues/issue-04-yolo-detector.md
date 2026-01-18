# Issue #4: 视觉检测模块（YOLO）

## 概述

实现基于 YOLOv8 的视觉检测模块，包括检测器类和稳定检测过滤器。

## 任务列表

### 4.1 创建 `orchestrator/filter.py`

稳定检测过滤器，使用多数投票机制过滤误检。

```python
# orchestrator/filter.py

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import numpy as np


@dataclass
class DetectionResult:
    """单次检测结果"""
    class_name: str
    class_id: int
    confidence: float
    bbox: tuple  # (x1, y1, x2, y2)


@dataclass
class StableDetection:
    """稳定检测结果（经过投票过滤）"""
    class_name: str
    confidence: float
    bbox: tuple  # (x1, y1, x2, y2)
    votes: int  # 投票数
    total_history: int  # 历史总数


class StabilityFilter:
    """多数投票稳定检测过滤器

    通过多次检测结果的多数投票，过滤误检，提高检测稳定性。
    """

    def __init__(self, history_size: int = 3, min_votes: int = 2):
        """初始化过滤器

        Args:
            history_size: 历史记录大小
            min_votes: 最小投票数
        """
        self.history_size = history_size
        self.min_votes = min_votes
        self.history: List[Dict[str, Any]] = []

    def push(self, class_name: str, confidence: float, bbox: tuple):
        """添加检测结果

        Args:
            class_name: 类别名称
            confidence: 置信度
            bbox: 边界框
        """
        self.history.append({
            "class": class_name,
            "conf": confidence,
            "bbox": bbox
        })
        # 保持历史记录在指定大小内
        if len(self.history) > self.history_size:
            self.history.pop(0)

    def get_stable(self, target_class: Optional[str] = None) -> Optional[StableDetection]:
        """获取稳定的检测结果

        Args:
            target_class: 目标类别，为 None 则返回所有类别的最稳定结果

        Returns:
            稳定检测结果或 None
        """
        if len(self.history) < self.min_votes:
            return None

        # 按类别分组统计
        class_counts = {}
        class_confidences = {}
        class_bboxes = {}

        for h in self.history:
            cls = h["class"]
            class_counts[cls] = class_counts.get(cls, 0) + 1

            if cls not in class_confidences:
                class_confidences[cls] = []
                class_bboxes[cls] = []

            class_confidences[cls].append(h["conf"])
            class_bboxes[cls].append(h["bbox"])

        # 找到投票最多的类别
        most_common = max(class_counts.items(), key=lambda x: x[1])

        # 检查是否满足最小投票数
        if most_common[1] < self.min_votes:
            return None

        # 如果指定了目标类别，检查是否是目标类别
        if target_class is not None and most_common[0] != target_class:
            return None

        # 计算该类别的平均置信度和平均边界框
        avg_conf = sum(class_confidences[most_common[0]]) / len(class_confidences[most_common[0]])
        avg_bbox = self._average_bbox(class_bboxes[most_common[0]])

        return StableDetection(
            class_name=most_common[0],
            confidence=avg_conf,
            bbox=avg_bbox,
            votes=most_common[1],
            total_history=len(self.history)
        )

    def get_all_stable(self) -> Dict[str, StableDetection]:
        """获取所有类别的稳定检测结果

        Returns:
            类别名称到稳定检测结果的映射
        """
        result = {}
        if len(self.history) < self.min_votes:
            return result

        # 按类别分组
        class_data = {}
        for h in self.history:
            cls = h["class"]
            if cls not in class_data:
                class_data[cls] = {"confidences": [], "bboxes": [], "count": 0}
            class_data[cls]["confidences"].append(h["conf"])
            class_data[cls]["bboxes"].append(h["bbox"])
            class_data[cls]["count"] += 1

        # 对每个类别进行投票
        for cls, data in class_data.items():
            if data["count"] >= self.min_votes:
                avg_conf = sum(data["confidences"]) / len(data["confidences"])
                avg_bbox = self._average_bbox(data["bboxes"])
                result[cls] = StableDetection(
                    class_name=cls,
                    confidence=avg_conf,
                    bbox=avg_bbox,
                    votes=data["count"],
                    total_history=len(self.history)
                )

        return result

    def _average_bbox(self, bboxes: List[tuple]) -> tuple:
        """计算平均边界框

        Args:
            bboxes: 边界框列表，每个为 (x1, y1, x2, y2)

        Returns:
            平均边界框
        """
        if not bboxes:
            return (0, 0, 0, 0)

        return tuple(int(np.mean([b[i] for b in bboxes])) for i in range(4))

    def reset(self):
        """重置过滤器"""
        self.history.clear()

    def get_history_size(self) -> int:
        """获取当前历史记录大小"""
        return len(self.history)
```

### 4.2 创建 `tools/yolo_detector.py`

YOLOv8 检测器封装。

```python
# tools/yolo_detector.py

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
        device: str = "cpu"
    ):
        """初始化检测器

        Args:
            model_path: 模型文件路径
            conf_threshold: 置信度阈值
            iou_threshold: IOU 阈值
            device: 推理设备 (cpu/cuda:0)
        """
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.device = device
        self.model = None
        self._load_model()

    def _load_model(self):
        """加载 YOLOv8 模型"""
        try:
            from ultralytics import YOLO
            self.model = YOLO(self.model_path)
            logger.info(f"YOLOv8 模型已加载: {self.model_path}")
        except Exception as e:
            logger.warning(f"YOLOv8 模型加载失败: {e}")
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
        if self.model is None:
            # 模拟检测模式（用于开发测试）
            return self._mock_detect(image)

        # 转换为 RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # YOLOv8 推理
        results = self.model(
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
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                bbox = (int(x1), int(y1), int(x2), int(y2))

                # 获取类别
                class_id = int(box.cls[0].cpu().numpy())
                class_name = self.CLASS_NAMES.get(class_id, f"unknown_{class_id}")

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
```

### 4.3 创建数据集目录结构

```
model/
├── dataset/
│   ├── images/
│   │   ├── train/      # 训练集
│   │   ├── val/        # 验证集
│   │   └── test/       # 测试集
│   └── labels/
│       ├── train/      # 训练集标签
│       ├── val/        # 验证集标签
│       └── test/       # 测试集标签
├── feishu_buttons.pt   # 训练后的模型
└── data.yaml           # 数据集配置
```

### 4.4 编写测试用例

创建 `test/test_yolo_detector.py`，编写单元测试和集成测试：

```python
# test/test_yolo_detector.py

import pytest
import numpy as np
import cv2
import tempfile
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestStabilityFilter:
    """稳定检测过滤器测试类"""

    def test_filter_initialization(self):
        """测试过滤器初始化"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=5, min_votes=3)
        assert f.history_size == 5
        assert f.min_votes == 3
        assert f.get_history_size() == 0

    def test_filter_push(self):
        """测试过滤器添加检测结果"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=3, min_votes=2)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("order_button", 0.85, (12, 22, 32, 42))
        f.push("order_button", 0.95, (11, 21, 31, 41))

        assert f.get_history_size() == 3

    def test_filter_get_stable_single_class(self):
        """测试单类别稳定检测"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=3, min_votes=2)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("order_button", 0.85, (12, 22, 32, 42))
        f.push("order_button", 0.95, (11, 21, 31, 41))

        stable = f.get_stable("order_button")

        assert stable is not None
        assert stable.class_name == "order_button"
        assert stable.votes == 3
        assert 0.85 < stable.confidence < 0.95  # 平均值

    def test_filter_get_stable_multiple_classes(self):
        """测试多类别投票"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=5, min_votes=2)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("classroom_link", 0.8, (50, 60, 70, 80))
        f.push("order_button", 0.85, (12, 22, 32, 42))
        f.push("classroom_link", 0.75, (52, 62, 72, 82))

        # 获取 order_button 的稳定检测
        stable = f.get_stable("order_button")
        assert stable is not None
        assert stable.votes == 2

        # 获取 classroom_link 的稳定检测
        stable2 = f.get_stable("classroom_link")
        assert stable2 is not None
        assert stable2.votes == 2

    def test_filter_not_enough_votes(self):
        """测试投票数不足"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=5, min_votes=3)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("order_button", 0.85, (12, 22, 32, 42))

        stable = f.get_stable("order_button")
        assert stable is None  # 投票数不足

    def test_filter_reset(self):
        """测试过滤器重置"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=5, min_votes=2)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("order_button", 0.85, (12, 22, 32, 42))

        f.reset()

        assert f.get_history_size() == 0

    def test_filter_average_bbox(self):
        """测试平均边界框计算"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter()
        bboxes = [(10, 20, 30, 40), (14, 24, 34, 44), (12, 22, 32, 42)]
        avg = f._average_bbox(bboxes)

        # 平均值: (10+14+12)/3 = 12, (20+24+22)/3 = 22, 等
        assert avg[0] == 12
        assert avg[1] == 22
        assert avg[2] == 32
        assert avg[3] == 42


class TestYOLODetector:
    """YOLO 检测器测试类"""

    def test_detector_init(self):
        """测试检测器初始化"""
        from feishu_orches.tools.yolo_detector import YOLODetector

        detector = YOLODetector()
        # 模型加载可能失败（模拟模式）
        assert hasattr(detector, 'detect')
        assert hasattr(detector, 'detect_image')
        assert hasattr(detector, 'get_page_state')
        assert hasattr(detector, 'annotate_image')

    def test_detector_class_names(self):
        """测试检测类别名称映射"""
        from feishu_orches.tools.yolo_detector import YOLODetector

        detector = YOLODetector()
        assert detector.CLASS_NAMES[0] == "order_button"
        assert detector.CLASS_NAMES[1] == "classroom_link"
        assert detector.CLASS_NAMES[2] == "order_count"

    def test_detect_image_with_numpy_array(self):
        """测试使用 numpy 数组检测"""
        from feishu_orches.tools.yolo_detector import YOLODetector

        detector = YOLODetector()
        # 创建测试图像（空白图像）
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        detections = detector.detect_image(image)
        # 模拟模式下可能返回随机检测结果
        assert isinstance(detections, list)

    def test_get_page_state(self):
        """测试获取页面状态"""
        from feishu_orches.tools.yolo_detector import YOLODetector

        detector = YOLODetector()
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        state = detector.get_page_state(image)

        assert hasattr(state, 'has_order_button')
        assert hasattr(state, 'has_classroom_link')
        assert hasattr(state, 'order_count')
        assert hasattr(state, 'is_loading')
        assert hasattr(state, 'is_empty')

    def test_annotate_image(self):
        """测试图像标注"""
        from feishu_orches.tools.yolo_detector import YOLODetector, Detection

        detector = YOLODetector()
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        # 创建测试检测结果
        detections = [
            Detection(
                class_name="order_button",
                class_id=0,
                confidence=0.9,
                bbox=(100, 100, 200, 150)
            )
        ]

        # 标注图像
        annotated = detector.annotate_image(image, detections)

        # 确保图像尺寸相同
        assert annotated.shape == image.shape

    def test_annotate_image_with_save(self):
        """测试图像标注并保存"""
        from feishu_orches.tools.yolo_detector import YOLODetector, Detection

        detector = YOLODetector()
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        detections = [
            Detection(
                class_name="order_button",
                class_id=0,
                confidence=0.9,
                bbox=(100, 100, 200, 150)
            )
        ]

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            save_path = f.name

        try:
            detector.annotate_image(image, detections, save_path=save_path)
            assert os.path.exists(save_path)
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)


class TestDetectionClasses:
    """检测相关类测试"""

    def test_detection_dataclass(self):
        """测试 Detection 数据类"""
        from feishu_orches.tools.yolo_detector import Detection

        d = Detection(
            class_name="order_button",
            class_id=0,
            confidence=0.9,
            bbox=(10, 20, 30, 40)
        )

        assert d.class_name == "order_button"
        assert d.class_id == 0
        assert d.confidence == 0.9
        assert d.bbox == (10, 20, 30, 40)

    def test_page_state_has_work(self):
        """测试 PageState.has_work() 方法"""
        from feishu_orches.tools.yolo_detector import PageState

        state = PageState()
        assert state.has_work() is False

        state.order_count = 1
        state.has_order_button = False
        assert state.has_work() is False

        state.order_count = 1
        state.has_order_button = True
        assert state.has_work() is True

    def test_page_state_needs_recovery(self):
        """测试 PageState.needs_recovery() 方法"""
        from feishu_orches.tools.yolo_detector import PageState

        state = PageState()
        assert state.needs_recovery() is False

        state.is_error = True
        assert state.needs_recovery() is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

### 4.5 运行测试

```bash
# 运行所有测试
pytest test/test_yolo_detector.py -v

# 运行并检查覆盖率
pytest test/test_yolo_detector.py --cov=feishu_orches.tools --cov-report=html

# 运行稳定性过滤器专项测试
pytest test/test_yolo_detector.py::TestStabilityFilter -v
```

## 验收标准

- [ ] `orchestrator/filter.py` 实现稳定检测过滤器
- [ ] `tools/yolo_detector.py` 实现 YOLOv8 检测器
- [ ] 检测器支持图像文件和原始图像两种输入
- [ ] 实现 `annotate_image()` 方法用于调试
- [ ] 创建数据集标注目录结构
- [ ] 支持模拟检测模式（开发测试用）
- [ ] 单元测试覆盖率达到 80% 以上
- [ ] 稳定性过滤器投票机制正确工作

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第4章
- Issue #8: YOLO模型训练与测试

## 依赖

- Issue #1: 项目基础结构搭建
- Issue #2: 配置管理模块

## 预计工时

6 小时
