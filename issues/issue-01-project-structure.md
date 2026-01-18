# Issue #1: 项目基础结构搭建

## 概述
搭建飞书自动接单系统的项目目录结构和初始化文件，为后续开发奠定基础。

## 任务列表

### 1.1 创建项目目录结构

按照架构设计创建以下目录：

```
feishu-monitor2/
├── feishu_orches/                    # 核心 orchestrator 包
│   ├── __init__.py
│   ├── orchestrator/                 # 状态机与核心调度
│   │   ├── __init__.py
│   │   ├── orchestrator.py
│   │   ├── state.py
│   │   ├── result.py
│   │   └── filter.py
│   ├── workflows/                    # 工作流模块
│   │   ├── __init__.py
│   │   ├── base_workflow.py
│   │   ├── monitor_workflow.py
│   │   ├── accept_workflow.py
│   │   └── enter_workflow.py
│   └── tools/                        # 工具层
│       ├── __init__.py
│       ├── chrome_tools.py
│       ├── yolo_detector.py
│       ├── delay_utils.py
│       ├── config.py
│       └── logging.py
├── model/                            # 模型文件目录
│   └── feishu_buttons.pt             # (后续训练生成)
├── static/                           # Web静态资源 (可选)
│   └── js/
│       └── main.js
├── templates/                        # Web模板 (可选)
│   └── index.html
├── debug_detections/                 # 调试输出目录
├── screenshots/                      # 截图保存目录
├── data/                             # 数据目录
├── logs/                             # 日志目录
├── issues/                           # Issue文档目录
├── app_main.py                       # 主入口
├── requirements.txt                  # Python依赖
├── .env.example                      # 环境变量模板
└── .gitignore                        # Git忽略配置
```

### 1.2 初始化 `__init__.py` 文件

创建所有包的 `__init__.py` 文件：

**`feishu_orches/__init__.py`**
```python
"""
飞书自动接单系统 - Orchestrator 包
"""
__version__ = "1.0.0"
```

**`feishu_orches/orchestrator/__init__.py`**
```python
"""
状态机与核心调度模块
"""
from .state import State
from .result import FeishuResult, PageState
from .orchestrator import FeishuOrchestrator

__all__ = ["State", "FeishuResult", "PageState", "FeishuOrchestrator"]
```

**`feishu_orches/workflows/__init__.py`**
```python
"""
工作流模块
"""
from .base_workflow import BaseWorkflow
from .monitor_workflow import MonitorWorkflow
from .accept_workflow import AcceptWorkflow
from .enter_workflow import EnterWorkflow

__all__ = ["BaseWorkflow", "MonitorWorkflow", "AcceptWorkflow", "EnterWorkflow"]
```

**`feishu_orches/tools/__init__.py`**
```python
"""
工具层模块
"""
from .chrome_tools import ChromeTools
from .yolo_detector import YOLODetector
from .delay_utils import random_delay, exponential_backoff
from .config import Config
from .logging import setup_logging

__all__ = ["ChromeTools", "YOLODetector", "random_delay", "exponential_backoff", "Config", "setup_logging"]
```

### 1.3 创建 `requirements.txt`

```txt
# Core
python-dotenv==1.0.0
PyYAML==6.0

# Computer Vision
opencv-python==4.8.1.78
numpy==1.24.3
ultralytics==8.3.200

# Web Framework (可选)
fastapi==0.104.1
uvicorn==0.24.0
websockets==12.0

# Async Support
asyncio

# MCP (如果需要通过 Python 调用 MCP)
# mcp>=0.9.0
```

### 1.4 创建 `.env.example`

```bash
# ============ Chrome MCP 配置 ============
# 使用 chrome-devtools MCP 工具

# ============ YOLO 模型配置 ============
FEISHU_YOLO_MODEL=./model/feishu_buttons.pt
FEISHU_DETECT_CONF=0.5
FEISHU_DETECT_IOU=0.45
FEISHU_DEVICE=cpu  # 或 cuda:0

# ============ 稳定检测配置 ============
FEISHU_STABILITY_HISTORY=3
FEISHU_STABILITY_MIN=2

# ============ 实时监控配置 ============
FEISHU_REALTIME_ENABLED=true     # 启用实时监控
FEISHU_FRAME_RATE_LIMIT=20       # 最大帧率限制（FPS），防止CPU过高
FEISHU_MIN_DELAY=0               # 接单最小延迟
FEISHU_MAX_DELAY=30              # 接单最大延迟

# ============ Web服务配置 (可选) ============
FEISHU_WEB_HOST=0.0.0.0
FEISHU_WEB_PORT=8080

# ============ 路径配置 ============
FEISHU_SCREENSHOTS_DIR=./screenshots
FEISHU_DEBUG_DIR=./debug_detections
FEISHU_LOGS_DIR=./logs
```

### 1.5 更新 `.gitignore`

```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
*.egg-info/
dist/
build/

# Environment
.env
.env.local

# IDE
.idea/
.vscode/
*.swp
*.swo

# Debug & Logs
debug_detections/*
screenshots/*
logs/*
!logs/.gitkeep
!debug_detections/.gitkeep
!screenshots/.gitkeep

# Model
model/*.pt
!model/.gitkeep

# OS
.DS_Store
Thumbs.db

# Project specific
*.log
```

## 验收标准

- [ ] 所有目录结构按设计创建
- [ ] `__init__.py` 文件正确初始化
- `requirements.txt` 包含所有必要依赖
- `.env.example` 包含所有配置项说明
- `.gitignore` 覆盖项目需要忽略的文件

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档
- [CLAUDE.md](../CLAUDE.md) - 任务概述

## 依赖

无（此为初始步骤）

## 预计工时

2 小时
