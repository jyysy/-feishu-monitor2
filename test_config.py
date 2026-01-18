#!/usr/bin/env python
"""
配置模块测试脚本
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from feishu_orches.tools.config import Config


def test_default_config():
    """测试默认配置"""
    print("=== 测试默认配置 ===")
    config = Config()
    print(f"  YOLO模型: {config.yolo_model}")
    print(f"  检测置信度: {config.detect_conf}")
    print(f"  帧率限制: {config.frame_rate_limit}")
    print(f"  延迟范围: {config.min_delay}-{config.max_delay}秒")
    assert config.yolo_model == "./model/feishu_buttons.pt"
    assert config.detect_conf == 0.5
    assert config.frame_rate_limit == 20
    print("  [通过] 默认配置正确\n")


def test_from_env():
    """测试从环境变量加载配置"""
    print("=== 测试从环境变量加载配置 ===")
    config = Config.from_env()
    print(f"  加载的配置项数: {len(config.to_dict())}")
    print("  [通过] 配置加载成功\n")


def test_validate():
    """测试配置验证"""
    print("=== 测试配置验证 ===")
    config = Config()

    # 测试有效配置
    is_valid, errors = config.validate()
    print(f"  默认配置验证结果: {'通过' if is_valid else '失败'}")
    if errors:
        print(f"  错误信息: {errors}")

    # 测试无效置信度
    config.detect_conf = 1.5
    is_valid, errors = config.validate()
    print(f"  无效置信度验证结果: {'通过' if not is_valid else '失败'}")
    assert not is_valid, "应该检测到无效的置信度"
    print(f"  预期错误: {errors[0]}")

    # 测试无效延迟范围
    config = Config()
    config.min_delay = 10
    config.max_delay = 5
    is_valid, errors = config.validate()
    print(f"  无效延迟范围验证结果: {'通过' if not is_valid else '失败'}")
    assert not is_valid, "应该检测到无效的延迟范围"
    print("  [通过] 配置验证功能正常\n")


def test_to_dict():
    """测试配置转字典"""
    print("=== 测试配置转字典 ===")
    config = Config()
    config_dict = config.to_dict()
    print(f"  配置项数: {len(config_dict)}")
    print(f"  包含 feishu_board_url: {'feishu_board_url' in config_dict}")
    assert 'yolo_model' in config_dict
    assert 'detect_conf' in config_dict
    assert 'feishu_board_url' in config_dict
    print("  [通过] to_dict 功能正常\n")


def test_directory_creation():
    """测试目录自动创建"""
    print("=== 测试目录自动创建 ===")
    import tempfile
    import shutil

    # 在临时目录测试
    temp_dir = tempfile.mkdtemp()
    try:
        test_screenshots = os.path.join(temp_dir, "test_screenshots")
        config = Config(screenshots_dir=test_screenshots)
        assert os.path.exists(test_screenshots), "目录应该被自动创建"
        print(f"  目录创建成功: {test_screenshots}")
        print("  [通过] 目录自动创建功能正常\n")
    finally:
        shutil.rmtree(temp_dir)


def main():
    print("配置模块测试\n" + "=" * 50 + "\n")

    test_default_config()
    test_from_env()
    test_validate()
    test_to_dict()
    test_directory_creation()

    print("=" * 50)
    print("所有测试通过!")


if __name__ == "__main__":
    main()
