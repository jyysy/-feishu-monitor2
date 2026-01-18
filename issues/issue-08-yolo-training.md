# Issue #8: YOLO模型训练与测试

## 概述

收集训练数据、标注数据集、训练 YOLOv8 模型并进行测试优化。

## 任务列表

### 8.1 创建数据集目录结构

```
model/
├── dataset/
│   ├── images/
│   │   ├── train/      # 训练集图片 (~70%)
│   │   ├── val/        # 验证集图片 (~15%)
│   │   └── test/       # 测试集图片 (~15%)
│   └── labels/
│       ├── train/      # 训练集标签
│       ├── val/        # 验证集标签
│       └── test/       # 测试集标签
└── data.yaml           # 数据集配置文件
```

### 8.2 创建 `model/data.yaml`

数据集配置文件。

```yaml
# model/data.yaml

# 数据集路径
path: ./model/dataset

# 训练、验证、测试集路径
train: images/train
val: images/val
test: images/test

# 类别数量
nc: 7

# 类别名称
names:
  0: order_button      # "接单"按钮
  1: classroom_link    # "教室链接"按钮
  2: order_count       # 待处理订单数量区域
  3: loading_spinner   # 加载中动画
  4: success_toast     # 操作成功提示
  5: error_dialog      # 错误弹窗
  6: empty_state       # 空状态/无订单
```

### 8.3 创建数据收集脚本

```python
# scripts/collect_data.py

"""
数据收集脚本

用于从飞书工单页面收集训练数据。
"""

import asyncio
from pathlib import Path
from datetime import datetime
import cv2

from feishu_orches.tools import ChromeTools, Config


class DataCollector:
    """数据收集器"""

    def __init__(self, output_dir: str = "./model/dataset/images"):
        """初始化数据收集器

        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.chrome_tools = ChromeTools()
        self.config = Config.from_env()

        # 创建目录结构
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "train").mkdir(exist_ok=True)
        (self.output_dir / "val").mkdir(exist_ok=True)
        (self.output_dir / "test").mkdir(exist_ok=True)

        self.count = 0

    async def collect(self, num_samples: int = 100, interval: float = 5.0):
        """收集数据

        Args:
            num_samples: 收集样本数量
            interval: 截图间隔（秒）
        """
        print(f"开始收集 {num_samples} 个样本...")

        # 导航到工单页面
        await self.chrome_tools.navigate_page(self.config.feishu_board_url)

        for i in range(num_samples):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"sample_{timestamp}.jpg"
            save_path = self.output_dir / "train" / filename

            # 截图
            await self.chrome_tools.take_screenshot(str(save_path))

            self.count += 1
            print(f"  [{self.count}/{num_samples}] 保存: {filename}")

            # 等待
            await asyncio.sleep(interval)

        print(f"数据收集完成，共 {self.count} 个样本")

    def split_dataset(self, train_ratio: float = 0.7, val_ratio: float = 0.15):
        """分割数据集

        Args:
            train_ratio: 训练集比例
            val_ratio: 验证集比例
        """
        images_dir = self.output_dir
        all_files = list((images_dir / "train").glob("*.jpg"))

        import random
        random.shuffle(all_files)

        total = len(all_files)
        train_end = int(total * train_ratio)
        val_end = train_end + int(total * val_ratio)

        train_files = all_files[:train_end]
        val_files = all_files[train_end:val_end]
        test_files = all_files[val_end:]

        def move_files(files, dest_dir):
            dest = images_dir / dest_dir
            dest.mkdir(exist_ok=True)
            for f in files:
                f.rename(dest / f.name)

        move_files(train_files, "train")
        move_files(val_files, "val")
        move_files(test_files, "test")

        print(f"数据集分割完成:")
        print(f"  训练集: {len(train_files)}")
        print(f"  验证集: {len(val_files)}")
        print(f"  测试集: {len(test_files)}")


if __name__ == "__main__":
    collector = DataCollector()

    # 运行收集
    asyncio.run(collector.collect(num_samples=100, interval=5.0))

    # 分割数据集
    collector.split_dataset()
```

### 8.4 创建标签生成脚本（用于模拟数据）

```python
# scripts/generate_labels.py

"""
标签生成脚本

使用模拟检测生成标签文件，用于开发测试。
"""

from pathlib import Path
import random


def generate_mock_labels(
    images_dir: str = "./model/dataset/images",
    output_dir: str = "./model/dataset/labels"
):
    """生成模拟标签

    Args:
        images_dir: 图片目录
        output_dir: 输出标签目录
    """
    images_path = Path(images_dir)
    output_path = Path(output_dir)

    # 创建子目录
    for split in ["train", "val", "test"]:
        (output_path / split).mkdir(parents=True, exist_ok=True)

    for split in ["train", "val", "test"]:
        split_images = images_path / split
        if not split_images.exists():
            continue

        for img_file in split_images.glob("*.jpg"):
            label_file = output_path / split / f"{img_file.stem}.txt"

            # 生成随机标签
            lines = []

            # 30% 概率有接单按钮
            if random.random() < 0.3:
                x, y, w, h = generate_random_bbox()
                lines.append(f"0 {x} {y} {w} {h}\n")

            # 20% 概率有教室链接
            if random.random() < 0.2:
                x, y, w, h = generate_random_bbox()
                lines.append(f"1 {x} {y} {w} {h}\n")

            # 40% 概率有订单数量
            if random.random() < 0.4:
                x, y, w, h = generate_random_bbox()
                lines.append(f"2 {x} {y} {w} {h}\n")

            with open(label_file, 'w') as f:
                f.writelines(lines)


def generate_random_bbox():
    """生成随机边界框（归一化坐标）"""
    x = random.uniform(0.1, 0.9)
    y = random.uniform(0.1, 0.9)
    w = random.uniform(0.05, 0.15)
    h = random.uniform(0.03, 0.08)
    return f"{x:.4f} {y:.4f} {w:.4f} {h:.4f}"


if __name__ == "__main__":
    generate_mock_labels()
    print("标签生成完成")
```

### 8.5 创建训练脚本

```python
# scripts/train.py

"""
YOLOv8 模型训练脚本
"""

from ultralytics import YOLO
import os


def train_model(
    data_path: str = "./model/data.yaml",
    model_size: str = "n",  # n(nano), s(small), m(medium), l(large), x(xlarge)
    epochs: int = 100,
    batch: int = 16,
    imgsz: int = 640,
    device: str = "cpu"
):
    """训练 YOLOv8 模型

    Args:
        data_path: 数据集配置文件路径
        model_size: 模型大小
        epochs: 训练轮数
        batch: 批次大小
        imgsz: 输入图像大小
        device: 训练设备
    """
    print(f"开始训练 YOLOv8{model_size}...")

    # 加载预训练模型
    model = YOLO(f"yolov8{model_size}.pt")

    # 训练
    results = model.train(
        data=data_path,
        epochs=epochs,
        batch=batch,
        imgsz=imgsz,
        device=device,
        project="./model/runs",
        name="train",
        save_period=10,  # 每10轮保存一次
        patience=20,     # 早停耐心值
    )

    # 验证
    metrics = model.val()

    print(f"训练完成!")
    print(f"  mAP50: {metrics.box.map50:.4f}")
    print(f"  mAP50-95: {metrics.box.map:.4f}")

    # 导出模型
    model.export(
        format="pt",
        imgsz=imgsz,
        device=device
    )

    print(f"模型已保存到: ./model/feishu_buttons.pt")

    return model


def export_onnx(model_path: str = "./model/feishu_buttons.pt"):
    """导出 ONNX 格式模型

    Args:
        model_path: 模型文件路径
    """
    from ultralytics import YOLO

    model = YOLO(model_path)
    model.export(format="onnx")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="训练 YOLOv8 模型")
    parser.add_argument("--model", type=str, default="n", help="模型大小 (n/s/m/l/x)")
    parser.add_argument("--epochs", type=int, default=100, help="训练轮数")
    parser.add_argument("--batch", type=int, default=16, help="批次大小")
    parser.add_argument("--device", type=str, default="cpu", help="训练设备")
    args = parser.parse_args()

    train_model(
        model_size=args.model,
        epochs=args.epochs,
        batch=args.batch,
        device=args.device
    )
```

### 8.6 创建测试脚本

```python
# scripts/test.py

"""
模型测试脚本

测试训练好的模型在测试集上的性能。
"""

from pathlib import Path
import cv2
from ultralytics import YOLO


def test_model(
    model_path: str = "./model/feishu_buttons.pt",
    test_dir: str = "./model/dataset/images/test",
    conf_threshold: float = 0.5
):
    """测试模型

    Args:
        model_path: 模型文件路径
        test_dir: 测试集目录
        conf_threshold: 置信度阈值
    """
    print(f"加载模型: {model_path}")
    model = YOLO(model_path)

    test_path = Path(test_dir)
    if not test_path.exists():
        print(f"测试集目录不存在: {test_dir}")
        return

    images = list(test_path.glob("*.jpg"))
    print(f"测试样本数: {len(images)}")

    all_results = []
    for img_path in images:
        results = model(
            str(img_path),
            conf=conf_threshold,
            verbose=False
        )

        for r in results:
            all_results.append({
                "image": str(img_path),
                "boxes": len(r.boxes),
                "speed": r.speed
            })

    # 统计
    total_boxes = sum(r["boxes"] for r in all_results)
    avg_speed = sum(r["speed"]["inference"] for r in all_results) / len(all_results)

    print(f"\n测试结果:")
    print(f"  总检测数: {total_boxes}")
    print(f"  平均推理速度: {avg_speed:.1f}ms/image")
    print(f"  平均每图检测数: {total_boxes / len(images):.2f}")


def demo_detection(
    model_path: str = "./model/feishu_buttons.pt",
    image_path: str = None
):
    """演示检测

    Args:
        model_path: 模型文件路径
        image_path: 测试图片路径
    """
    model = YOLO(model_path)

    if image_path is None:
        # 使用测试集第一张图片
        test_dir = Path("./model/dataset/images/test")
        images = list(test_dir.glob("*.jpg"))
        if images:
            image_path = str(images[0])
        else:
            print("没有测试图片")
            return

    print(f"检测图片: {image_path}")

    # 检测
    results = model(image_path, conf=0.5)

    # 绘制结果
    annotated = results[0].plot()

    # 保存
    output_path = "detection_result.jpg"
    cv2.imwrite(output_path, annotated)
    print(f"结果已保存: {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试 YOLOv8 模型")
    parser.add_argument("--model", type=str, default="./model/feishu_buttons.pt", help="模型路径")
    parser.add_argument("--demo", action="true", help="演示检测")
    args = parser.parse_args()

    if args.demo:
        demo_detection(args.model)
    else:
        test_model(args.model)
```

### 8.7 创建项目 README

```markdown
# model/README.md

# 飞书按钮检测模型

## 目录结构

```
model/
├── dataset/               # 数据集
│   ├── images/
│   │   ├── train/         # 训练集
│   │   ├── val/           # 验证集
│   │   └── test/          # 测试集
│   └── labels/
│       ├── train/
│       ├── val/
│       └── test/
├── feishu_buttons.pt      # 训练好的模型
├── data.yaml              # 数据集配置
└── README.md              # 本文档
```

## 数据标注

使用 [LabelImg](https://github.com/tzutalin/labelImg) 进行标注：

1. 安装 LabelImg: `pip install labelImg`
2. 打开 LabelImg: `labelImg`
3. 设置输出格式为 YOLO
4. 标注以下类别：
   - `order_button`: 接单按钮
   - `classroom_link`: 教室链接
   - `order_count`: 订单数量区域

## 训练

```bash
python scripts/train.py --model n --epochs 100 --batch 16
```

## 测试

```bash
python scripts/test.py --model ./model/feishu_buttons.pt
```

## 预期性能

| 指标 | 目标值 |
|------|--------|
| mAP50 | > 0.9 |
| mAP50-95 | > 0.7 |
| 推理速度 (CPU) | < 50ms |
| 推理速度 (GPU) | < 10ms |
```

## 验收标准

- [ ] 创建数据集目录结构
- [ ] 创建 `model/data.yaml` 数据集配置
- [ ] 创建数据收集脚本 `scripts/collect_data.py`
- [ ] 创建标签生成脚本 `scripts/generate_labels.py`
- [ ] 创建训练脚本 `scripts/train.py`
- [ ] 创建测试脚本 `scripts/test.py`
- [ ] 创建 `model/README.md` 说明文档
- [ ] 收集并标注至少 100 张训练图片
- [ ] 训练 YOLOv8 模型，mAP50 > 0.9
- [ ] 生成最终模型文件 `model/feishu_buttons.pt`

## 相关文档

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计文档，第4章

## 依赖

- Issue #4: 视觉检测模块

## 预计工时

16 小时（包含数据收集和标注）

## 备注

- 数据收集需要实际访问飞书工单页面
- 建议使用 GPU 加速训练
- 可以使用预训练的 YOLOv8n 作为基础模型
