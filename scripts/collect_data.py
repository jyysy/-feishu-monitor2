#!/usr/bin/env python
# scripts/collect_data.py
"""
数据收集脚本

用于从飞书工单页面收集训练数据。
"""

import asyncio
from pathlib import Path
from datetime import datetime

from feishu_orches.tools import ChromeTools, Config


class DataCollector:
    """数据收集器"""

    def __init__(self, output_dir: str = "./model/dataset/images", headless: bool = False):
        """初始化数据收集器

        Args:
            output_dir: 输出目录
            headless: 是否使用无头模式
        """
        self.output_dir = Path(output_dir)
        self.chrome_tools = ChromeTools(headless=headless)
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

        try:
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
        finally:
            await self.chrome_tools.close()
            print("浏览器已关闭")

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
    import argparse

    parser = argparse.ArgumentParser(description="收集训练数据")
    parser.add_argument("--samples", type=int, default=100, help="收集样本数量")
    parser.add_argument("--interval", type=float, default=5.0, help="截图间隔（秒）")
    parser.add_argument("--headless", action="store_true", help="使用无头模式运行浏览器")
    args = parser.parse_args()

    collector = DataCollector(headless=args.headless)

    # 运行收集
    asyncio.run(collector.collect(num_samples=args.samples, interval=args.interval))

    # 分割数据集
    collector.split_dataset()
