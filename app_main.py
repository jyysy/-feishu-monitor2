#!/usr/bin/env python3
"""
飞书自动接单系统 - 主入口

支持命令行参数控制系统的启动、暂停、停止和状态查询。
"""

import argparse
import asyncio
import logging
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

from feishu_orches.tools import Config, setup_logging
from feishu_orches.orchestrator import FeishuOrchestrator, State


class FeishuMonitorApp:
    """飞书监控应用"""

    def __init__(self, headless: bool = False):
        """初始化应用

        Args:
            headless: 是否使用无头模式运行浏览器
        """
        self.config = Config.from_env()
        self.headless = headless
        self.orchestrator = None
        self.running = False
        self.paused = False
        self._setup_signal_handlers()

    def _setup_signal_handlers(self):
        """设置信号处理器"""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """信号处理"""
        print("\n收到终止信号，正在停止...")
        self.stop()
        sys.exit(0)

    def start(self):
        """启动监控"""
        # 验证配置
        is_valid, errors = self.config.validate()
        if not is_valid:
            print("配置验证警告:")
            for error in errors:
                print(f"  - {error}")
            print("继续启动（检测器可能会以模拟模式运行）")

        # 初始化日志
        log_dir = Path(self.config.logs_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        logger = setup_logging(
            log_dir=str(log_dir),
            log_level=20  # INFO
        )

        # 抑制 pyppeteer 和 websockets 的 DEBUG 日志
        logging.getLogger('pyppeteer').setLevel(logging.WARNING)
        logging.getLogger('websockets').setLevel(logging.WARNING)

        # 创建 orchestrator
        self.orchestrator = FeishuOrchestrator(self.config, headless=self.headless)

        # 启动
        self.orchestrator.start()
        self.running = True

        print("飞书自动接单系统已启动")

        # 运行主循环
        try:
            asyncio.run(self._main_loop())
        except KeyboardInterrupt:
            print("\n用户中断，正在停止...")
            asyncio.run(self.async_stop())

        return True

    async def _main_loop(self):
        """主循环"""
        last_time = time.time()
        last_print_time = 0
        last_status = ""

        while self.running:
            if not self.paused:
                try:
                    # 执行监控周期
                    result = await self.orchestrator.run_cycle()

                    # 每5秒打印一次状态
                    current_time = time.time()
                    state = self.orchestrator.get_state()

                    # 状态消息精简
                    status_messages = {
                        "IDLE": "等待启动",
                        "PAUSED": "已暂停",
                        "MONITORING": "监控中",
                        "DETECTED": "检测到订单",
                        "ACCEPTING": "正在接单",
                        "POST_ACCEPT": "接单成功",
                        "ENTERING_CLASS": "进入教室",
                        "ERROR_RECOVERY": "错误恢复",
                    }
                    msg = status_messages.get(state, result.message)
                    status = f"[{state}] {msg}"

                    if current_time - last_print_time >= 5:
                        print(f"\n{status}")
                        last_print_time = current_time
                        last_status = status
                    else:
                        # 状态变化时再打印
                        if status != last_status:
                            print(f"\r{status}", end="", flush=True)
                            last_status = status

                except Exception as e:
                    print(f"\n错误: {e}")
                    import traceback
                    traceback.print_exc()
                    self.running = False

            # 控制帧率
            elapsed = time.time() - last_time
            min_frame_time = 1.0 / self.config.frame_rate_limit

            if elapsed < min_frame_time:
                await asyncio.sleep(min_frame_time - elapsed)

            last_time = time.time()

        print()  # 换行

    def pause(self):
        """暂停监控"""
        if not self.orchestrator:
            print("系统未运行，无法暂停")
            return

        self.orchestrator.pause()
        self.paused = True
        print("监控已暂停")

    def resume(self):
        """恢复监控"""
        if not self.orchestrator:
            print("系统未运行，无法恢复")
            return

        self.orchestrator.resume()
        self.paused = False
        print("监控已恢复")

    def stop(self):
        """停止监控"""
        if not self.orchestrator:
            print("系统未运行")
            self.running = False
            self.paused = False
            return

        self.orchestrator.stop()
        self.running = False
        self.paused = False
        print("系统已停止")

    async def async_stop(self):
        """异步停止监控并关闭浏览器"""
        if not self.orchestrator:
            print("系统未运行")
            self.running = False
            self.paused = False
            return

        self.orchestrator.stop()
        await self.orchestrator.chrome_tools.close()

        self.running = False
        self.paused = False
        print("系统已停止")

    def status(self):
        """查看状态"""
        if not self.orchestrator:
            print("系统未运行")
            return

        state = self.orchestrator.get_state()
        stats = self.orchestrator.get_stats()

        print(f"当前状态: {state}")
        print(f"运行时长: {stats.get('duration', 0):.0f}秒 | 已接: {stats.get('accepted_orders', 0)}单")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="飞书自动接单系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python app_main.py --start     启动监控
  python app_main.py --pause     暂停监控
  python app_main.py --resume    恢复监控
  python app_main.py --stop      停止监控
  python app_main.py --status    查看状态
        """
    )

    parser.add_argument(
        "--start",
        action="store_true",
        help="启动监控"
    )
    parser.add_argument(
        "--pause",
        action="store_true",
        help="暂停监控"
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="恢复监控"
    )
    parser.add_argument(
        "--stop",
        action="store_true",
        help="停止监控"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="查看状态"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="使用无头模式运行浏览器（不显示窗口）"
    )

    args = parser.parse_args()

    # 如果没有参数，显示帮助
    if len(sys.argv) == 1:
        parser.print_help()
        return

    app = FeishuMonitorApp(headless=args.headless)

    # 执行对应操作
    if args.start:
        app.start()
    elif args.pause:
        app.pause()
    elif args.resume:
        app.resume()
    elif args.stop:
        asyncio.run(app.async_stop())
    elif args.status:
        app.status()


if __name__ == "__main__":
    main()
