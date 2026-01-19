"""
状态定义模块

定义系统状态枚举和状态机。
"""

from enum import Enum, auto
import logging

logger = logging.getLogger(__name__)


class State(Enum):
    """系统状态枚举"""
    IDLE = auto()           # 空闲，等待启动
    MONITORING = auto()     # 监控中，定期检查
    DETECTED = auto()       # 发现订单，准备接单
    ACCEPTING = auto()      # 正在接单
    POST_ACCEPT = auto()    # 接单后等待
    ENTERING_CLASS = auto() # 进入教室
    ERROR_RECOVERY = auto() # 错误恢复
    PAUSED = auto()         # 暂停


# 状态转换矩阵
STATE_TRANSITIONS = {
    State.IDLE: [State.MONITORING, State.PAUSED],
    State.MONITORING: [State.DETECTED, State.ERROR_RECOVERY, State.PAUSED, State.IDLE],
    State.DETECTED: [State.ACCEPTING, State.MONITORING, State.ERROR_RECOVERY],
    State.ACCEPTING: [State.POST_ACCEPT, State.ERROR_RECOVERY],
    State.POST_ACCEPT: [State.ENTERING_CLASS, State.MONITORING, State.ERROR_RECOVERY],
    State.ENTERING_CLASS: [State.MONITORING, State.ERROR_RECOVERY],
    State.ERROR_RECOVERY: [State.MONITORING, State.IDLE],
    State.PAUSED: [State.IDLE, State.MONITORING],
}


class StateMachine:
    """状态机

    管理系统的状态转换，支持状态历史记录和转换验证。
    """

    def __init__(self):
        self._current_state = State.IDLE
        self._state_history = []

    @property
    def current_state(self) -> State:
        """获取当前状态"""
        return self._current_state

    def can_transition(self, new_state: State) -> bool:
        """检查是否可以从当前状态转换到目标状态

        Args:
            new_state: 目标状态

        Returns:
            是否允许转换
        """
        allowed_states = STATE_TRANSITIONS.get(self._current_state, [])
        return new_state in allowed_states

    def transition(self, new_state: State) -> bool:
        """执行状态转换

        Args:
            new_state: 目标状态

        Returns:
            是否转换成功
        """
        if not self.can_transition(new_state):
            logger.warning(
                f"无效的状态转换: {self._current_state.name} -> {new_state.name}"
            )
            return False

        old_state = self._current_state
        self._current_state = new_state
        self._state_history.append((old_state, new_state))

        logger.info(f"状态转换: {old_state.name} -> {new_state.name}")

        return True

    def get_state_history(self) -> list:
        """获取状态转换历史

        Returns:
            状态转换历史记录列表
        """
        return self._state_history.copy()

    def reset(self):
        """重置状态机"""
        self._current_state = State.IDLE
        self._state_history.clear()
