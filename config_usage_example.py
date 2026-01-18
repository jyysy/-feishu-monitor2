#!/usr/bin/env python
"""
配置使用示例

演示如何从环境变量加载配置并验证配置有效性。
"""
import sys
import os

# 确保项目根目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from feishu_orches.tools import Config


def main():
    """配置使用示例"""
    print("=" * 50)
    print("配置使用示例")
    print("=" * 50)

    # 从环境变量加载配置
    config = Config.from_env()

    # 验证配置
    is_valid, errors = config.validate()
    if not is_valid:
        print("\n配置验证失败:")
        for error in errors:
            print(f"  - {error}")
        return False

    print("\n配置验证通过!")
    print(f"\n核心配置项:")
    print(f"  - 模型路径: {config.yolo_model}")
    print(f"  - 检测置信度: {config.detect_conf}")
    print(f"  - 检测 IOU: {config.detect_iou}")
    print(f"  - 设备: {config.device}")
    print(f"  - 帧率限制: {config.frame_rate_limit}fps")
    print(f"  - 延迟范围: {config.min_delay}-{config.max_delay}秒")
    print(f"  - 飞书看板: {config.feishu_board_url[:50]}...")

    print(f"\n路径配置:")
    print(f"  - 截图目录: {config.screenshots_dir}")
    print(f"  - 调试目录: {config.debug_dir}")
    print(f"  - 日志目录: {config.logs_dir}")

    print(f"\n所有配置 (to_dict):")
    for key, value in config.to_dict().items():
        print(f"  {key}: {value}")

    print("\n" + "=" * 50)
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
