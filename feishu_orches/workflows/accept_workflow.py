"""
接单工作流
"""
from .base_workflow import BaseWorkflow


class AcceptWorkflow(BaseWorkflow):
    """接单工作流"""

    def __init__(self):
        super().__init__("accept")

    def execute(self, context: dict) -> dict:
        """执行接单逻辑"""
        pass
