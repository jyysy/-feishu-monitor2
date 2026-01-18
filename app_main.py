"""
飞书自动接单系统 - 主入口
"""
import sys
import os
from feishu_orches.tools import Config, setup_logging
from feishu_orches.orchestrator import FeishuOrchestrator


def main():
    """主函数"""
    # 加载配置（从环境变量读取并验证）
    config = Config.from_env()

    # 验证配置
    is_valid, errors = config.validate()
    if not is_valid:
        print("配置验证失败:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    # 设置日志
    logger = setup_logging(config.logs_dir)

    logger.info("飞书自动接单系统启动")
    logger.info(f"配置验证通过，检测置信度: {config.detect_conf}, IOU阈值: {config.detect_iou}")

    # 创建调度器
    orchestrator = FeishuOrchestrator(config)

    # 运行主循环
    orchestrator.run()


if __name__ == "__main__":
    main()
