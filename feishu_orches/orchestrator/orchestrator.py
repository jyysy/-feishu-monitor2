"""
核心调度器模块
"""
from .state import State
from .result import FeishuResult


class FeishuOrchestrator:
    """飞书工单处理调度器"""

    def __init__(self, config):
        self.config = config
        self.current_state = State.INIT

    def run(self):
        """运行主循环"""
        pass

    def transition(self, new_state: str):
        """状态转换"""
        pass
