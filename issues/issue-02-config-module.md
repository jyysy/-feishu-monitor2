# Issue #2: 配置管理模块

## 概述

实现统一的配置管理模块，支持从环境变量读取配置，提供默认值和类型转换功能。

## 任务列表

### 2.1 创建 `tools/config.py`

实现配置管理类，支持以下功能：

- 从 `.env` 文件读取环境变量
- 提供配置项默认值
- 类型自动转换
- 支持配置验证

```python
# tools/config.py

import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional, Union
from dataclasses import dataclass, field


@dataclass
class Config:
    """飞书自动接单系统配置类"""

    # ============ YOLO 模型配置 ============
    yolo_model: str = "./model/feishu_buttons.pt"
    detect_conf: float = 0.5
    detect_iou: float = 0.45
    device: str = "cpu"

    # ============ 稳定检测配置 ============
    stability_history: int = 3
    stability_min_votes: int = 2

    # ============ 实时监控配置 ============
    realtime_enabled: bool = True
    frame_rate_limit: int = 20
    min_delay: float = 0
    max_delay: float = 30

    # ============ Web服务配置 (可选) ============
    web_host: str = "0.0.0.0"
    web_port: int = 8080

    # ============ 路径配置 ============
    screenshots_dir: str = "./screenshots"
    debug_dir: str = "./debug_detections"
    logs_dir: str = "./logs"

    # ============ 飞书看板配置 ============
    feishu_board_url: str = (
        "https://khi-tech.feishu.cn/base/OMlybJU6iaXdC1sdSLCcjdWLnld"
        "?table=tblJXtptiag6Bc5w&view=vewBks9ypZ"
    )

    def __post_init__(self):
        """初始化后处理"""
        # 确保路径存在
        self.screenshots_dir = self._ensure_dir(self.screenshots_dir)
        self.debug_dir = self._ensure_dir(self.debug_dir)
        self.logs_dir = self._ensure_dir(self.logs_dir)

    def _ensure_dir(self, path: str) -> str:
        """确保目录存在"""
        Path(path).mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "Config":
        """从环境变量加载配置

        Args:
            env_file: .env 文件路径，默认查找项目根目录
        """
        if env_file is None:
            env_file = os.path.join(os.getcwd(), ".env")

        if os.path.exists(env_file):
            load_dotenv(env_file)

        def get_env(key: str, default, type_cast=None):
            value = os.getenv(key)
            if value is None:
                return default
            if type_cast is not None:
                try:
                    return type_cast(value)
                except (ValueError, TypeError):
                    return default
            return value

        return cls(
            yolo_model=get_env("FEISHU_YOLO_MODEL", cls().yolo_model),
            detect_conf=get_env("FEISHU_DETECT_CONF", cls().detect_conf, float),
            detect_iou=get_env("FEISHU_DETECT_IOU", cls().detect_iou, float),
            device=get_env("FEISHU_DEVICE", cls().device),
            stability_history=get_env("FEISHU_STABILITY_HISTORY", cls().stability_history, int),
            stability_min_votes=get_env("FEISHU_STABILITY_MIN", cls().stability_min_votes, int),
            realtime_enabled=get_env("FEISHU_REALTIME_ENABLED", cls().realtime_enabled, lambda x: x.lower() == "true"),
            frame_rate_limit=get_env("FEISHU_FRAME_RATE_LIMIT", cls().frame_rate_limit, int),
            min_delay=get_env("FEISHU_MIN_DELAY", cls().min_delay, float),
            max_delay=get_env("FEISHU_MAX_DELAY", cls().max_delay, float),
            web_host=get_env("FEISHU_WEB_HOST", cls().web_host),
            web_port=get_env("FEISHU_WEB_PORT", cls().web_port, int),
            screenshots_dir=get_env("FEISHU_SCREENSHOTS_DIR", cls().screenshots_dir),
            debug_dir=get_env("FEISHU_DEBUG_DIR", cls().debug_dir),
            logs_dir=get_env("FEISHU_LOGS_DIR", cls().logs_dir),
        )

    def validate(self) -> tuple[bool, list[str]]:
        """验证配置有效性

        Returns:
            (is_valid, error_messages)
        """
        errors = []

        # 检查模型文件是否存在
        if not os.path.exists(self.yolo_model):
            errors.append(f"YOLO模型文件不存在: {self.yolo_model}")

        # 检查检测置信度范围
        if not 0 < self.detect_conf <= 1:
            errors.append(f"检测置信度无效: {self.detect_conf}，应在 0-1 之间")

        # 检查延迟范围
        if self.min_delay < 0:
            errors.append(f"最小延迟不能为负: {self.min_delay}")
        if self.max_delay < self.min_delay:
            errors.append(f"最大延迟({self.max_delay})必须大于最小延迟({self.min_delay})")

        # 检查帧率限制
        if self.frame_rate_limit <= 0:
            errors.append(f"帧率限制必须大于0: {self.frame_rate_limit}")

        return len(errors) == 0, errors

    def to_dict(self) -> dict:
        """将配置转换为字典"""
        return {
            "yolo_model": self.yolo_model,
            "detect_conf": self.detect_conf,
            "detect_iou": self.detect_iou,
            "device": self.device,
            "stability_history": self.stability_history,
            "stability_min_votes": self.stability_min_votes,
            "realtime_enabled": self.realtime_enabled,
            "frame_rate_limit": self.frame_rate_limit,
            "min_delay": self.min_delay,
            "max_delay": self.max_delay,
            "web_host": self.web_host,
            "web_port": self.web_port,
            "screenshots_dir": self.screenshots_dir,
            "debug_dir": self.debug_dir,
            "logs_dir": self.logs_dir,
            "feishu_board_url": self.feishu_board_url,
        }
```

### 2.2 创建配置使用示例

```python
# config_usage_example.py
from tools.config import Config

# 从环境变量加载配置
config = Config.from_env()

# 验证配置
is_valid, errors = config.validate()
if not is_valid:
    print("配置验证失败:")
    for error in errors:
        print(f"  - {error}")
else:
    print("配置验证通过")
    print(f"  - 模型路径: {config.yolo_model}")
    print(f"  - 检测置信度: {config.detect_conf}")
    print(f"  - 帧率限制: {config.frame_rate_limit}fps")
```

## 验收标准

- [ ] `tools/config.py` 实现配置管理类
- [ ] 支持从 `.env` 文件读取环境变量
- [ ] 提供所有配置项的默认值
- [ ] 实现配置验证方法
- [ ] 实现 `to_dict()` 方法便于日志输出

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第8章
- `.env.example` - 环境变量模板

## 依赖

- Issue #1: 项目基础结构搭建

## 预计工时

3 小时
