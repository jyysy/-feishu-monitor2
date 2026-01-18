"""
飞书自动接单系统 - 主入口
"""
from feishu_orches.tools import Config, setup_logging
from feishu_orches.orchestrator import FeishuOrchestrator


def main():
    """主函数"""
    # 加载配置
    config = Config()

    # 设置日志
    logger = setup_logging(config.logs_dir)

    logger.info("飞书自动接单系统启动")

    # 创建调度器
    orchestrator = FeishuOrchestrator(config)

    # 运行主循环
    orchestrator.run()


if __name__ == "__main__":
    main()
