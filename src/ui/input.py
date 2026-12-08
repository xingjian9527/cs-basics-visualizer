"""src/ui/input.py — 「数值表示」演示程序的输入区模块

职责：
    1. 接收用户输入的整数，支持十进制与 0b / 0o / 0x 前缀；
    2. 在 4 / 8 / 16 位字长下做范围与格式校验；
    3. 把校验结果以「不弹窗」的方式反馈在输入区下方。

本模块不参与任何进制换算，也不引用同项目的其它文件；
parse() 与 validate() 都是纯函数，可脱离界面做单元测试（tests/test_input.py）。

对外接口：
    InputPanel(parent, width=8, on_convert=回调, on_width_change=回调)
    InputPanel.get_value() -> int | None
    InputPanel.get_info() -> dict          # {"base", "prefix", "raw", "value"}
    InputPanel.set_value(value)
    InputPanel.set_width(4 | 8 | 16)
    parse(text, width=8)    -> (value, error, info)
    validate(text, width=8) -> (value, error)
"""

import tkinter as tk

# ---------------- 外观常量 ----------------

FAMILY = "Microsoft YaHei UI"

BG = "#F5F7FA"            # 窗口底色
CARD = "#FFFFFF"          # 卡片底色
BORDER = "#D8DEE9"        # 常态边框
BORDER_FOCUS = "#2E6BE6"  # 聚焦边框
BORDER_ERROR = "#D93025"  # 报错边框
PRIMARY = "#2E6BE6"       # 主色
PRIMARY_DARK = "#1F4FB8"  # 主色按下态
TEXT = "#1F2937"          # 主文字
TEXT_MUTED = "#6B7280"    # 次要文字
ERROR = "#D93025"         # 错误文字
CHIP_BG = "#EEF2F8"       # 未选中底色
CHIP_HOVER = "#DDE6F5"    # 悬停底色
SEG_EDGE = "#D8DEE9"      # 分段控件外框

# ---------------- 业务常量 ----------------

WIDTHS = (4, 8, 16)       # 支持的字长
DEFAULT_WIDTH = 8         # 默认字长
BASES = {"0b": 2, "0o": 8, "0x": 16}
BASE_NAMES = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制"}

# 每个字长的示例值，覆盖负下界、-1、正上界、零，全部落在该字长范围内
SAMPLES = {
    4: (-8, -1, 7, 0),
    8: (-37, -128, 127, 0),
    16: (-1234, -32768, 32767, 0),
}


# ---------------- 纯函数：解析与校验 ----------------

_FULLWIDTH = str.maketrans("０１２３４５６７８９＋－", "0123456789+-")

_DIGIT_SETS = {
    2: set("01"),
    8: set("01234567"),
    10: set("0123456789"),
    16: set("0123456789abcdefABCDEF"),
}


def _short(text: str, limit: int = 14) -> str:
    """过长的输入在提示里截断显示，避免一行被撑开。"""
    return text if len(text) <= limit else text[:limit] + "…"


def _bounds(width: int):
    """返回该字长下补码能表示的十进制区间。"""
    return -(2 ** (width - 1)), 2 ** (width - 1) - 1


def parse(text: str, width: int = DEFAULT_WIDTH):
    """解析输入文本，返回 (value, error, info)。

        value：合法时为正负整数，非法时为 None；
        error：非法时可直接展示给用户的中文提示，合法时为 None；
        info ：合法时为 {"base", "prefix", "raw", "value"}，否则为空字典。

    支持的形式：
        37、-37、+37         十进制
        0b1010、-0b1010      二进制（前缀大小写均可）
        0o17                 八进制
        0x2F、0X2F           十六进制
        1_000_000            允许下划线分组，Python 字面量习惯
    """
    raw = text.translate(_FULLWIDTH).strip()

    if not raw:
        return None, "请先输入一个整数，例如 -37 或 0b1010", {}

    sign = 1
    body = raw
    if body[0] in "+-":
        sign = -1 if body[0] == "-" else 1
        body = body[1:]

    if not body:
        return None, "只输入了符号，请在符号后面补上数字", {}

    # 识别进制前缀
    base, prefix = 10, ""
    lowered = body.lower()
    for mark, base_value in BASES.items():
        if lowered.startswith(mark):
            base, prefix = base_value, body[:2]
            body = body[2:]
            break

    if not body:
        return None, f"「{prefix}」后面还需要数字", {}

    if "." in body:
        return None, "这里演示的是整数推导，请输入整数", {}

    digits = body.replace("_", "")
    if not digits:
        return None, "数字部分不能只有下划线", {}

    allowed = _DIGIT_SETS[base]
    if any(ch not in allowed for ch in digits):
        if base == 10:
            return None, "只能包含数字和一个正负号，请检查是否混入了字母或空格", {}
        return (None,
                f"「{prefix}」是{BASE_NAMES[base]}前缀，后面只能跟{BASE_NAMES[base]}数字", {})

    value = int(digits, base) * sign

    low, high = _bounds(width)
    if not low <= value <= high:
        head = f"{_short(raw)} 等于十进制的 {value}，" if base != 10 else f"{_short(raw)} "
        return None, f"{head}超出 {width} 位字长能表示的范围 {low} ~ {high}", {}

    info = {"base": base, "prefix": prefix, "raw": raw, "value": value}
    return value, None, info


def validate(text: str, width: int = DEFAULT_WIDTH):
    """解析并把 info 丢掉，返回 (value, error)。保持旧接口可用。"""
    value, error, _info = parse(text, width)
    return value, error


# ---------------- 界面组件 ----------------

class InputPanel(tk.Frame):
    """输入卡片：输入框 + 字长分段 + 开始按钮 + 示例 + 提示/错误行。"""

    def __init__(self, parent, width: int = DEFAULT_WIDTH, on_convert=None,
                 on_width_change=None, **kw):
        super().__init__(parent, bg=CARD, highlightbackground=BORDER,
                         highlightthickness=1, **kw)
        self.width = width if width in WIDTHS else DEFAULT_WIDTH
        self.on_convert = on_convert
        self.on_width_change = on_width_change
        self._value = None
        self._info = {}
        self._has_error = False
        self._segments = {}
        self._chips = []
        self._build()
        self.set_width(self.width, notify=False)
        self._update_hint()

    # ---- 构建 ----

    def _build(self):
        # 第一行：标签 / 输入框 / 字长分段 / 按钮
        row = tk.Frame(self, bg=CARD)
        row.pack(fill="x", padx=20, pady=(20, 0))

        self.button = tk.Button(row, text="开始推导", command=self._commit,
                                bg=PRIMARY, fg="#FFFFFF", activebackground=PRIMARY_DARK,
                                activeforeground="#FFFFFF", relief="flat", bd=0,
                                font=(FAMILY, 11, "bold"), cursor="hand2",
                                padx=18)
        self.button.pack(side="right", fill="y", ipady=7)

        tk.Label(row, text="输入数值", bg=CARD, fg=TEXT,
                 font=(FAMILY, 11)).pack(side="left", padx=(0, 12))

        # 输入框：外层 Frame 负责边框，内层 Entry 无边框，便于控制内边距
        self.box = tk.Frame(row, bg=CARD, highlightthickness=2,
                            highlightbackground=BORDER)
        self.box.pack(side="left", fill="x", expand=True, padx=(0, 14))

        self.entry = tk.Entry(self.box, bd=0, relief="flat", bg=CARD, fg=TEXT,
                              insertbackground=PRIMARY, font=(FAMILY, 18),
                              highlightthickness=0, width=10)
        self.entry.pack(fill="x", padx=12, pady=8)
        self.entry.bind("<Return>", lambda _e: self._commit())
        self.entry.bind("<KeyPress>", self._on_typing)
        self.entry.bind("<KeyRelease>", lambda _e: self._update_hint())
        self.entry.bind("<FocusIn>", lambda _e: self._paint())
        self.entry.bind("<FocusOut>", lambda _e: self._paint())

        # 字长分段控件：4 / 8 / 16
        self.seg = tk.Frame(row, bg=CARD, highlightthickness=1,
                            highlightbackground=SEG_EDGE)
        self.seg.pack(side="right", padx=(12, 14))
        for w in WIDTHS:
            cell = tk.Label(self.seg, text=str(w), font=(FAMILY, 10),
                            padx=10, pady=6, cursor="hand2")
            cell.pack(side="left")
            cell.bind("<Button-1>", lambda _e, value=w: self.set_width(value))
            self._segments[w] = cell

        # 第二行：示例
        self.sample_row = tk.Frame(self, bg=CARD)
        self.sample_row.pack(fill="x", padx=20, pady=(12, 0))

        # 「示例」两个字的标签只建一次，切换字长时只换后面的 chip，
        # 否则每切一次就会多出一个「示例」。
        self._sample_title = tk.Label(self.sample_row, text="示例", bg=CARD,
                                      fg=TEXT_MUTED, font=(FAMILY, 10))
        self._sample_title.pack(side="left", padx=(0, 8))

        # 第三行：提示 / 错误（始终占位，出错时整体不跳动）
        self.error_label = tk.Label(self, text="", bg=CARD, fg=TEXT_MUTED,
                                    font=(FAMILY, 10), anchor="w", justify="left")
        self.error_label.pack(fill="x", padx=20, pady=(8, 14))

    def _rebuild_samples(self):
        """按当前字长重建示例 chip（不动「示例」标题）。"""
        for chip in self._chips:
            chip.destroy()
        self._chips = []

        for value in SAMPLES[self.width]:
            chip = tk.Label(self.sample_row, text=str(value), bg=CHIP_BG, fg=TEXT,
                            font=(FAMILY, 10), padx=10, pady=3, cursor="hand2")
            chip.pack(side="left", padx=4)
            chip.bind("<Button-1>", lambda _e, v=value: self._use_sample(v))
            chip.bind("<Enter>", lambda _e, c=chip: c.configure(bg=CHIP_HOVER))
            chip.bind("<Leave>", lambda _e, c=chip: c.configure(bg=CHIP_BG))
            self._chips.append(chip)

    # ---- 字长 ----

    def set_width(self, width: int, notify: bool = True):
        """切换字长，同步刷新分段样式、示例值与提示文案。"""
        if width not in WIDTHS:
            raise ValueError(f"字长只支持 {WIDTHS}，收到 {width}")
        changed = width != self.width
        self.width = width

        for w, cell in self._segments.items():
            if w == width:
                cell.configure(bg=PRIMARY, fg="#FFFFFF")
            else:
                cell.configure(bg=CARD, fg=TEXT_MUTED)

        self._rebuild_samples()

        # 原有输入在新字长下可能越界，重新校验一次并同步内部状态。
        # 只刷新提示而不同步 _value 会留下同样的语义不一致：
        # 8 位输入 200 越界、切到 16 位后界面显示合法，
        # 但 get_value() 仍返回 None。
        text = self.entry.get().strip()
        if text:
            value, _error, info = parse(text, width)
            self._value = value
            self._info = info if value is not None else {}
            if value is not None:
                self.clear_error()
        else:
            self._value = None
            self._info = {}

        self._update_hint()
        if changed and notify and self.on_width_change:
            self.on_width_change(width)

    # ---- 交互 ----

    def _use_sample(self, value: int):
        """点示例：填入并立即推导，省一次点按钮。"""
        self.set_value(value)
        self._commit()

    def _on_typing(self, _event=None):
        if self._has_error:
            self.clear_error()

    def _update_hint(self):
        """常态显示可输入范围；带进制前缀时显示识别结果。"""
        if self._has_error:
            return
        value, _error, info = parse(self.entry.get(), self.width)
        if info and info["base"] != 10:
            self.error_label.configure(
                text=f"识别为{BASE_NAMES[info['base']]} · 等价十进制 {value}",
                fg=PRIMARY)
        else:
            self.error_label.configure(text=self._range_hint(), fg=TEXT_MUTED)

    def _range_hint(self) -> str:
        low, high = _bounds(self.width)
        return f"可输入 {low} ~ {high} · 支持 0b / 0o / 0x 前缀"

    def _commit(self):
        value, message, info = parse(self.entry.get(), self.width)
        if message:
            self.show_error(message)
            return

        self.clear_error()
        self._value = value
        self._info = info
        if info["base"] == 10:
            self.set_value(value)  # 十进制做规范化，例如 007 → 7
        if self.on_convert:
            self.on_convert(value)

    # ---- 对外方法 ----

    def get_value(self):
        return self._value

    def get_info(self):
        return dict(self._info)

    def set_value(self, value):
        """填入数值，并同步内部状态，使 get_value() 立刻返回该值。

        这是程序化设值入口：默认值、示例按钮、外部联动都走它。
        会按当前字长解析一次——合法则一并更新 _value 与 _info；
        越界或格式非法时把 _value 置空，交由后续 _commit() 给出报错文案。
        """
        text = str(value)
        self.entry.delete(0, "end")
        self.entry.insert(0, text)

        parsed, _error, info = parse(text, self.width)
        self._value = parsed
        self._info = info if parsed is not None else {}
        self.clear_error()

    def show_error(self, message: str):
        self._has_error = True
        self.error_label.configure(text="⚠ " + message, fg=ERROR)
        self._paint(BORDER_ERROR)
        self.entry.focus_set()
        self.entry.icursor("end")

    def clear_error(self):
        self._has_error = False
        self._paint()
        self._update_hint()

    def _paint(self, color: str = None):
        """统一刷新输入框边框颜色：报错 > 聚焦 > 常态。

        注意 tk 的 Entry 在获得焦点时显示的是 highlightcolor，
        所以两个属性必须同时设置，否则聚焦状态下报错边框不生效。
        """
        if color is None:
            if self._has_error:
                color = BORDER_ERROR
            elif self.focus_get() is self.entry:
                color = BORDER_FOCUS
            else:
                color = BORDER
        self.box.configure(highlightbackground=color, highlightcolor=color)


if __name__ == "__main__":
    # 单独运行本文件即可预览输入区，便于调整样式
    root = tk.Tk()
    root.title("数值表示 · 输入区预览")
    root.configure(bg=BG)
    panel = InputPanel(root, on_convert=lambda v: print("收到数值：", v))
    panel.pack(fill="x", padx=20, pady=20)
    panel.set_value(-37)
    panel.entry.focus_set()
    panel._paint()
    root.update_idletasks()
    root.geometry(f"860x{root.winfo_reqheight()}")
    root.mainloop()
