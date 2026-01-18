# 飞书自动接单系统 - Issue 索引

本目录包含项目的所有 Issue，用于跟踪和管理开发任务。

## Issue 列表

| # | 标题 | 预计工时 | 状态 | 依赖 |
|---|------|---------|------|------|
| 1 | [项目基础结构搭建](./issue-01-project-structure.md) | 2h | 待开发 | 无 |
| 2 | [配置管理模块](./issue-02-config-module.md) | 3h | 待开发 | Issue #1 |
| 3 | [工具层实现](./issue-03-tools-layer.md) | 4h | 待开发 | Issue #1, #2 |
| 4 | [视觉检测模块（YOLO）](./issue-04-yolo-detector.md) | 6h | 待开发 | Issue #1, #2 |
| 5 | [状态机核心模块](./issue-05-state-machine.md) | 8h | 待开发 | Issue #3, #4 |
| 6 | [工作流模块实现](./issue-06-workflows.md) | 6h | 待开发 | Issue #5 |
| 7 | [主入口与CLI](./issue-07-main-cli.md) | 4h | 待开发 | Issue #5, #6 |
| 8 | [YOLO模型训练与测试](./issue-08-yolo-training.md) | 16h | 待开发 | Issue #4 |

**总计预计工时: 49 小时**

## 开发顺序建议

建议按照 Issue 编号顺序开发，因为后续 Issue 依赖于前序 Issue 的完成。

## 项目结构概览

```
feishu-monitor2/
├── app_main.py              # 主入口 (Issue #7)
├── requirements.txt         # 依赖 (Issue #1)
├── .env.example             # 配置模板 (Issue #1)
├── feishu_orches/           # 核心包
│   ├── orchestrator/        # 状态机模块 (Issue #5)
│   │   ├── state.py
│   │   ├── result.py
│   │   └── orchestrator.py
│   ├── workflows/           # 工作流模块 (Issue #6)
│   │   ├── base_workflow.py
│   │   ├── monitor_workflow.py
│   │   ├── accept_workflow.py
│   │   └── enter_workflow.py
│   └── tools/               # 工具层 (Issue #2, #3, #4)
│       ├── config.py
│       ├── chrome_tools.py
│       ├── yolo_detector.py
│       ├── delay_utils.py
│       └── logging.py
├── model/                   # 模型相关 (Issue #8)
│   ├── feishu_buttons.pt
│   └── dataset/
├── scripts/                 # 脚本工具 (Issue #8)
│   ├── collect_data.py
│   ├── generate_labels.py
│   ├── train.py
│   └── test.py
└── issues/                  # 本目录
    ├── README.md            # 本索引文件
    ├── issue-01-project-structure.md
    ├── issue-02-config-module.md
    ├── issue-03-tools-layer.md
    ├── issue-04-yolo-detector.md
    ├── issue-05-state-machine.md
    ├── issue-06-workflows.md
    ├── issue-07-main-cli.md
    └── issue-08-yolo-training.md
```

## 快速开始

1. **Issue #1-#4**: 搭建基础框架和工具层
2. **Issue #5-#6**: 实现核心状态机和工作流
3. **Issue #7**: 实现主入口
4. **Issue #8**: 训练模型并测试

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档
- [CLAUDE.md](../CLAUDE.md) - 任务概述
