"""
基础工作流类
"""


class BaseWorkflow:
    """工作流基类"""

    def __init__(self, name: str):
        self.name = name

    def execute(self, context: dict) -> dict:
        """执行工作流"""
        raise NotImplementedError
