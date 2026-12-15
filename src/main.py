"""src/main.py — 「数值表示」主窗口

一个数的五种写法，排成一排给你看。
上面五格是导航，点哪一格，下面就把它怎么从上一步推出来的摊开。

本文件只负责：窗口骨架、五格导航、推导区容器、模块装配。
具体渲染件按分工由各成员提供，缺失时自动回退到这里的简易版：

    src/ui/bits.py     鹿星灿  BitStrip(parent, bits, marks=...)  —— 位格可视化
    src/ui/detail.py   赵子墨  render(key, model) -> tk.Frame     —— 推导区排版
    src/core/steps.py  雷志博  steps(model, key) -> [Step, ...]   —— 步骤序列

回退版能保证程序随时可运行：某个模块还没交，界面照样能开、能演示，
交上来之后不用改本文件就自动接上。

运行：
    python src/main.py
"""

import os
import sys

# 允许 `python src/main.py` 直接跑，同时兼容 `python -m src.main`
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk

from core import numeric
from core.numeric import WIDTHS, bounds, describe, fits

try:
    from ui.input import (BG, BORDER, CARD, FAMILY, PRIMARY, PRIMARY_DARK,
                          TEXT, TEXT_MUTED, InputPanel)
except ImportError:  # 以包的形式被导入时
    from src.ui.input import (BG, BORDER, CARD, FAMILY, PRIMARY, PRIMARY_DARK,
                              TEXT, TEXT_MUTED, InputPanel)

# ---------------------------------------------------------------- 全局常量

# 注意：赵子墨的推导区要放 16 位按权展开表，会在这里改成 (1180, 760)。
WINDOW_SIZE = (1000, 760)

# 默认给负数：正数的原码、反码、补码完全一样，五格点下来三格重复。
DEFAULT_VALUE = -20
DEFAULT_WIDTH = 8

CELLS = (
    ("dec", "十进制", "①"),
    ("bin", "二进制", "②"),
    ("orig", "原码", "③"),
    ("inv", "反码", "④"),
    ("comp", "补码", "⑤"),
)

# 位格配色：每种高亮对应一种「发生了什么」
SIGN_BG, SIGN_FG = "#FDECEA", "#D93025"      # 符号位
FLIP_BG, FLIP_FG = "#FFF4E5", "#B45309"      # 取反
CARRY_BG, CARRY_FG = "#FEF3C7", "#92400E"    # 进位
ONE_BG, ONE_FG = "#EDF2FB", "#1F4FB8"        # 1
ZERO_BG, ZERO_FG = "#F7F9FC", "#6B7280"      # 0
DIM_BG, DIM_FG = "#F3F4F6", "#9CA3AF"        # 没有这一格
HEAD_BG = "#F3F6FB"
WARN_BG, WARN_FG = "#FFF8F0", "#B45309"


# ---------------------------------------------------------------- 小组件

class BitRow(tk.Frame):
    """一行位格。可高亮符号位 / 取反位 / 进位位，供 ③④⑤ 复用。

    marks 形如 {0: "sign", 3: "flip"}，键是从左往右的下标。
    这是简易版；鹿星灿的 src/ui/bits.py 交上来后会自动替换。
    """

    def __init__(self, parent, bits, marks=None, label=None, size=13):
        super().__init__(parent, bg=CARD)
        marks = marks or {}
        n = len(bits)

        if label:
            tk.Label(self, text=label, bg=CARD, fg=TEXT_MUTED,
                     font=(FAMILY, 9), anchor="w").pack(fill="x")

        exp_row = tk.Frame(self, bg=CARD)
        exp_row.pack(anchor="w")
        bit_row = tk.Frame(self, bg=CARD)
        bit_row.pack(anchor="w")

        for i, ch in enumerate(bits):
            exp = n - 1 - i
            kind = marks.get(i)

            cell = tk.Frame(exp_row, bg=CARD)
            cell.pack(side="left", padx=(0, 0 if i % 4 != 3 else 10))
            tk.Label(cell, text=str(exp), bg=CARD, fg=DIM_FG,
                     font=(FAMILY, 8), width=2).pack()

            box = tk.Frame(bit_row, bg=CARD)
            box.pack(side="left", padx=(0, 0 if i % 4 != 3 else 10))
            if kind == "sign":
                bg, fg = SIGN_BG, SIGN_FG
            elif kind == "flip":
                bg, fg = FLIP_BG, FLIP_FG
            elif kind == "carry":
                bg, fg = CARRY_BG, CARRY_FG
            elif kind == "dim":
                bg, fg = DIM_BG, DIM_FG
            else:
                bg, fg = (ONE_BG, ONE_FG) if ch == "1" else (ZERO_BG, ZERO_FG)
            tk.Label(box, text=ch, bg=bg, fg=fg, font=(FAMILY, size, "bold"),
                     width=2, pady=4).pack()


class ChainCell(tk.Frame):
    """顶部五格之一：序号 + 名称 + 当前值。"""

    def __init__(self, parent, key, index, name, on_click):
        super().__init__(parent, bg=CARD, highlightthickness=1,
                         highlightbackground=BORDER, cursor="hand2")
        self.key = key
        self.on_click = on_click
        self.selected = False

        self.no = tk.Label(self, text=index, bg=CARD, fg=DIM_FG, font=(FAMILY, 9))
        self.no.pack(anchor="w", padx=12, pady=(8, 0))

        self.name = tk.Label(self, text=name, bg=CARD, fg=TEXT,
                             font=(FAMILY, 11, "bold"))
        self.name.pack(anchor="w", padx=12)

        self.val = tk.Label(self, text="—", bg=CARD, fg=TEXT_MUTED,
                            font=("Consolas", 9))
        self.val.pack(anchor="w", padx=12, pady=(2, 9))

        for w in (self, self.no, self.name, self.val):
            w.bind("<Button-1>", lambda _e: self.on_click(self.key))

        self._parts = (self.no, self.name, self.val)

    def set_value(self, text):
        self.val.configure(text=text)

    def set_selected(self, flag):
        self.selected = flag
        if flag:
            self.configure(highlightbackground=PRIMARY, highlightthickness=2)
            for w in self._parts:
                w.configure(bg="#EDF2FB")
            self.no.configure(fg=PRIMARY)
            self.name.configure(fg=PRIMARY_DARK)
        else:
            self.configure(highlightbackground=BORDER, highlightthickness=1)
            for w in self._parts:
                w.configure(bg=CARD)
            self.no.configure(fg=DIM_FG)
            self.name.configure(fg=TEXT)


def grid_table(parent, headers, rows, col_widths=None, highlight_row=None,
               compact=False):
    """轻量表格式：用于竖式、按权展开、字长对照。
    compact=True 时行高压到最小，给 16 位那种十几行的表留出空间。"""
    wrap = tk.Frame(parent, bg=CARD)
    widths = col_widths or [12] * len(headers)
    size = 8 if compact else 9
    head_pad = 2 if compact else 4
    row_pad = 1 if compact else 3

    for c, text in enumerate(headers):
        tk.Label(wrap, text=text, bg=HEAD_BG, fg=TEXT_MUTED,
                 font=(FAMILY, size), width=widths[c],
                 pady=head_pad).grid(row=0, column=c, sticky="nsew")

    for r, row in enumerate(rows, start=1):
        hot = highlight_row is not None and (r - 1) == highlight_row
        for c, text in enumerate(row):
            tk.Label(wrap, text=text,
                     bg="#EDF2FB" if hot else CARD,
                     fg=PRIMARY_DARK if hot else TEXT,
                     font=(FAMILY, size, "bold" if hot else "normal"),
                     width=widths[c], pady=row_pad).grid(row=r, column=c, sticky="nsew")

    for c in range(len(headers)):
        wrap.grid_columnconfigure(c, weight=1)
    return wrap


def formula_block(parent, parts, total, values=None, per=8):
    """位太长时用和式代替十几行表格：按权展开写成和式更适合 16 位。
    手工按 per 项换行，不然会断在 "2^" 这种地方。

    16 位时一列放不下一行 8 项，调用方把 per 调小，整块才塞得进推导区。
    """
    def chunk(items, n):
        return "\n".join(" + ".join(items[i:i + n])
                         for i in range(0, len(items), n))

    tk.Label(parent, text=chunk(parts, per), bg=CARD, fg=TEXT, font=(FAMILY, 9),
             justify="left", anchor="w").pack(anchor="w")
    if values:
        tk.Label(parent, text="= " + chunk(values, per), bg=CARD, fg=TEXT,
                 font=(FAMILY, 9), justify="left",
                 anchor="w").pack(anchor="w", pady=(3, 0))
    tk.Label(parent, text=f"= {total}", bg=CARD, fg=PRIMARY_DARK,
             font=(FAMILY, 10, "bold")).pack(anchor="w", pady=(4, 0))


def note(parent, text, color=None, bg=None, wrap=880):
    """一行说明文字，允许自动换行。

    两列并排的推导区要把 wrap 调窄，否则单行文字的请求宽度会把右列顶出窗口。
    """
    return tk.Label(parent, text=text, bg=bg or CARD, fg=color or TEXT_MUTED,
                    font=(FAMILY, 10), anchor="w", justify="left", wraplength=wrap)


# ---------------------------------------------------------------- 主窗口

class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("数值表示 · 计算机基础概念可视化")
        self.geometry("%dx%d" % self._fit_screen())
        self.minsize(880, 620)
        self.configure(bg=BG)

        self.value = DEFAULT_VALUE
        self.width = DEFAULT_WIDTH
        self.model = None
        self.current = "dec"
        self.stale_reason = ""
        self._play_job = None          # 「开始推导」的逐格播放定时器

        self._build()
        self._bind_keys()
        self._recompute(DEFAULT_VALUE, notify_panel=True)

    def _fit_screen(self):
        """窗口高度按屏幕来，别写死：推导区在 760 高时只剩 264px，
        补码格要 450px，只能靠滚动。屏幕够高就直接给足空间。

        宽度不动——五格和目标宽度都是按 1000px 量过的。
        """
        screen_h = self.winfo_screenheight()
        height = max(700, min(960, screen_h - 70))
        return (WINDOW_SIZE[0], height)

    # ---------------- 骨架 ----------------

    def _build(self):
        self._build_header()

        self.panel = InputPanel(self, width=DEFAULT_WIDTH,
                                on_convert=self._on_convert,
                                on_width_change=self._on_width_change)
        self.panel.pack(fill="x", padx=24, pady=(0, 10))

        self._build_chain()

        # 状态栏先占住窗口底部，再让推导区吃掉剩下的空间；
        # 顺序反过来的话，expand 的推导区会把状态栏挤成 0 高。
        self._build_status()

        self.detail = tk.Frame(self, bg=CARD, highlightthickness=1,
                               highlightbackground=BORDER)
        # 推导区内容多时如果向上反向撑开父容器，五格和状态栏都会被压扁；
        # 关掉尺寸传播，让它老老实实待在自己那块地方。
        self.detail.pack_propagate(False)
        self.detail.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        # 推导区只有 264px 高，补码格却要 450px，不滚动的话下半截直接被裁掉。
        # 里面套一层 Canvas：内容短就照常铺满，内容长就出滚动条。
        self.canvas = tk.Canvas(self.detail, bg=CARD, highlightthickness=0, bd=0)
        # 右侧永久留一条 14px 的槽：滚动条来回出现会让画布变宽变窄，
        # 内容跟着重新折行、又反过来决定要不要滚动条，来回抖。
        self.bar_slot = tk.Frame(self.detail, bg=CARD, width=14)
        self.bar_slot.pack_propagate(False)
        self.bar_slot.pack(side="right", fill="y")

        self.vbar = tk.Scrollbar(self.bar_slot, orient="vertical",
                                 command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.detail_body = tk.Frame(self.canvas, bg=CARD)
        self._detail_win = self.canvas.create_window(
            (0, 0), window=self.detail_body, anchor="nw")
        self.detail_body.bind("<Configure>", self._sync_scrollbar)
        self.canvas.bind("<Configure>", self._fit_detail_width)
        self._bind_wheel()

    # ---------------- 推导区滚动 ----------------

    def _fit_detail_width(self, event):
        """内层宽度跟着画布走，不然内容按自身宽度摊开，右边照样被切。"""
        self.canvas.itemconfigure(self._detail_win, width=event.width)

    def _sync_scrollbar(self, _event=None):
        """内容高过可视区才出滚动条；放得下就收起来并回到顶部。"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        need = self.detail_body.winfo_reqheight()
        room = self.canvas.winfo_height()
        if need > room + 2:
            if not self.vbar.winfo_ismapped():
                self.vbar.pack(fill="y", expand=True)
        else:
            if self.vbar.winfo_ismapped():
                self.vbar.pack_forget()
            self.canvas.yview_moveto(0)

    def _bind_wheel(self):
        def on_wheel(event):
            if self.vbar.winfo_ismapped():
                self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
                return "break"

        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", on_wheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

    def _build_header(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=24, pady=(16, 10))

        left = tk.Frame(bar, bg=BG)
        left.pack(side="left")
        tk.Label(left, text="数值表示", bg=BG, fg=TEXT,
                 font=(FAMILY, 19, "bold")).pack(anchor="w")
        tk.Label(left, text="一个数的五种写法，排成一排给你看",
                 bg=BG, fg=TEXT_MUTED, font=(FAMILY, 10)).pack(anchor="w")

        self.width_badge = tk.Label(bar, text="", bg=CARD, fg=PRIMARY_DARK,
                                    font=(FAMILY, 10, "bold"), padx=12, pady=6,
                                    highlightthickness=1, highlightbackground=BORDER)
        self.width_badge.pack(side="right")

    def _build_chain(self):
        strip = tk.Frame(self, bg=BG)
        strip.pack(fill="x", padx=24, pady=(0, 10))

        self.cells = {}
        for i, (key, name, index) in enumerate(CELLS):
            cell = ChainCell(strip, key, index, name, self._on_cell_click)
            cell.pack(side="left", fill="x", expand=True,
                      padx=(0 if i == 0 else 8, 0))
            self.cells[key] = cell

    def _build_status(self):
        bar = tk.Frame(self, bg="#EEF2F8")
        bar.pack(fill="x", side="bottom")
        self.status = tk.Label(bar, text="", bg="#EEF2F8", fg=TEXT_MUTED,
                               font=(FAMILY, 9), anchor="w")
        self.status.pack(side="left", padx=24, pady=6)
        tk.Label(bar, text="按 1–5 或 ← → 切换格子", bg="#EEF2F8",
                 fg=DIM_FG, font=(FAMILY, 9)).pack(side="right", padx=24)

    def _bind_keys(self):
        order = [k for k, _n, _i in CELLS]

        def jump(index):
            index = max(0, min(len(order) - 1, index))
            self._select(order[index])

        def typing():
            """光标在输入框里时，键盘归输入框：敲数字是在填数，不是切格子。"""
            try:
                return self.focus_get() is self.panel.entry
            except KeyError:
                return False

        def on_key(event):
            if not typing() and event.char in "12345":
                jump(int(event.char) - 1)

        self.bind("<Key>", on_key)
        self.bind("<Left>", lambda _e: None if typing() else jump(order.index(self.current) - 1))
        self.bind("<Right>", lambda _e: None if typing() else jump(order.index(self.current) + 1))

    # ---------------- 交互 ----------------

    def _on_convert(self, value):
        """输入区校验通过后回调，拿到的一定落在当前字长范围内。"""
        self.width = self.panel.width
        self._recompute(value)
        if self.model is not None:
            self._play()

    def _on_width_change(self, width):
        """用户切了字长：状态跟着变，五格必须同步，否则会出现
        「输入区说越界、五格还在按 8 位算」的矛盾。"""
        self.width = width
        value = self.panel.get_value()
        self._recompute(self.value if value is None else value)

    def _play(self):
        """「开始推导」的可见反馈：五格依次点亮一遍。

        数值没变的时候，重绘出来还是同一屏，按钮按下去会像摆设；
        所以每次拿到新数值都放一遍这个走动，最后停在补码那格。
        """
        self._cancel_play()
        self._play_order = [k for k, _n, _i in CELLS]
        self._play_names = {k: n for k, n, _i in CELLS}
        self._play_i = 0
        self._play_tick()

    def _cancel_play(self):
        """数值或字长一变，正在跑的逐格点亮必须停下：
        否则定时器会继续把状态栏改成「正在推导 2/5」，
        把「这个数在当前字长下放不下」的警告直接盖掉。"""
        if self._play_job is not None:
            self.after_cancel(self._play_job)
            self._play_job = None

    def _play_tick(self):
        if self._play_i >= len(self._play_order):
            self._play_job = None
            self._select(self._play_order[-1])   # 停在补码
            self._refresh_status()
            return

        key = self._play_order[self._play_i]
        self._play_i += 1
        for k, cell in self.cells.items():
            cell.set_selected(k == key)
        self.status.configure(
            text=f"正在推导 {self._play_i}/{len(self._play_order)} · {self._play_names[key]}",
            fg=PRIMARY_DARK)
        self._play_job = self.after(200, self._play_tick)

    def _select(self, key):
        self.current = key
        for k, cell in self.cells.items():
            cell.set_selected(k == key)
        self._render_detail()

    def _on_cell_click(self, key):
        """点完格子把焦点收回主窗口，键盘才能继续用。"""
        self.focus_set()
        self._select(key)

    # ---------------- 计算与刷新 ----------------

    def _recompute(self, value, notify_panel=False):
        self._cancel_play()
        self.value = value

        if not fits(value, self.width):
            low, high = bounds(self.width)
            self.stale_reason = (f"{value} 在 {self.width} 位字长下放不下"
                                 f"（可表示 {low} ~ {high}）")
            self.model = None
            self._refresh_chain(None)
            self._render_detail()
            self._refresh_status()
            return

        self.stale_reason = ""
        self.model = describe(value, self.width)

        if notify_panel:
            self.panel.set_value(value)

        self._refresh_chain(self.model)
        self._render_detail()
        self._refresh_status()

    def _refresh_chain(self, model):
        for key, cell in self.cells.items():
            if model is None:
                cell.set_value("—")
                continue
            if key == "dec":
                cell.set_value(str(model.value))
            else:
                bits = model.bits_for(key)
                cell.set_value(bits if bits else "无此表示")

        self.width_badge.configure(text=f"{self.width} 位字长")

    def _refresh_status(self):
        if self.model is None:
            self.status.configure(text=" ! " + self.stale_reason, fg="#B45309")
            return
        m = self.model
        self.status.configure(
            text=f"{m.value} · {m.width} 位 · 补码 {m.comp} · {m.hex_text}",
            fg=TEXT_MUTED)

    # ---------------- 推导区 ----------------

    def _render_detail(self):
        for child in self.detail_body.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

        if self.model is None:
            self._render_stale()
            return

        body = tk.Frame(self.detail_body, bg=CARD)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        renderer = getattr(self, "_render_" + self.current)
        renderer(body, self.model)
        self._sync_scrollbar()

    def _render_stale(self):
        box = tk.Frame(self.detail_body, bg=WARN_BG)
        box.pack(fill="both", expand=True, padx=20, pady=16)
        tk.Label(box, text="这个数在当前字长下放不下", bg=WARN_BG, fg=WARN_FG,
                 font=(FAMILY, 12, "bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(box, text=self.stale_reason + "。切回更大的字长，或者换个数。",
                 bg=WARN_BG, fg=WARN_FG, font=(FAMILY, 10), anchor="w",
                 justify="left", wraplength=820).pack(fill="x", padx=16, pady=(0, 14))

    # ---- ① 十进制 ----

    def _render_dec(self, body, m):
        top = tk.Frame(body, bg=CARD)
        top.pack(fill="x")
        tk.Label(top, text=str(m.value), bg=CARD, fg=TEXT,
                 font=(FAMILY, 34, "bold")).pack(side="left")

        side = tk.Frame(top, bg=CARD)
        side.pack(side="left", padx=(18, 0), pady=6)
        tk.Label(side, text="十进制只是给人看的外衣", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11)).pack(anchor="w")
        tk.Label(side, text=f"机器里存的是定长的 0 和 1，不是一个「{m.value}」",
                 bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 10)).pack(anchor="w")

        tk.Frame(body, bg=BORDER, height=1).pack(fill="x", pady=12)

        note(body, f"同一串位模式，字长不同，能表示的范围就不同。"
                   f"下面这张表说明「字长决定表示范围」——并不是所有字长都装得下 {m.value}。"
              ).pack(fill="x", pady=(0, 8))

        rows = []
        for w in WIDTHS:
            low, high = bounds(w)
            ok = fits(m.value, w)
            if ok:
                verdict = "放得下" + ("（当前）" if w == self.width else "")
            else:
                over = m.value - low if m.value < low else m.value - high
                verdict = f"放不下，超出 {abs(over)}"
            rows.append([f"{w} 位", f"{low} ~ {high}", verdict])

        grid_table(body, ["字长", "可表示范围", f"{m.value} 在这里"], rows,
                   col_widths=[10, 20, 20],
                   highlight_row=WIDTHS.index(self.width)).pack(anchor="w")

    # ---- ② 二进制 ----

    def _render_bin(self, body, m):
        left = tk.Frame(body, bg=CARD)
        left.pack(side="left", fill="y")
        right = tk.Frame(body, bg=CARD)
        right.pack(side="left", fill="both", expand=True, padx=(28, 0))

        tk.Label(left, text="除二取余，从下往上读", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 6))

        rows = [[str(d), f"÷2 = {q}", str(r)] for d, q, r in m.rows]
        grid_table(left, ["被除数", "商", "余数"], rows, [9, 11, 9],
                   compact=len(rows) > 8).pack(anchor="w")

        tail = "".join(str(r) for _d, _q, r in reversed(m.rows))
        note(left, "余数从下往上读 → " + tail, color=PRIMARY_DARK).pack(anchor="w", pady=(8, 0))

        tk.Label(right, text=f"绝对值 {m.magnitude} 的二进制", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 6))
        BitRow(right, m.binary, size=13 if m.width <= 8 else 10).pack(anchor="w")

        note(right, f"补零到 {m.width} 位 → {m.binary}").pack(anchor="w", pady=(10, 0))
        if m.negative:
            note(right,
                 "这一格只处理绝对值。符号放哪儿？下一格的原码来回答。",
                 color=WARN_FG, wrap=380).pack(anchor="w", pady=(8, 0))
        else:
            note(right, "正数没有符号位的问题，但这一串和它的原码长得一模一样——"
                        "所以下面三格会给你看同样的东西，这是正常的。",
                 color=WARN_FG, wrap=380).pack(anchor="w", pady=(8, 0))

    # ---- ③ 原码 ----

    def _render_orig(self, body, m):
        tk.Label(body, text="符号位 + 绝对值", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 8))

        if m.orig is None:
            BitRow(body, "—" * m.width, marks={i: "dim" for i in range(m.width)}).pack(anchor="w")
            note(body, m.orig_note, color=WARN_FG).pack(fill="x", pady=(12, 0))
            note(body, f"这是 {m.width} 位里唯一一个「有补码、没有原码」的数，"
                       f"因为它要占满 {m.width} 个二进制位，"
                       f"而原码的数值位只有 {m.width - 1} 个。"
                  ).pack(fill="x", pady=(6, 0))
            return

        marks = {0: "sign"} if m.negative else {}
        BitRow(body, m.orig, marks=marks).pack(anchor="w")

        tk.Frame(body, bg=BORDER, height=1).pack(fill="x", pady=10)

        if m.negative:
            parts = [
                ("符号位", "1", "最高位取 1，表示这是个负数"),
                ("数值位", m.orig[1:], f"{m.orig[1:]} 就是 {m.magnitude} 的二进制"),
                ("拼起来", m.orig, "左符号右数值，这就是原码"),
            ]
        else:
            parts = [
                ("符号位", "0", "最高位取 0，表示正数"),
                ("数值位", m.orig[1:], f"{m.orig[1:]} 就是 {m.magnitude} 的二进制"),
                ("拼起来", m.orig, "正数的原码就是二进制本身补够位宽"),
            ]

        for label, text, tip in parts:
            row = tk.Frame(body, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 10),
                     width=6, anchor="w").pack(side="left")
            tk.Label(row, text=text, bg="#EDF2FB", fg=PRIMARY_DARK,
                     font=("Consolas", 12, "bold"), padx=8).pack(side="left")
            tk.Label(row, text=tip, bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 10)
                     ).pack(side="left", padx=(12, 0))

        note(body, "原码有两个毛病：一是 0 有两种写法（+0 和 -0），"
                   "二是符号位不参与运算，加减法还得先看正负。补码就是为了解决这两点。",
             color=TEXT_MUTED).pack(fill="x", pady=(10, 0))

    # ---- ④ 反码 ----

    def _render_inv(self, body, m):
        if m.inv is None:
            tk.Label(body, text="符号位不动，其余逐位取反", bg=CARD, fg=TEXT,
                     font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 8))
            BitRow(body, "—" * m.width, marks={i: "dim" for i in range(m.width)}).pack(anchor="w")
            note(body, m.inv_note, color=WARN_FG).pack(fill="x", pady=(12, 0))
            return

        tk.Label(body, text="符号位不动，数值位逐位取反", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 8))

        BitRow(body, m.orig, marks={0: "sign"} if m.negative else {},
               label="原码").pack(anchor="w")

        tk.Label(body, text="↓   0 → 1，1 → 0" if m.negative else "↓   正数不用取反",
                 bg=CARD, fg=WARN_FG, font=(FAMILY, 10, "bold")
                 ).pack(anchor="w", padx=8, pady=3)

        marks = {i: "flip" for i in range(1, m.width)} if m.negative else {}
        BitRow(body, m.inv, marks=marks, label="反码").pack(anchor="w")

        tk.Frame(body, bg=BORDER, height=1).pack(fill="x", pady=10)
        note(body, m.inv_note, color=PRIMARY_DARK).pack(fill="x")
        if m.negative:
            note(body, "注意符号位那个 1 一直没动。反码只是把「取负」记在半路上，"
                       "真正存进机器的是下一格的补码。").pack(fill="x", pady=(6, 0))

    # ---- ⑤ 补码 ----

    def _render_comp(self, body, m):
        left = tk.Frame(body, bg=CARD)
        left.pack(side="left", fill="y")
        right = tk.Frame(body, bg=CARD)
        right.pack(side="left", fill="both", expand=True, padx=(28, 0))

        tk.Label(left, text="反码末位加一", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 8))

        bs = 13 if m.width <= 8 else 9      # 16 位的格子得缩一号才排得下

        if m.inv is not None:
            BitRow(left, m.inv, label="反码", size=bs).pack(anchor="w")
            tk.Label(left, text="↓   末位 +1", bg=CARD, fg=TEXT_MUTED,
                     font=(FAMILY, 10)).pack(anchor="w", padx=8, pady=3)
            marks = {i: "carry" for i, c in enumerate(m.carries) if c}
            BitRow(left, m.comp, marks=marks, label="补码", size=bs).pack(anchor="w")
        else:
            BitRow(left, m.comp, marks={0: "sign"} if m.negative else {},
                   label="补码", size=bs).pack(anchor="w")
            top = "0" + "1" * (m.width - 1)
            note(left, f"{m.width} 位里只有它要占满全部二进制位，所以没有原码、也没有反码。"
                       f"补码 {m.comp} 可以看成 {top} 加一——"
                       f"这是唯一一次进位真的穿过数值位冲进符号位。",
                 color=CARRY_FG, wrap=340).pack(anchor="w", pady=(6, 0))

        note(left, m.comp_note, color=PRIMARY_DARK, wrap=340).pack(anchor="w", pady=(10, 0))
        if m.negative and any(m.carries):
            note(left, "黄格是进位链走过的位：末位的 1 变 0、把进位往前送，"
                       "停在从右往左第一个 0 上。符号位本来就是 1，进位碰不到它；"
                       "只有最小负数反码全 0，进位才会冲到符号位、把它翻成 1。",
                 color=CARRY_FG, wrap=340).pack(anchor="w", pady=(6, 0))

        tk.Label(right, text="按权展开验算：最高位的权是负的", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11, "bold")).pack(anchor="w", pady=(0, 6))

        if self.width == 16:
            # 16 位逐行展开有十七行，表格一定炸；写成和式更清楚
            kept = [(e, w, b) for e, w, b in numeric.weighted_terms(m.comp) if b]
            formula_block(right,
                          [f"-2^{e}" if w < 0 else f"2^{e}" for e, w, _b in kept],
                          numeric.weighted_sum(m.comp),
                          [str(w) for _e, w, _b in kept],
                          per=5)
            note(right, "位太长，只把为 1 的位写进和式；为 0 的位贡献是 0。",
                 color=TEXT_MUTED, wrap=320).pack(anchor="w", pady=(8, 0))
        else:
            rows = []
            for exp, weight, bit in numeric.weighted_terms(m.comp):
                rows.append([f"2^{exp}" if weight > 0 else f"-2^{exp}",
                             str(weight), m.comp[m.width - 1 - exp], str(weight * bit)])
            rows.append(["合计", "", "", str(numeric.weighted_sum(m.comp))])

            grid_table(right, ["位权", "权值", "该位", "贡献"], rows,
                       [9, 13, 7, 13],
                       highlight_row=len(rows) - 1).pack(anchor="w")

    # ---------------- 渲染件替换 ----------------

    # 成员交付后，把下面的方法指向他们的实现即可，本文件其它地方不用改。
    # 例如：from ui.bits import BitStrip; App._bit_row = BitStrip


def main():
    app = App()
    app.panel.entry.focus_set()
    app.mainloop()


if __name__ == "__main__":
    main()
