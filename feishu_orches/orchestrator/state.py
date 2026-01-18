"""
状态定义模块
"""


class State:
    """飞书工单处理状态枚举"""
    INIT = "init"
    MONITORING = "monitoring"
    ACCEPTING = "accepting"
    ENTERING = "entering"
    COMPLETED = "completed"
    ERROR = "error"
