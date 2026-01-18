"""
结果处理模块
"""


class PageState:
    """页面状态枚举"""
    LOADING = "loading"
    READY = "ready"
    NO_DATA = "no_data"
    ERROR = "error"


class FeishuResult:
    """飞书工单处理结果"""

    def __init__(self, success: bool, message: str = "", data: dict = None):
        self.success = success
        self.message = message
        self.data = data or {}

    @classmethod
    def ok(cls, message: str = "", data: dict = None):
        return cls(True, message, data)

    @classmethod
    def fail(cls, message: str = "", data: dict = None):
        return cls(False, message, data)
