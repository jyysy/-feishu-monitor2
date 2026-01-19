"""
状态机模块测试用例

测试状态枚举、状态机、结果数据结构和页面状态。
"""

import pytest
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestStateEnum:
    """状态枚举测试类"""

    def test_state_values(self):
        """测试状态枚举值"""
        from feishu_orches.orchestrator.state import State

        # 确保所有状态都存在
        assert hasattr(State, 'IDLE')
        assert hasattr(State, 'MONITORING')
        assert hasattr(State, 'DETECTED')
        assert hasattr(State, 'ACCEPTING')
        assert hasattr(State, 'POST_ACCEPT')
        assert hasattr(State, 'ENTERING_CLASS')
        assert hasattr(State, 'ERROR_RECOVERY')
        assert hasattr(State, 'PAUSED')

    def test_state_auto_increment(self):
        """测试状态值自动递增"""
        from feishu_orches.orchestrator.state import State

        # 值应该从 1 开始递增
        assert State.IDLE.value == 1
        assert State.MONITORING.value == 2
        assert State.DETECTED.value == 3


class TestStateTransitions:
    """状态转换测试类"""

    def test_state_transitions_matrix_exists(self):
        """测试状态转换矩阵存在"""
        from feishu_orches.orchestrator.state import STATE_TRANSITIONS

        assert isinstance(STATE_TRANSITIONS, dict)

    def test_idle_transitions(self):
        """测试 IDLE 状态可转换到 MONITORING 和 PAUSED"""
        from feishu_orches.orchestrator.state import State, STATE_TRANSITIONS

        allowed = STATE_TRANSITIONS.get(State.IDLE, [])
        assert State.MONITORING in allowed
        assert State.PAUSED in allowed

    def test_monitoring_transitions(self):
        """测试 MONITORING 状态可转换到多个状态"""
        from feishu_orches.orchestrator.state import State, STATE_TRANSITIONS

        allowed = STATE_TRANSITIONS.get(State.MONITORING, [])
        assert State.DETECTED in allowed
        assert State.ERROR_RECOVERY in allowed
        assert State.PAUSED in allowed
        assert State.IDLE in allowed


class TestStateMachine:
    """状态机测试类"""

    def test_state_machine_init(self):
        """测试状态机初始化"""
        from feishu_orches.orchestrator.state import StateMachine

        sm = StateMachine()
        assert sm.current_state.name == "IDLE"

    def test_can_transition(self):
        """测试状态转换检查"""
        from feishu_orches.orchestrator.state import StateMachine, State

        sm = StateMachine()

        # 从 IDLE 可以转换到 MONITORING
        assert sm.can_transition(State.MONITORING) is True

        # 从 IDLE 不能直接转换到 ACCEPTING
        assert sm.can_transition(State.ACCEPTING) is False

    def test_transition_success(self):
        """测试成功状态转换"""
        from feishu_orches.orchestrator.state import StateMachine, State

        sm = StateMachine()
        result = sm.transition(State.MONITORING)

        assert result is True
        assert sm.current_state == State.MONITORING

    def test_transition_invalid(self):
        """测试无效状态转换"""
        from feishu_orches.orchestrator.state import StateMachine, State

        sm = StateMachine()
        result = sm.transition(State.ACCEPTING)  # 无效转换

        assert result is False
        assert sm.current_state.name == "IDLE"  # 状态不变

    def test_state_history(self):
        """测试状态历史记录"""
        from feishu_orches.orchestrator.state import StateMachine, State

        sm = StateMachine()
        sm.transition(State.MONITORING)
        sm.transition(State.DETECTED)

        history = sm.get_state_history()
        assert len(history) == 2
        assert history[0] == (State.IDLE, State.MONITORING)
        assert history[1] == (State.MONITORING, State.DETECTED)

    def test_reset(self):
        """测试状态机重置"""
        from feishu_orches.orchestrator.state import StateMachine, State

        sm = StateMachine()
        sm.transition(State.MONITORING)
        sm.transition(State.DETECTED)

        sm.reset()

        assert sm.current_state == State.IDLE
        assert len(sm.get_state_history()) == 0


class TestFeishuResult:
    """结果数据类测试类"""

    def test_feishu_result_creation(self):
        """测试 FeishuResult 创建"""
        from feishu_orches.orchestrator.result import FeishuResult

        result = FeishuResult(
            success=True,
            state="MONITORING",
            message="测试消息"
        )

        assert result.success is True
        assert result.state == "MONITORING"
        assert result.message == "测试消息"
        assert result.order_count == 0
        assert result.action_taken == "none"

    def test_feishu_result_to_dict(self):
        """测试 FeishuResult 转字典"""
        from feishu_orches.orchestrator.result import FeishuResult

        result = FeishuResult(
            success=True,
            state="DETECTED",
            message="检测到订单",
            order_count=5
        )

        d = result.to_dict()

        assert isinstance(d, dict)
        assert d["success"] is True
        assert d["state"] == "DETECTED"
        assert d["message"] == "检测到订单"
        assert d["order_count"] == 5

    def test_feishu_result_from_dict(self):
        """测试从字典创建 FeishuResult"""
        from feishu_orches.orchestrator.result import FeishuResult

        data = {
            "success": True,
            "state": "ACCEPTING",
            "message": "接单中",
            "order_count": 3
        }

        result = FeishuResult.from_dict(data)

        assert result.success is True
        assert result.state == "ACCEPTING"
        assert result.order_count == 3

    def test_feishu_result_defaults(self):
        """测试 FeishuResult 默认值"""
        from feishu_orches.orchestrator.result import FeishuResult

        result = FeishuResult(
            success=False,
            state="ERROR",
            message="错误"
        )

        assert result.screenshot_path is None
        assert result.annotated_image is None
        assert result.timestamp is not None
        assert isinstance(result.extras, dict)


class TestPageState:
    """页面状态测试类"""

    def test_page_state_creation(self):
        """测试 PageState 创建"""
        from feishu_orches.orchestrator.result import PageState

        state = PageState()

        assert state.has_order_button is False
        assert state.order_button_bbox is None
        assert state.has_classroom_link is False
        assert state.order_count == 0
        assert state.is_loading is False
        assert state.is_success is False
        assert state.is_error is False
        assert state.is_empty is False

    def test_page_state_has_work(self):
        """测试 has_work 方法"""
        from feishu_orches.orchestrator.result import PageState

        state = PageState()

        # 无订单时
        assert state.has_work() is False

        # 有订单但无按钮
        state.order_count = 5
        assert state.has_work() is False

        # 有订单且有按钮
        state.has_order_button = True
        assert state.has_work() is True

    def test_page_state_needs_recovery(self):
        """测试 needs_recovery 方法"""
        from feishu_orches.orchestrator.result import PageState

        state = PageState()

        # 正常状态
        assert state.needs_recovery() is False

        # 错误状态
        state.is_error = True
        assert state.needs_recovery() is True

    def test_page_state_to_dict(self):
        """测试 PageState 转字典"""
        from feishu_orches.orchestrator.result import PageState

        state = PageState()
        state.has_order_button = True
        state.order_count = 3

        d = state.to_dict()

        assert isinstance(d, dict)
        assert d["has_order_button"] is True
        assert d["order_count"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
