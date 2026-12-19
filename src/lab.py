"""运行此文件打开交互实验。搜索算法在 library_search.py 中。"""

import ctypes
import os
import subprocess
import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from tkinter import messagebox, ttk

from PIL import ImageTk

import lab_results as lab

BG, WHITE, LINE = "#F0F5F6", "#FFFFFF", "#D9E6E8"
INK, TEAL, MID = lab.INK, lab.TEAL, lab.MID


class Lab:
    def __init__(self, root):
        self.root = root
        root.title("图书馆还书机器人 · 全局路径规划实验")
        root.configure(bg=BG)
        self.k = min(
            1.45,
            max(1, root.winfo_fpixels("1i") / 96),
            (root.winfo_screenwidth() - 48) / 1190,
            (root.winfo_screenheight() - 105) / 752,
        )
        px = self.px
        self.work = ThreadPoolExecutor(max_workers=1)
        self.msg = Queue()
        self.timer = None
        self.busy = False
        self.last = lab.OUT
        self.results = []
        self.diameter = tk.StringVar(value="60")
        self.cart = tk.BooleanVar(value=True)
        self.margin = tk.StringVar(value="10")
        self.column = px(364)
        self.images, self.values, self.counts = [], [], []
        self.controls = []
        wrap = tk.Frame(root, bg=BG)
        wrap.pack(padx=px(24), pady=px(16), expand=True)

        def row(bg=BG, pad=0):
            box = tk.Frame(wrap, bg=bg)
            box.pack(fill="x", pady=px(pad))
            return box

        header = row()
        self.txt(header, "图书馆还书机器人", 25, INK, True).pack(side="left")
        self.txt(header, "   /   全局路径规划实验", 16, MID).pack(side="left")
        self.btn(header, "打开记录", self.open_records).pack(side="right")
        self.btn(header, "复现全部实验", self.batch, lock=True).pack(
            side="right", padx=px(10)
        )
        top = row(WHITE, 12)
        self.txt(top, "单侧净距", 16, INK, True).pack(
            side="left", padx=(px(16), px(8)), pady=px(15)
        )
        self.combo = ttk.Combobox(
            top,
            textvariable=self.margin,
            width=3,
            state="readonly",
            values=tuple(range(1, 21)),
            font=self.font(17, True),
        )
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.run())
        self.txt(top, " cm   ", 15).pack(side="left")
        for s in [5, 6, 10]:
            self.btn(top, f"{s} cm", lambda v=s: self.preset(v), lock=True).pack(
                side="left", padx=px(3)
            )
        self.txt(top, "   直径", 15, INK, True).pack(side="left", padx=px(5))
        self.size = ttk.Combobox(
            top,
            textvariable=self.diameter,
            width=3,
            state="readonly",
            values=(50, 60),
            font=self.font(17, True),
        )
        self.size.pack(side="left")
        self.size.bind("<<ComboboxSelected>>", lambda e: self.run())
        self.txt(top, " cm", 15).pack(side="left")
        toggle = tk.Checkbutton(
            top,
            text="停放书车",
            variable=self.cart,
            command=self.run,
            font=self.font(16),
            bg=WHITE,
            activebackground=WHITE,
            fg=INK,
            cursor="hand2",
        )
        toggle.pack(side="left", padx=px(18))
        self.controls.append(toggle)
        self.btn(top, "重新运行", self.run, True, True).pack(side="right", padx=px(13))
        self.scene = self.txt(top, "", 14, TEAL, True)
        self.scene.pack(side="right", padx=px(8))
        cards = row()
        for i, name in enumerate(lab.NAMES):
            card = tk.Frame(cards, bg=WHITE)
            card.pack(side="left", padx=(0, px(12) if i < 2 else 0))
            self.txt(card, name, 19, INK, True).pack(
                anchor="w", padx=px(13), pady=(px(12), 0)
            )
            self.txt(card, lab.FORMULAS[i], 14, MID).pack(
                anchor="w", padx=px(13), pady=(0, px(9))
            )
            view = tk.Label(card, bg=WHITE, bd=0)
            view.pack(padx=px(10))
            self.images.append(view)
            count = self.txt(card, "", 17, TEAL, True)
            count.pack(anchor="w", padx=px(13), pady=(px(9), px(1)))
            self.counts.append(count)
            val = self.txt(card, "", 15, MID)
            val.pack(anchor="w", padx=px(13), pady=(0, px(11)))
            self.values.append(val)
        legend = row(pad=7)
        for word, color in [
            ("已搜索", "#51B4A5"),
            ("膨胀区", "#CDDBE2"),
            ("书架", "#577487"),
            ("书车", "#DA953D"),
            ("最短路", lab.ROUTE),
        ]:
            self.txt(legend, "■", 16, color).pack(side="left")
            self.txt(legend, word + "    ", 14, MID).pack(side="left")
        self.txt(legend, "S 还书台     G 分拣区     |     每格 5 cm", 14, MID).pack(
            side="right"
        )
        play = row(WHITE)
        self.play = self.btn(play, "播放搜索", self.toggle_play, True, True)
        self.play.pack(side="left", padx=px(12), pady=px(11))
        self.btn(play, "前 2,000 点", lambda: self.jump(2000), lock=True).pack(
            side="left"
        )
        self.slider = tk.Scale(
            play,
            orient="horizontal",
            from_=0,
            to=1,
            showvalue=0,
            bg=WHITE,
            bd=0,
            troughcolor="#CBE2DE",
            activebackground=TEAL,
            sliderlength=px(20),
            width=px(13),
            highlightthickness=0,
            command=self.slide,
        )
        self.slider.pack(side="left", padx=px(14), expand=True, fill="x")
        self.slider.bind("<ButtonPress-1>", lambda e: self.pause(), add="+")
        self.progress = self.txt(play, "", 15, MID, True)
        self.progress.config(width=15)
        self.progress.pack(side="left")
        self.btn(play, "看终点", lambda: self.jump(self.end), lock=True).pack(
            side="left", padx=px(10)
        )
        self.btn(play, "导出本组", self.export, lock=True).pack(
            side="left", padx=(0, px(12))
        )
        self.status = self.txt(row(), "", 15, TEAL, True)
        self.status.pack(anchor="w", pady=(px(12), px(3)))
        self.txt(
            row(),
            "拖动进度条按出队数对齐三种搜索。导出包含完整路径、前驱、搜索顺序和对比图。批量复现使用固定参数。",
            14,
            MID,
        ).pack(anchor="w")
        self.redraw(0, blank=True)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.run()

    def px(self, n):
        return round(n * self.k)

    def font(self, n, bold=False):
        return ("Microsoft YaHei UI", -self.px(n), "bold" if bold else "normal")

    def txt(self, box, text, n=15, fg=INK, bold=False):
        return tk.Label(
            box,
            text=text,
            font=self.font(n, bold),
            fg=fg,
            bg=box["bg"],
            bd=0,
            padx=0,
            pady=0,
        )

    def btn(self, box, text, cmd, main=False, lock=False):
        button = tk.Button(
            box,
            text=text,
            command=cmd,
            relief="flat",
            bd=0,
            bg=TEAL if main else "#DBEBEB",
            activebackground="#BDDCD7",
            fg=WHITE if main else TEAL,
            font=self.font(15, True),
            padx=self.px(13),
            pady=self.px(7),
            cursor="hand2",
        )
        if lock:
            self.controls.append(button)
        return button

    def preset(self, v):
        self.margin.set(str(v))
        self.run()

    def pause(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = None
        self.play.config(
            text="继续播放"
            if self.results and self.slider.get() < self.end
            else "播放搜索"
        )

    def jump(self, n):
        self.pause()
        self.slider.set(min(self.end, n))
        self.redraw(self.slider.get())

    def slide(self, value):
        if self.results:
            self.redraw(int(value))

    def toggle_play(self):
        if self.timer is not None:
            self.pause()
            return
        if self.slider.get() >= self.end:
            self.slider.set(0)
        self.play.config(text="暂停搜索")
        self.tick()

    def tick(self):
        if self.slider.get() >= self.end:
            self.pause()
            return
        self.slider.set(min(self.end, self.slider.get() + 85))
        self.timer = self.root.after(38, self.tick)

    def redraw(self, n, blank=False):
        for i, target in enumerate(self.images):
            if blank:
                img = lab.Image.new(
                    "RGB", (self.column, round(self.column * 141 / 241)), BG
                )
                self.counts[i].config(text="准备地图")
                self.values[i].config(text="等待计算")
            else:
                v = self.results[i]
                img = lab.panel(self.bg, v, n, self.column)
                self.counts[i].config(text=f"已出队  {min(n, v.count):,} / {v.count:,}")
                self.values[i].config(
                    text=(
                        f"路长 {v.length:.4f} m    最小净距 {v.gap:.2f} cm"
                        if n >= v.count
                        else "搜索中，尚未到达终点"
                    )
                )
            target.pic = ImageTk.PhotoImage(img)
            target.config(image=target.pic)
        if not blank:
            self.progress.config(text=f"{n:,} / {self.end:,}")
            if self.timer is None:
                self.pause()

    def task(self, note, fn, done):
        if self.busy:
            return
        self.pause()
        self.status.config(text=note)
        self.busy = True
        self.size.config(state="disabled")
        self.combo.config(state="disabled")
        self.slider.config(state="disabled")
        for item in self.controls:
            item.config(state="disabled")
        future = self.work.submit(fn)

        def poll():
            try:
                while True:
                    self.status.config(text=self.msg.get_nowait())
            except Empty:
                pass
            if not future.done():
                self.root.after(60, poll)
                return
            self.busy = False
            self.size.config(state="readonly")
            self.combo.config(state="readonly")
            self.slider.config(state="normal")
            for item in self.controls:
                item.config(state="normal")
            try:
                done(future.result())
            except Exception as e:  # noqa: BLE001 - 工作线程的异常须反馈到界面
                self.status.config(text="操作未完成，请检查提示后重新运行")
                messagebox.showerror("实验异常", str(e))

        self.root.after(40, poll)

    def run(self):
        diameter = int(self.diameter.get())
        s = int(self.margin.get())
        cart = self.cart.get()

        def finish(data):
            self.results, self.bg = data
            self.end = max(v.count for v in self.results)
            self.slider.config(to=self.end)
            self.jump(self.end)
            needed = diameter + s * 2
            self.scene.config(
                text=f"中间通道 {70 if cart else 120} cm    需要 {needed} cm"
            )
            desc = (
                "上方绕行" if cart and needed > 70 else "穿过窄道" if cart else "直行"
            )
            pct = 100 * (1 - self.results[2].count / self.results[0].count)
            self.status.config(
                text=f"{desc}    ·    三种方法的最短路长度相同。八方向 A* 比 Dijkstra 少处理 {pct:.1f}% 的节点。"
            )

        self.task(
            "正在计算三种搜索方法…",
            lambda: (lab.compare(cart, s, diameter), lab.background(cart, s, diameter)),
            finish,
        )

    def saved(self, folder):
        self.last = folder
        self.status.config(
            text=f"已保存至  实验记录 / {folder.name}     点击右上角“打开记录”查看。"
        )

    def export(self):
        cart, s = self.cart.get(), int(self.margin.get())
        diameter = int(self.diameter.get())
        self.task(
            "正在保存本组对比图与 CSV…",
            lambda: lab.save_run(cart, s, self.results, diameter),
            self.saved,
        )

    def batch(self):
        self.task("开始计时…", lambda: lab.reproduce(self.msg.put), self.saved)

    def open_records(self):
        self.last.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(self.last)
        else:
            subprocess.Popen(
                ["open" if sys.platform == "darwin" else "xdg-open", str(self.last)]
            )

    def close(self):
        self.work.shutdown(wait=False)
        self.root.destroy()


if __name__ == "__main__":
    if os.name == "nt":
        ctypes.windll.user32.SetProcessDPIAware()
    if sys.stdout is None:
        import io

        sys.stdout = io.StringIO()

    window = tk.Tk()
    if "--self-test" in sys.argv:
        from tempfile import TemporaryDirectory

        window.withdraw()
        with TemporaryDirectory() as folder:
            lab.OUT = lab.Path(folder)
            for diameter, expected in ((60, 13.1983), (50, 10.2071)):
                data = lab.compare(True, 10, diameter)
                assert abs(data[0].length - expected) < 1e-4
                preview = ImageTk.PhotoImage(
                    lab.panel(lab.background(True, 10, diameter), data[0], 2000, 364)
                )
                output = lab.save_run(True, 10, data, diameter)
                assert len(list(output.glob("*.csv"))) == 3
            assert len(list(lab.reproduce().glob("*.png"))) == 4
        window.destroy()
    else:
        Lab(window)
        window.mainloop()
