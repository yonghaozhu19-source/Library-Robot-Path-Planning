"""从真实有效出队顺序生成 README 演示。"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import lab_results as lab  # noqa: E402 - 从本项目的 src 目录加载


def animation():
    results = lab.compare(True, 10)
    bg = lab.background(True, 10)
    frames = []
    times = []
    steps = (
        [0, 100, 350, 700, 1000, 1500, 2000] + list(range(2500, 16000, 500)) + [16048]
    )
    for step in steps:
        canvas = Image.new("RGB", (1176, 421), "#F2F7F8")
        d = ImageDraw.Draw(canvas)
        lab.label(
            d,
            23,
            33,
            "书车停放   /   直径 60 cm   ·   单侧净距 10 cm",
            19,
            lab.INK,
            True,
        )
        lab.label(
            d, 1152, 33, f"同步回放     {step:,} / 16,048", 18, lab.TEAL, True, "rm"
        )
        d.rectangle((24, 61, 1152, 65), fill="#D9E7E9")
        d.rectangle((24, 61, 24 + 1128 * step / 16048, 65), fill=lab.TEAL)
        for i, v in enumerate(results):
            x = 24 + i * 381
            lab.label(d, x, 99, lab.NAMES[i], 20, lab.INK, True)
            lab.label(
                d, x + 366, 99, f"{min(step, v.count):,} 点", 16, lab.TEAL, True, "rm"
            )
            canvas.paste(lab.panel(bg, v, step, 366), (x, 123))
            msg = (
                f"已到达   {v.length:.4f} m"
                if step >= v.count
                else "正在搜索"
                if step
                else "从 S 出发"
            )
            lab.label(
                d, x, 362, msg, 18, lab.TEAL if step < v.count else lab.ROUTE, True
            )
        lab.label(
            d,
            24,
            400,
            "按有效出队数同步     /     青色为已搜索区域，橙红线为最终路径。播放时长不代表算法耗时。",
            15,
            lab.MID,
        )
        frames.append(canvas)
        times.append(2300 if step == 16048 else 1200 if step == 2000 else 130)
    frames[0].save(
        ROOT / "docs/search.gif",
        save_all=True,
        append_images=frames[1:],
        duration=times,
        loop=0,
    )
    lab.figure(True, 10, results).save(ROOT / "docs/comparison.png")
    lab.curve(list(lab.lib.sweep())).save(ROOT / "docs/clearance.png")


if __name__ == "__main__":
    animation()
