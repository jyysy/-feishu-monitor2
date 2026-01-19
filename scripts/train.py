#!/usr/bin/env python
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
