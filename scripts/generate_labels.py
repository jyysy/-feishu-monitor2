#!/usr/bin/env python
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
    import argparse

    parser = argparse.ArgumentParser(description="生成模拟标签")
    parser.add_argument("--images", type=str, default="./model/dataset/images", help="图片目录")
    parser.add_argument("--output", type=str, default="./model/dataset/labels", help="输出标签目录")
    args = parser.parse_args()

    generate_mock_labels(args.images, args.output)
    print("标签生成完成")
