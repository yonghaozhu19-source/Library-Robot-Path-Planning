"""用 PyCharm 运行。先按默认参数运行，再只改一项，比较输出。"""

import library_search as nav

DIAMETER_CM = 60  # 改成 50，再次运行。想一想 70 cm 宽的窄道还能不能走？
MARGIN_CM = 10  # 单侧净距，单位 cm
CART = True  # 改为 False 表示移走书车


def main():
    required = DIAMETER_CM + 2 * MARGIN_CM
    print(f"车身直径 {DIAMETER_CM} cm，单侧要求 {MARGIN_CM} cm，至少需要 {required} cm")
    print(f"中间通道宽 {70 if CART else 120} cm")
    for method in nav.MODES:
        try:
            path, length, gap, count = nav.plan(
                CART, MARGIN_CM, method, diameter_cm=DIAMETER_CM
            )
        except ValueError as exc:
            print(method, exc)
            continue
        print(
            f"{method:10}  路长 {length:.4f} m，最小净距 {gap:.2f} cm，出队 {count} 个节点"
        )
        print(f"终点 {path[-1]} 的前驱为 {path[-2]}（栅格坐标）")


if __name__ == "__main__":
    main()
