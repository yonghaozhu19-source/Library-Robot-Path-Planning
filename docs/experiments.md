# 上机实验指南

[返回首页](../README.md)

## 地图和搜索规则

地图宽 12 m、高 7 m，原点在左下角，栅格间距 5 cm。S 位于 (1, 3) m，G 位于 (11, 3) m。六个固定矩形表示书架，另一个可移除矩形表示书车。以机器人半径加单侧要求净距作为膨胀半径。中心与障碍物或墙面的距离等于该半径时允许通过。

每步直移代价为 1，斜移为 √2，乘以 0.05 得到米数。检查每步端点及斜步中点。这个简化依赖矩形边界对齐网格和单位步长，对任意形状或更长的运动段需要重新设计碰撞检测。

设 a、b 为当前节点离目标横向和纵向相差的格数。队列按 f = g + h 从小到大排序，其中 g 是从起点到当前点的已知最小代价。相同优先级先取 g 较大者，之后按坐标排序。

| 方法 | h | 含义 |
|---|---|---|
| Dijkstra | 0 | 只比较已走代价 |
| A* 欧氏距离 | √(a² + b²) | 以两点直线距离估计余程 |
| A* 八方向距离 | max(a,b) + (√2 − 1) min(a,b) | 以无障碍时八方向最短路估计余程 |

只有 A* 使用剩余距离估计。两种 A* 的估计都不高估，且满足一致性条件。**前驱**是沿当前最佳路径到达某一点之前经过的点。发现更短路线时，程序更新代价和前驱。终点首次有效出队后，沿前驱回溯到起点并反转，就得到完整路径。计数包含起点和终点，跳过队列中过期的条目。

## 用自己的数据回答三个问题

1. 同一张地图上的最短路径是否唯一？保持直径 60 cm、净距 10 cm 并停放书车，点「导出本组」。比较三种方法对应的终点前驱，再看三者的路长。
2. 路程什么时候发生跳变？对比直径 60 cm 时净距从 5 增至 6 cm 的结果。尝试用通道宽度解释，再移走书车验证。
3. 车身缩小是否等效于减少净距？分别设置 60 cm 与 5 cm、50 cm 与 10 cm，核对出队顺序和实际净距。也可以在 [try_plan.py](../src/try_plan.py) 中只修改 DIAMETER_CM 后重新运行。

![固定车身直径为 60 cm，扫描 1 至 20 cm](clearance.png)

## 如何保存和解释结果

- 「导出本组」记录当前参数的完整搜索结果，无论回放停在哪里。路径与前驱、搜索顺序两张表均采用米制坐标。前驱与上一次出队的节点可能不同。
- 「复现全部实验」按固定设置运行。在 60 cm 直径下比较 5 和 10 cm 净距。计时包含搜索、回溯和净距计算，排除绘图。逐次耗时 CSV 共 126 条记录。额外的直径对照 CSV 使用栅格坐标记录前驱，乘 0.05 即为米。净距扫描含一个无书车的对照和 20 个有书车的样本。
- [直径样例](../examples/diameter.csv) · [扫描样例](../examples/clearance.csv)。测得的耗时请以本机结果为准。

<details>
<summary>课程实验初版界面</summary>

![初版图形界面，展示 60 cm 车身与 10 cm 单侧净距](prototype.png)

v1.0.0 增加了直径选择框，「复现整份报告」改为「复现全部实验」。

</details>

## 验证与打包

在项目根目录运行以下命令。测试包含路径连通性、净距、节点数、等效膨胀半径、无书车直行和数据导出。

```sh
python -m unittest discover -s tests -v
python tools/demo.py
```

Windows x64 可在独立虚拟环境中构建。发行包使用 CPython 3.14.4、Pillow 13.0.0 和 PyInstaller 6.22.3。使用带 Tcl/Tk 的标准 Python 安装。

```powershell
python -m pip install Pillow==13.0.0 PyInstaller==6.22.3
python tools/build_windows.py
Start-Process -FilePath .\dist\LibraryRobot.exe -ArgumentList '--self-test' -Wait -PassThru
```

自测会在临时目录初始化 Tk、渲染两组直径、执行批量实验并核对输出。退出码 0 表示自测通过。

## 延伸阅读

- Dijkstra (1959). [A note on two problems in connexion with graphs](https://doi.org/10.1007/BF01386390).
- Hart, Nilsson & Raphael (1968). [A Formal Basis for the Heuristic Determination of Minimum Cost Paths](https://doi.org/10.1109/TSSC.1968.300136).
- LaValle (2006). [Planning Algorithms, §4.3](https://lavalle.pl/planning/book.pdf#page=87).
