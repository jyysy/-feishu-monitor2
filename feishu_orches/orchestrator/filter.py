"""稳定检测过滤器模块

通过多数投票机制过滤误检，提高检测稳定性。
"""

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

        # 如果指定了目标类别，优先返回该类别的稳定结果
        if target_class is not None:
            if class_counts.get(target_class, 0) < self.min_votes:
                return None
            avg_conf = sum(class_confidences[target_class]) / len(class_confidences[target_class])
            avg_bbox = self._average_bbox(class_bboxes[target_class])
            votes = class_counts[target_class]
            cls_name = target_class
        else:
            # 找到投票最多的类别
            most_common = max(class_counts.items(), key=lambda x: x[1])

            # 检查是否满足最小投票数
            if most_common[1] < self.min_votes:
                return None

            cls_name = most_common[0]
            avg_conf = sum(class_confidences[cls_name]) / len(class_confidences[cls_name])
            avg_bbox = self._average_bbox(class_bboxes[cls_name])
            votes = most_common[1]

        return StableDetection(
            class_name=cls_name,
            confidence=avg_conf,
            bbox=avg_bbox,
            votes=votes,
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
