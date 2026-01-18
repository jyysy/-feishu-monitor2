"""
配置模块单元测试
"""
import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestConfig:
    """配置模块测试类"""

    def test_default_values(self):
        """测试默认配置值"""
        # 直接加载模块避免依赖问题
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        assert config.yolo_model == "./model/feishu_buttons.pt"
        assert config.detect_conf == 0.5
        assert config.detect_iou == 0.45
        assert config.device == "cpu"
        assert config.stability_history == 3
        assert config.stability_min_votes == 2
        assert config.realtime_enabled is True
        assert config.frame_rate_limit == 20
        assert config.min_delay == 0
        assert config.max_delay == 30
        assert config.web_host == "0.0.0.0"
        assert config.web_port == 8080

    def test_from_env_method_exists(self):
        """测试 from_env 类方法存在"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        assert hasattr(Config, 'from_env')
        assert callable(getattr(Config, 'from_env'))

    def test_validate_method_exists(self):
        """测试 validate 方法存在"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        assert hasattr(config, 'validate')
        assert callable(getattr(config, 'validate'))

    def test_to_dict_method_exists(self):
        """测试 to_dict 方法存在"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        assert hasattr(config, 'to_dict')
        assert callable(getattr(config, 'to_dict'))

    def test_to_dict_returns_dict(self):
        """测试 to_dict 返回字典"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        result = config.to_dict()
        assert isinstance(result, dict)
        assert "yolo_model" in result
        assert "detect_conf" in result
        assert "feishu_board_url" in result

    def test_validate_invalid_confidence(self):
        """测试验证无效的置信度"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        config.detect_conf = 1.5  # 无效值
        is_valid, errors = config.validate()
        assert is_valid is False
        assert len(errors) > 0
        assert any("置信度" in str(e) for e in errors)

    def test_validate_invalid_delay_range(self):
        """测试验证无效的延迟范围"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        config.min_delay = 10
        config.max_delay = 5  # 无效：max < min
        is_valid, errors = config.validate()
        assert is_valid is False
        assert any("延迟" in str(e) for e in errors)

    def test_validate_negative_delay(self):
        """测试验证负延迟"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        config.min_delay = -5
        is_valid, errors = config.validate()
        assert is_valid is False

    def test_validate_invalid_frame_rate(self):
        """测试验证无效的帧率"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "config",
            os.path.join(os.path.dirname(__file__), "..", "feishu_orches", "tools", "config.py")
        )
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        Config = config_module.Config

        config = Config()
        config.frame_rate_limit = 0
        is_valid, errors = config.validate()
        assert is_valid is False
        assert any("帧率" in str(e) for e in errors)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
