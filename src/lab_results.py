"""复用原报告的 library_search.py。运行实验、记录轨迹并生成插图。"""

import csv
import sys
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont

import library_search as lib

OUT = Path.home() / "LibraryRobot" / "实验记录"
INK, MID, TEAL = "#163449", "#506B7C", "#006F67"
WASH, SEARCH, ROUTE = "#E5EDF1", "#84D3C4", "#D54F1B"
NAMES = ["Dijkstra", "A* · 欧氏距离", "A* · 八方向距离"]
FORMULAS = ["f = g", "h = √(a² + b²)", "h = max(a,b) + (√2 − 1) min(a,b)"]
W, H = lib.W, lib.H


@dataclass
class Result:
    order: list
    path: list
    length: float
    gap: float
    count: int


def compare(cart, margin, diameter=60):
    results = []
    for key in lib.MODES:
        order = []
        res = Result(order, *lib.plan(cart, margin, key, order, diameter_cm=diameter))
        assert res.count == len(order) and res.gap + 1e-8 >= margin
        assert res.path[0] == lib.S and res.path[-1] == lib.G
        results.append(res)
    assert max(v.length for v in results) - min(v.length for v in results) < 1e-8
    return results


@lru_cache(maxsize=6)
def background(cart, margin, diameter=60):
    image = Image.new("RGB", (W + 1, H + 1), WASH)
    d = ImageDraw.Draw(image)
    d.point(
        [
            (x, y)
            for y in range(H + 1)
            for x in range(W + 1)
            if lib.distance(x, y, cart) >= diameter / 10 + margin / 5
        ],
        fill="white",
    )
    for box in lib.SHELVES:
        d.rectangle(box, fill="#577487")
    if cart:
        d.rectangle(lib.CART, fill="#DA953D")
    return image


@lru_cache(None)
def font(size, bold=False):
    for face in (
        ("msyhbd.ttc" if bold else "msyh.ttc"),
        "msyh.ttc",
        "simhei.ttf",
        "NotoSansCJK-Regular.ttc",
        "PingFang.ttc",
        "wqy-zenhei.ttc",
    ):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    raise RuntimeError("绘图需要中文字体，请安装 Noto Sans CJK 或微软雅黑。")


def panel(base, result, step, width):
    """按实际有效出队顺序画图。用节点数作为横向对比基准，不用渲染时间。"""
    img = base.copy()
    if step:
        ImageDraw.Draw(img).point(result.order[:step], fill=SEARCH)
    height = round(width * (H + 1) / (W + 1))
    img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize(
        (width, height), Image.Resampling.NEAREST
    )
    d = ImageDraw.Draw(img)
    k = width / (W + 1)

    def xy(point):
        return (
            round((point[0] + 0.5) * k),
            round((H - point[1] + 0.5) * height / (H + 1)),
        )

    if step >= result.count:
        d.line(
            [xy(p) for p in result.path],
            fill=ROUTE,
            width=max(3, round(k * 1.65)),
            joint="curve",
        )
    elif step:
        x, y = xy(result.order[step - 1])
        q = max(3, round(k * 1.6))
        d.ellipse((x - q, y - q, x + q, y + q), fill=TEAL)
    for p, name in [(lib.S, "S"), (lib.G, "G")]:
        x, y = xy(p)
        q = max(4, round(k * 2.8))
        d.ellipse(
            (x - q, y - q, x + q, y + q),
            fill="white",
            outline=INK,
            width=max(2, round(k)),
        )
        d.text(
            (x, y - q - 3),
            name,
            anchor="mb",
            font=font(max(12, round(k * 7)), True),
            fill=INK,
        )
    d.rectangle(
        (0, 0, width - 1, height - 1), outline="#ACBFCA", width=max(1, round(k / 2))
    )
    return img


def label(d, x, y, text, size=28, color=INK, bold=False, anchor="lm"):
    d.text((x, y), text, font=font(size, bold), fill=color, anchor=anchor)


def figure(cart, margin, results, diameter=60):
    out = Image.new("RGB", (2220, 1270), "white")
    d = ImageDraw.Draw(out)
    label(d, 61, 67, "全局路径规划   /   搜索范围对比", 45, INK, True)
    label(
        d,
        2160,
        69,
        ("书车停放" if cart else "书车移走")
        + f"     直径 {diameter} cm     单侧净距 {margin} cm",
        30,
        MID,
        False,
        "rm",
    )
    d.line((60, 123, 2160, 123), fill=TEAL, width=3)
    bg = background(cart, margin, diameter)
    for i, res in enumerate(results):
        x = 60 + i * 710
        label(d, x, 178, NAMES[i], 36, TEAL, True)
        label(
            d,
            x,
            236,
            f"已处理 {min(2000, res.count):,} 个节点"
            + ("（已到达）" if res.count <= 2000 else ""),
            28,
            MID,
        )
        out.paste(panel(bg, res, 2000, 680), (x, 268))
        label(d, x, 716, f"搜索完成    {res.count:,} 个节点", 30, INK, True)
        out.paste(panel(bg, res, res.count, 680), (x, 751))
        label(
            d,
            x,
            1193,
            f"路长 {res.length:.4f} m     最小净距 {res.gap:.2f} cm",
            29,
            MID,
        )
    label(
        d,
        60,
        1242,
        "青色为已搜索区域，浅灰色为障碍物膨胀区，橙红线为最终路径。各算法到达终点后停止搜索。",
        24,
        MID,
    )
    return out


def write_csv(folder, name, cols, records):
    with (folder / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(cols.split())
        writer.writerows(records)


def new_dir(prefix):
    folder = OUT / (datetime.now().strftime("%Y%m%d_%H%M%S_%f_") + prefix)
    folder.mkdir(parents=True)
    return folder


def save_run(cart, margin, results, diameter=60):
    state = "停放" if cart else "移走"
    folder = new_dir(f"书车{state}_直径{diameter}_净距{margin}cm")
    figure(cart, margin, results, diameter).save(folder / "三种方法搜索对比.png")
    write_csv(
        folder,
        "本次结果.csv",
        "书车 直径_cm 单侧要求_cm 方法 最短路_m 最小净距_cm 有效出队数",
        [
            (
                state,
                diameter,
                margin,
                name,
                round(v.length, 6),
                round(v.gap, 6),
                v.count,
            )
            for name, v in zip(NAMES, results)
        ],
    )
    write_csv(
        folder,
        "路径与前驱.csv",
        "方法 路径序号 x_m y_m 前驱x_m 前驱y_m",
        (
            (
                name,
                i,
                x / 20,
                y / 20,
                *([a / 20 for a in v.path[i - 1]] if i else ["", ""]),
            )
            for name, v in zip(NAMES, results)
            for i, (x, y) in enumerate(v.path)
        ),
    )
    write_csv(
        folder,
        "搜索顺序.csv",
        "方法 出队序号 x_m y_m",
        (
            (name, i, x / 20, y / 20)
            for name, v in zip(NAMES, results)
            for i, (x, y) in enumerate(v.order, 1)
        ),
    )
    return folder


def curve(rows):
    out = Image.new("RGB", (1650, 830), "white")
    d = ImageDraw.Draw(out)
    label(d, 65, 66, "单侧净距要求与最短路长度", 41, INK, True)
    label(
        d, 1572, 67, "书车停放   /   八方向 A* 与 Dijkstra 复核", 28, MID, False, "rm"
    )
    label(d, 65, 144, "最短路长度 / m", 26, MID)

    def x(a):
        return 128 + (a - 1) * 74

    def y(b):
        return 688 - (b - 10) * 122

    for j in range(10, 15):
        d.line((128, y(j), x(20), y(j)), fill="#CAD8DF", width=2)
        label(d, 90, y(j), str(j), 26, MID, False, "rm")
    for i in range(1, 21):
        label(d, x(i), 727, str(i), 25, MID, False, "mm")
    label(d, 1572, 785, "要求净距 / cm", 26, MID, False, "rm")
    data = [(s, dist) for cart, s, dist, *_ in rows if cart]
    for (a, b), (u, v) in zip(data, data[1:]):
        d.line(
            (x(a), y(b), x(u), y(v)),
            fill=MID if a == 5 else ROUTE if a < 5 else TEAL,
            width=5,
        )
    for a, b in data:
        col = ROUTE if a <= 5 else TEAL
        xx, yy = x(a), y(b)
        d.ellipse(
            (xx - 10, yy - 10, xx + 10, yy + 10), fill="white", outline=col, width=5
        )
        if a in (1, 6, 10, 20):
            label(d, xx, yy - 36, f"{b:.2f} m", 27, col, True, "mm")
    label(
        d,
        620,
        498,
        f"5 cm 到 6 cm    路程增加 {data[5][1] - data[4][1]:.2f} m",
        34,
        INK,
        True,
    )
    return out


def reproduce(progress=lambda msg: None):
    progress("正在轮换运行三种方法，分别测量 5 cm、10 cm 两组，每种 21 次…")
    times = lib.benchmark()
    progress("正在扫描 1 至 20 cm，并用 Dijkstra 逐一复核…")
    sweep = list(lib.sweep())
    folder = new_dir("完整复现")
    write_csv(
        folder,
        "逐次耗时.csv",
        "单侧要求_cm 方法 轮次 毫秒",
        (
            (s, name, i, t)
            for s, batch in times.items()
            for key, name in zip(lib.MODES, NAMES)
            for i, t in enumerate(batch[key], 1)
        ),
    )
    rows = []
    for s, batch in times.items():
        results = compare(True, s)
        figure(True, s, results).save(folder / f"三种方法搜索对比_{s}cm.png")
        for name, key, v in zip(NAMES, lib.MODES, results):
            rows.append(
                (s, name, round(v.length, 6), v.count, round(median(batch[key]), 4))
            )
    write_csv(
        folder,
        "算法对比.csv",
        "单侧要求_cm 方法 最短路_m 有效出队数 21次中位耗时_ms",
        rows,
    )
    write_csv(
        folder,
        "净距扫描.csv",
        "书车 单侧要求_cm 路长_m 八方向A星最小净距_cm 八方向A星节点数 Dijkstra节点数",
        (
            ("停放" if car else "移走", s, round(d, 6), round(g, 6), n, k)
            for car, s, d, g, n, k in sweep
        ),
    )
    small = compare(True, 10, 50)
    figure(True, 10, small, 50).save(folder / "直径50净距10.png")
    write_csv(
        folder,
        "直径对照.csv",
        "直径_cm 单侧要求_cm 方法 最短路_m 节点数 终点前驱x_格 终点前驱y_格",
        [
            (diameter, 10, name, round(v.length, 6), v.count, *v.path[-2])
            for diameter, group in [(60, compare(True, 10)), (50, small)]
            for name, v in zip(NAMES, group)
        ],
    )
    curve(sweep).save(folder / "净距与最短路.png")
    (folder / "运行说明.txt").write_text(
        f"{datetime.now():%Y-%m-%d %H:%M:%S}    Python {sys.version.split()[0]}\n"
        "调用 library_search.py 的 benchmark 和 sweep。时间包含搜索、路径回溯、净距计算，不包含绘图。\n"
        "每组先预热，再轮换顺序各测 21 次。耗时受机器负载影响。坐标原点在左下角。\n",
        encoding="utf-8-sig",
    )
    return folder
