#!/usr/bin/env python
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
    parser.add_argument("--demo", action="store_true", help="演示检测")
    parser.add_argument("--image", type=str, default=None, help="测试图片路径")
    args = parser.parse_args()

    if args.demo:
        demo_detection(args.model, args.image)
    else:
        test_model(args.model)
