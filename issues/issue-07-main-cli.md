# Issue #7: 主入口与CLI

## 概述

实现主入口文件和命令行界面，支持启动、暂停、停止等操作。

## 任务列表

### 7.1 创建 `app_main.py`

主入口文件。

```python
#!/usr/bin/env python3
"""
飞书自动接单系统 - 主入口

支持命令行参数控制系统的启动、暂停、停止和状态查询。
"""

import argparse
import asyncio
import signal
import sys
import time
from pathlib import Path

from feishu_orches.tools import Config, setup_logging
from feishu_orches.orchestrator import FeishuOrchestrator, State


class FeishuMonitorApp:
    """飞书监控应用"""

    def __init__(self):
        """初始化应用"""
        self.config = Config.from_env()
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
            print("配置验证失败:")
            for error in errors:
                print(f"  - {error}")
            return False

        # 初始化日志
        setup_logging(
            log_dir=self.config.logs_dir,
            log_level=10  # DEBUG
        )

        # 创建 orchestrator
        self.orchestrator = FeishuOrchestrator(self.config)

        # 启动
        self.orchestrator.start()
        self.running = True

        print("飞书自动接单系统已启动")
        print(f"  - 模型路径: {self.config.yolo_model}")
        print(f"  - 检测置信度: {self.config.detect_conf}")
        print(f"  - 帧率限制: {self.config.frame_rate_limit}fps")
        print(f"  - 接单延迟: {self.config.min_delay}-{self.config.max_delay}秒")
        print("\n按 Ctrl+C 停止")

        # 运行主循环
        asyncio.run(self._main_loop())

        return True

    async def _main_loop(self):
        """主循环"""
        last_time = time.time()

        while self.running:
            if not self.paused:
                try:
                    # 执行监控周期
                    result = await self.orchestrator.run_cycle()

                    # 打印状态
                    state = self.orchestrator.get_state()
                    print(f"\r[{time.strftime('%H:%M:%S')}] 状态: {state} | {result.message}", end="", flush=True)

                except Exception as e:
                    print(f"\n错误: {e}")
                    self.running = False

            # 控制帧率
            elapsed = time.time() - last_time
            min_frame_time = 1.0 / self.config.frame_rate_limit

            if elapsed < min_frame_time:
                time.sleep(min_frame_time - elapsed)

            last_time = time.time()

        print()  # 换行

    def pause(self):
        """暂停监控"""
        if self.orchestrator:
            self.orchestrator.pause()
            self.paused = True
            print("监控已暂停")

    def resume(self):
        """恢复监控"""
        if self.orchestrator:
            self.orchestrator.resume()
            self.paused = False
            print("监控已恢复")

    def stop(self):
        """停止监控"""
        if self.orchestrator:
            self.orchestrator.stop()
            stats = self.orchestrator.get_stats()
            print("\n=== 运行统计 ===")
            for key, value in stats.items():
                if key != "start_time":
                    print(f"  {key}: {value}")

        self.running = False
        self.paused = False
        print("飞书自动接单系统已停止")

    def status(self):
        """查看状态"""
        if not self.orchestrator:
            print("系统未运行")
            return

        state = self.orchestrator.get_state()
        stats = self.orchestrator.get_stats()

        print("=== 系统状态 ===")
        print(f"  当前状态: {state}")
        print(f"  运行时间: {stats.get('duration', 0):.1f}秒")
        print(f"  总订单数: {stats.get('total_orders', 0)}")
        print(f"  已接单数: {stats.get('accepted_orders', 0)}")
        print(f"  进入教室数: {stats.get('entered_classrooms', 0)}")
        print(f"  错误次数: {stats.get('errors', 0)}")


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

    args = parser.parse_args()

    # 如果没有参数，显示帮助
    if len(sys.argv) == 1:
        parser.print_help()
        return

    app = FeishuMonitorApp()

    # 执行对应操作
    if args.start:
        app.start()
    elif args.pause:
        app.pause()
    elif args.resume:
        app.resume()
    elif args.stop:
        app.stop()
    elif args.status:
        app.status()


if __name__ == "__main__":
    main()
```

### 7.2 创建 FastAPI Web 服务（可选）

```python
# web_main.py

"""
飞书自动接单系统 - Web 服务

提供 Web 界面进行监控和控制。
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
import uvicorn
import asyncio
import json

from feishu_orches.tools import Config, setup_logging
from feishu_orches.orchestrator import FeishuOrchestrator, State


app = FastAPI(
    title="飞书自动接单系统",
    description="提供 Web 界面进行监控和控制",
    version="1.0.0"
)


# 全局状态
orchestrator: Optional[FeishuOrchestrator] = None
config = Config.from_env()
logger = setup_logging(log_dir=config.logs_dir)


class ControlRequest(BaseModel):
    """控制请求"""
    action: str  # start, pause, resume, stop


class StatusResponse(BaseModel):
    """状态响应"""
    status: str
    state: str
    stats: dict


@app.on_event("startup")
async def startup():
    """启动时初始化"""
    global orchestrator
    orchestrator = FeishuOrchestrator(config)
    logger.info("Web 服务已启动")


@app.on_event("shutdown")
async def shutdown():
    """关闭时清理"""
    global orchestrator
    if orchestrator:
        orchestrator.stop()


@app.get("/", response_class=HTMLResponse)
async def index():
    """返回 Web 界面"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>飞书自动接单系统</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .status { padding: 20px; background: #f0f0f0; border-radius: 8px; }
            .btn { padding: 10px 20px; margin: 5px; cursor: pointer; }
            .start { background: #4CAF50; color: white; }
            .pause { background: #FFC107; color: black; }
            .stop { background: #f44336; color: white; }
        </style>
    </head>
    <body>
        <h1>飞书自动接单系统</h1>
        <div class="status" id="status">加载中...</div>
        <br>
        <button class="btn start" onclick="control('start')">启动</button>
        <button class="btn pause" onclick="control('pause')">暂停</button>
        <button class="btn stop" onclick="control('stop')">停止</button>
        <script>
            async function control(action) {
                await fetch('/control', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({action})
                });
                updateStatus();
            }
            async function updateStatus() {
                const r = await fetch('/status');
                const d = await r.json();
                document.getElementById('status').innerHTML = `
                    <p>状态: ${d.state}</p>
                    <p>总订单: ${d.stats.total_orders || 0}</p>
                    <p>已接单: ${d.stats.accepted_orders || 0}</p>
                `;
            }
            setInterval(updateStatus, 2000);
            updateStatus();
        </script>
    </body>
    </html>
    """


@app.post("/control")
async def control(request: ControlRequest):
    """控制接口"""
    global orchestrator

    if not orchestrator:
        raise HTTPException(status_code=400, detail="系统未初始化")

    if request.action == "start":
        orchestrator.start()
    elif request.action == "pause":
        orchestrator.pause()
    elif request.action == "resume":
        orchestrator.resume()
    elif request.action == "stop":
        orchestrator.stop()
    else:
        raise HTTPException(status_code=400, detail=f"未知操作: {request.action}")

    return {"status": "ok"}


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """获取状态"""
    global orchestrator

    if not orchestrator:
        raise HTTPException(status_code=400, detail="系统未运行")

    return StatusResponse(
        status="running",
        state=orchestrator.get_state(),
        stats=orchestrator.get_stats()
    )


@app.get("/logs")
async def get_logs(lines: int = 100):
    """获取日志"""
    log_file = f"{config.logs_dir}/feishu_monitor.log"
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            return {"logs": all_lines[-lines:]}
    except FileNotFoundError:
        return {"logs": []}


def main():
    """启动 Web 服务"""
    uvicorn.run(
        "web_main:app",
        host=config.web_host,
        port=config.web_port,
        reload=False
    )


if __name__ == "__main__":
    main()
```

## 验收标准

- [ ] `app_main.py` 实现命令行入口
- [ ] 支持 `--start/--pause/--resume/--stop/--status` 命令
- [ ] 实现主循环和帧率控制
- [ ] 实现信号处理（Ctrl+C）
- [ ] 实现运行统计输出
- [ ] （可选）`web_main.py` 实现 FastAPI Web 服务

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第10章

## 依赖

- Issue #5: 状态机核心模块
- Issue #6: 工作流模块实现

## 预计工时

4 小时
