# 图书馆还书机器人的全局路径规划

一辆停在书架旁的书车把通道收窄到 **70 cm**。机器人要从还书台 S 驶向分拣区 G。两侧各留 10 cm 时，直径 60 cm 的机器人需要绕行，换成 50 cm 车身就能通过。两条路线相差约 **2.99 m**。

[下载 Windows x64 版](https://github.com/yonghaozhu19-source/Library-Robot-Path-Planning/releases/download/v1.0.0/LibraryRobot-v1.0.0-Windows-x64.zip) · [上机实验指南](docs/experiments.md) · [算法源码](src/library_search.py) · [示例数据](examples/diameter.csv)

![三种方法按实际出队顺序回放。青色表示已搜索节点，橙红线表示回溯所得路径](docs/search.gif)

三种方法共用同一张八邻域地图。上图按有效出队数对齐，方便观察搜索区域。实际运行耗时由程序独立测量。

## 快速开始

**Windows 免安装版**　下载上方 ZIP，完整解压，双击 `LibraryRobot.exe`。只需本机有微软雅黑等中文字体。程序未签名，也无需联网。GitHub 自动附带的 Source code 压缩包只包含源码。

**Python 源码版**　下载源码并解压，在项目根目录执行以下命令。Windows 用户也可在安装依赖后双击 `run.cmd`。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\lab.py
```

图形界面使用 Tkinter 和 Pillow。Windows 已测试 Python 3.9、3.14。其他系统可在带 Tk 和中文字体的 Python 环境中运行 `python src/lab.py`，未做桌面兼容性验证。只想看数值时，运行 `python src/try_plan.py`，无需安装第三方包。

## 先试这三个操作

1. **比较搜索范围**　保持初始设置，点「前 2,000 点」，看哪一种搜索先到达书车附近。再点「继续播放」，观察搜索如何绕过障碍。
2. **改变车身直径**　单侧净距保持 10 cm，直径从 60 改到 50 cm。点「导出本组」，核对路径长度和最后一步的前驱。
3. **找到临界值**　恢复 60 cm 车身，依次选择 5 cm 和 6 cm。每侧多留 1 cm，所需通道宽度从 70 cm 变为 72 cm，最短路从 10.2071 m 增至 13.0811 m。

![相同地图上的搜索过程与最终路径](docs/comparison.png)

## 对照结果

停放书车，单侧净距要求为 10 cm。每一行中三种方法都找到了相同长度的最短路，具体经过的节点可以不同。

| 直径 | 最短路 | Dijkstra 出队数 | A* 欧氏距离 | A* 八方向距离 |
|---|---:|---:|---:|---:|
| 60 cm | 13.1983 m | 16,048 | 10,003 | 7,965 |
| 50 cm | 10.2071 m | 15,482 | 1,879 | 872 |

还有一组有趣的对照。直径 60 cm、净距 5 cm 与直径 50 cm、净距 10 cm 的膨胀半径都是 35 cm。两组的可行节点和边完全相同，同一算法的搜索顺序也相同，但实际车身到障碍物的最小距离相差 5 cm。

## 复现实验

点「复现全部实验」使用固定参数生成三种方法的对比图、两组直径对照、1 至 20 cm 的净距扫描、移走书车的对照和逐次计时记录。每个计时条件预热后轮换运行 21 次，取中位数。机器负载会影响耗时。

点「打开记录」查看最近一次导出。所有输出默认保存在用户主目录下的 `LibraryRobot/实验记录`，按时间分组。详见[字段、原理和复现说明](docs/experiments.md)。

| 文件 | 用途 |
|---|---|
| [library_search.py](src/library_search.py) | 地图、碰撞检测、最短路搜索、计时与净距扫描 |
| [try_plan.py](src/try_plan.py) | 只改直径、净距和书车状态即可运行的练习 |
| [lab.py](src/lab.py) · [lab_results.py](src/lab_results.py) | 交互回放、绘图与结果导出 |
| [tests](tests) · [tools](tools) | 回归测试、演示生成及 Windows 打包 |

这是《移动机器人定位与导航》的静态栅格仿真。假设机器人能原地转向，未建模行人、定位误差、转向耗时和运动控制误差。几何上刚好通过的情形只用于观察临界值。
