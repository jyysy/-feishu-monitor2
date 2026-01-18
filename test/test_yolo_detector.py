"""
YOLO 检测器测试模块
"""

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

    def test_get_all_stable(self):
        """测试获取所有类别稳定检测结果"""
        from feishu_orches.orchestrator.filter import StabilityFilter

        f = StabilityFilter(history_size=5, min_votes=2)
        f.push("order_button", 0.9, (10, 20, 30, 40))
        f.push("order_button", 0.85, (12, 22, 32, 42))
        f.push("classroom_link", 0.8, (50, 60, 70, 80))
        f.push("classroom_link", 0.75, (52, 62, 72, 82))

        all_stable = f.get_all_stable()

        assert "order_button" in all_stable
        assert "classroom_link" in all_stable
        assert all_stable["order_button"].votes == 2
        assert all_stable["classroom_link"].votes == 2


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

    def test_is_available(self):
        """测试检测器可用性检查"""
        from feishu_orches.tools.yolo_detector import YOLODetector

        detector = YOLODetector()
        # 在没有模型的情况下应该返回 False
        assert isinstance(detector.is_available(), bool)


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

    def test_page_state_defaults(self):
        """测试 PageState 默认值"""
        from feishu_orches.tools.yolo_detector import PageState

        state = PageState()

        assert state.has_order_button is False
        assert state.order_button_bbox is None
        assert state.has_classroom_link is False
        assert state.classroom_link_bbox is None
        assert state.order_count == 0
        assert state.is_loading is False
        assert state.is_success is False
        assert state.is_error is False
        assert state.is_empty is False


class TestDetectionClassEnum:
    """检测类别枚举测试"""

    def test_detection_class_values(self):
        """测试检测类别枚举值"""
        from feishu_orches.tools.yolo_detector import DetectionClass

        assert DetectionClass.ORDER_BUTTON.value == "order_button"
        assert DetectionClass.CLASSROOM_LINK.value == "classroom_link"
        assert DetectionClass.ORDER_COUNT.value == "order_count"
        assert DetectionClass.LOADING.value == "loading_spinner"
        assert DetectionClass.SUCCESS.value == "success_toast"
        assert DetectionClass.ERROR.value == "error_dialog"
        assert DetectionClass.EMPTY.value == "empty_state"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
