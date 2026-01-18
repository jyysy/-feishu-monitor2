"""
进入教室工作流
"""
from .base_workflow import BaseWorkflow


class EnterWorkflow(BaseWorkflow):
    """进入电子教室工作流"""

    def __init__(self):
        super().__init__("enter")

    def execute(self, context: dict) -> dict:
        """执行进入教室逻辑"""
        pass
