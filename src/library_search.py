"""图书馆还书机器人。Python 3.9+，只使用标准库。坐标单位为 5 cm。"""

from functools import lru_cache
from heapq import heappop, heappush
from math import hypot, sqrt

W, H = 240, 140
S, G = (20, 60), (220, 60)
SHELVES = [
    (x, y, x + 20, top) for x in (45, 110, 175) for y, top in ((12, 48), (72, 108))
]
CART = (110, 62, 130, 72)
MOVES = [(dx, dy, hypot(dx, dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


@lru_cache(None)
def distance(x, y, cart):
    """机器人中心到最近墙、书架或书车的欧氏距离。"""
    d = min(x, y, W - x, H - y)
    for a, b, c, e in SHELVES + ([CART] if cart else []):
        d = min(d, hypot(max(a - x, 0, x - c), max(b - y, 0, y - e)))
    return d


def plan(cart, margin_cm, mode="octile", trace=None, *, diameter_cm=60):
    """返回路径、米制长度、车身外缘最小净距（cm）和有效出队数。
    trace 可传入空列表记录搜索顺序。它与最终路径的前驱链不同。
    """
    if mode not in MODES or margin_cm < 0 or diameter_cm <= 0:
        raise ValueError("请检查方法、直径和净距")
    radius = diameter_cm / 10
    limit = radius + margin_cm / 5

    if min(distance(*S, cart), distance(*G, cart)) < limit:
        raise ValueError("起终点净距不足")

    def estimate(p):
        dx, dy = abs(G[0] - p[0]), abs(G[1] - p[1])
        # Dijkstra 令 h=0。两种 A* 仅改变估计函数，仍共用八方向移动。
        if mode == "dijkstra":
            return 0
        if mode == "euclidean":
            return hypot(dx, dy)
        return max(dx, dy) + (sqrt(2) - 1) * min(dx, dy)

    best, parent = {S: 0}, {S: None}
    queue = [(estimate(S), 0, S)]
    expanded = 0
    while queue:
        _, neg_g, p = heappop(queue)
        g = -neg_g
        if g > best[p]:
            continue
        expanded += 1
        if trace is not None:
            trace.append(p)
        if p == G:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            path.reverse()
            clearance = min(
                distance((x + u) / 2, (y + v) / 2, cart)
                for (x, y), (u, v) in zip(path, path[1:])
            )
            clearance = min(clearance, *(distance(*s, cart) for s in path))
            return path, g / 20, (clearance - radius) * 5, expanded
        x, y = p
        for dx, dy, cost in MOVES:
            q = (x + dx, y + dy)
            new_g = g + cost
            if new_g >= best.get(q, float("inf")) - 1e-10:
                continue
            # 矩形边界落在整数格线上。单位斜步距角点最近处只可能是端点或中点。
            if distance(*q, cart) < limit or (
                dx and dy and distance(x + dx / 2, y + dy / 2, cart) < limit
            ):
                continue
            # 找到更短的路时，将 q 的前驱更新为 p，终点出队后沿前驱回溯。
            best[q], parent[q] = new_g, p
            heappush(queue, (round(new_g + estimate(q), 9), -new_g, q))
    raise ValueError("没有可行路径")


MODES = ("dijkstra", "euclidean", "octile")


def benchmark(repeats=21):
    """先预热距离缓存，再轮换三种方法的运行顺序。计时包含路径回溯和净距计算。"""
    from statistics import median
    from time import perf_counter_ns

    records = {}
    for margin in (5, 10):
        batch = {m: [] for m in MODES}
        ref = {m: plan(True, margin, m)[1:] for m in MODES}
        for i in range(repeats):
            k = i % len(MODES)
            for mode in MODES[k:] + MODES[:k]:
                start = perf_counter_ns()
                result = plan(True, margin, mode)
                batch[mode].append((perf_counter_ns() - start) / 1e6)
                assert result[1:] == ref[mode]
        for m in MODES:
            length, gap, n = ref[m]
            assert abs(length - ref["dijkstra"][0]) < 1e-8 and gap >= margin
            print(
                f"{margin:2} cm  {m:10} {length:8.4f} m  {n:6} nodes  {median(batch[m]):7.2f} ms"
            )
        records[margin] = batch
    return records


def sweep():
    """改变净距要求，并独立用 Dijkstra 复核 A* 的路长。"""
    for cart, s in [(False, 10)] + [(True, i) for i in range(1, 21)]:
        _path, length, gap, n = plan(cart, s)
        other = plan(cart, s, "dijkstra")
        assert abs(length - other[1]) < 1e-8 and gap >= s and other[2] >= s
        yield cart, s, length, gap, n, other[3]


if __name__ == "__main__":
    benchmark()
    print("书车  要求(cm)  路长(m)  最小净距(cm)  出队节点数(A* / Dijkstra)")
    for cart, s, length, gap, n, total in sweep():
        print(
            f"{'有' if cart else '无'} {s:7} {length:10.4f} {gap:10.3f}      {n:6} / {total}"
        )
