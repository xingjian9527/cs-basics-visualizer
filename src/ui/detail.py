"""src/ui/detail.py — 「数值表示」推导区：把一格怎么来的摊开

职责：
    1. 五个推导面板的版面：① 十进制 ② 二进制 ③ 原码 ④ 反码 ⑤ 补码；
    2. 四件排版工具：竖式、除基取余、按权展开、分组对齐；
    3. 只回答「怎么摆」——位串、商余数、进位链、位权都取自 core/numeric.Model。

    render(key, model) 把上述内容装进一个 tk.Frame 交出去；主窗口只管把这个 Frame
    换到推导区里，不需要知道里面长什么样。

对外接口：
    render(key, model, parent=None) -> tk.Frame
        key     "dec" | "bin" | "orig" | "inv" | "comp"
        model   core.numeric.describe(value, width) 的返回值
        parent  可省略。省略时挂在默认根窗口上，调用方再 pack(in_=...)
                （Tk 允许把根窗口下的 Frame 用 in_ 塞进任意容器，已实测）

    排版工具的纯文本部分（_expand_items / _add_vertical / division_ladder）
    不碰 Tk，可以直接在解释器里调用核对数字。

设计取舍：
    * 不 import main.py：主窗口会换掉本模块，本模块不能反过来依赖主窗口；
    * 不写 Calculation：补码结果一律以 Model 为准，本文件只在需要「把进位画在
      正确的列上」时做一次 1 位加法，并与 Model 交叉校验，不一致就用 Model 的值；
    * 每个字符一个 Label：等宽字体在不同 Windows 缩放下度量并不一致，逐字成列
      才能保证竖式的列绝对对齐（中文、上标混排也不会把列冲歪）。
"""

import tkinter as tk

try:
    from core import numeric
    from ui.input import BORDER, CARD, FAMILY, PRIMARY, PRIMARY_DARK, TEXT, TEXT_MUTED
except ImportError:                      # python -m src.main 时走这条
    from src.core import numeric
    from src.ui.input import BORDER, CARD, FAMILY, PRIMARY, PRIMARY_DARK, TEXT, TEXT_MUTED

MONO = "Consolas"

# 位格语义色，与 main.py 的 BitRow 保持同一套「颜色 = 发生了什么」
SIGN_BG, SIGN_FG = "#FDECEA", "#D93025"      # 符号位
FLIP_BG, FLIP_FG = "#FFF4E5", "#B45309"      # 取反
CARRY_BG, CARRY_FG = "#FEF3C7", "#92400E"    # 进位
ONE_BG, ONE_FG = "#EDF2FB", "#1F4FB8"        # 1
ZERO_BG, ZERO_FG = "#F7F9FC", "#6B7280"      # 0
DIM_BG, DIM_FG = "#F3F4F6", "#9CA3AF"        # 没有这一位
HEAD_BG = "#F3F6FB"
RULE = "#C7D0DE"
SEP = "#AEBACA"          # 符号位那条竖线，比分隔线重一点才看得出是条线
WARN_FG = "#B45309"

_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _sup(n: int) -> str:
    """7 -> ⁷，-1 -> ⁻¹。"""
    return str(n).translate(_SUP)


def _pow(base: int, exp: int) -> str:
    """2⁴ / 10¹。用上标而不是 ^，是为了和讲义里的写法一致。"""
    return f"{base}{_sup(exp)}"


# ---------------------------------------------------------------- 版式零件


def _hairline(parent) -> None:
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=(0, 12))


def _note(parent, text, color=TEXT_MUTED, size=9, pady=(0, 0)):
    """一段说明文字，宽度跟着容器走，窄窗口下自动折行。"""
    lbl = tk.Label(parent, text=text, bg=CARD, fg=color, font=(FAMILY, size),
                   anchor="w", justify="left", wraplength=820)
    lbl.pack(fill="x", pady=pady)

    def fit(event, _l=lbl):
        want = max(260, event.width - 4)
        if int(_l.cget("wraplength")) != want:
            _l.configure(wraplength=want)

    parent.bind("<Configure>", fit, add="+")
    return lbl


def _lead(parent, headline: str, sub: str = "") -> None:
    """一个面板开场的那句话。"""
    tk.Label(parent, text=headline, bg=CARD, fg=TEXT, font=(FAMILY, 12, "bold"),
             anchor="w").pack(fill="x")
    if sub:
        _note(parent, sub, pady=(3, 12))


def _section(parent, no: int, title: str, hint: str = ""):
    """带序号的小节。返回装内容用的 Frame。"""
    head = tk.Frame(parent, bg=CARD)
    head.pack(fill="x", pady=(0, 8))
    tk.Label(head, text=f"{no:02d}", bg=CARD, fg=PRIMARY,
             font=(MONO, 9)).pack(side="left", padx=(0, 8))
    tk.Label(head, text=title, bg=CARD, fg=TEXT,
             font=(FAMILY, 11, "bold")).pack(side="left")
    if hint:                             # 提示紧跟标题，不飘到窗口另一头
        tk.Label(head, text="   " + hint, bg=CARD, fg=TEXT_MUTED,
                 font=(FAMILY, 9)).pack(side="left")
    box = tk.Frame(parent, bg=CARD)
    box.pack(fill="x", pady=(0, 14))
    return box


def _kv(parent, key: str, value: str, note: str = "") -> None:
    """「可表示 −128 … 127」这种一行一对的条目。"""
    row = tk.Frame(parent, bg=CARD)
    row.pack(fill="x", pady=(0, 4))
    tk.Label(row, text=key, bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 9),
             width=8, anchor="w").pack(side="left")
    tk.Label(row, text=value, bg=CARD, fg=TEXT,
             font=(MONO, 10)).pack(side="left")
    if note:
        tk.Label(row, text="   " + note, bg=CARD, fg=TEXT_MUTED,
                 font=(FAMILY, 9)).pack(side="left")


def _bit_style(ch: str, kind):
    """一位 0/1 的（底色, 字色）。kind 为空时按位的值上色。"""
    if kind == "sign":
        return SIGN_BG, SIGN_FG
    if kind == "flip":
        return FLIP_BG, FLIP_FG
    if kind == "carry":
        return CARRY_BG, CARRY_FG
    if kind == "dim":
        return DIM_BG, DIM_FG
    return (ONE_BG, ONE_FG) if ch == "1" else (ZERO_BG, ZERO_FG)


def bit_row(parent, bits: str, *, marks=None, label: str = "", sign: bool = True,
            group: int = 4, size: int = 12, hex_digits: bool = True) -> tk.Frame:
    """分组对齐的一行位格。

    整串位从最低位起每 group 位切一组，组下面标出这一组读成的十六进制位——
    所以 8 位的补码下面必然是两位 E、C，和 0xEC 对得上。

    sign=True 时第 0 位当符号位：红底，并用一条竖线把它和数值位隔开；
    竖线落在最高那一组内部，组本身仍然是完整的 4 位，不影响十六进制读数。

    marks 形如 {0: "sign", 6: "flip"}，键是从左往右的下标。
    """
    marks = marks or {}
    frame = tk.Frame(parent, bg=CARD)

    if label:
        tk.Label(frame, text=label, bg=CARD, fg=TEXT_MUTED,
                 font=(FAMILY, 9), anchor="w").pack(fill="x", pady=(0, 2))

    row = tk.Frame(frame, bg=CARD)
    row.pack(anchor="w")

    # 从右往左每 group 位切一组，最高那组可能短一截（4 位字长时正好一组）
    chunks = []
    for end in range(len(bits), 0, -group):
        chunks.append(bits[max(0, end - group):end])
    chunks.reverse()

    start = 0
    for chunk in chunks:
        col = tk.Frame(row, bg=CARD)
        col.pack(side="left", padx=(0, 9))
        line = tk.Frame(col, bg=CARD)
        line.pack()
        for j, ch in enumerate(chunk):
            idx = start + j
            is_sign = sign and idx == 0
            bg, fg = _bit_style(ch, marks.get(idx, "sign" if is_sign else None))
            tk.Label(line, text=ch, bg=bg, fg=fg, font=(MONO, size, "bold"),
                     width=1, padx=6, pady=3).pack(side="left", padx=(1, 0))
            if is_sign:
                tk.Frame(line, bg=SEP, width=1).pack(side="left", fill="y",
                                                     padx=(5, 4))
        if hex_digits:
            readable = len(chunk) == group and set(chunk) <= {"0", "1"}
            text = format(int(chunk, 2), "X") if readable else ""
            tk.Label(col, text=text, bg=CARD, fg=TEXT_MUTED,
                     font=(MONO, max(7, size - 4))).pack(pady=(3, 0))
        start += len(chunk)

    return frame


def mono_stack(parent, rows, size: int = 12) -> tk.Frame:
    """竖式：逐字成列的几行，可插横线。

    rows 里每项是 dict：
        label  左侧的中文标签
        text   等宽字串（各行长度可以不同，右端会自动对齐）
        marks  {列下标: kind}，只影响那一格的颜色
        rule   True 时这一项画成一条横线，不占字符列
    """
    wrap = tk.Frame(parent, bg=CARD)
    width = max((len(r.get("text", "")) for r in rows), default=1)
    r = 0
    for item in rows:
        if item.get("rule"):
            line = tk.Frame(wrap, bg=RULE, height=1)
            line.grid(row=r, column=1, columnspan=width, sticky="ew", pady=4)
            r += 1
            continue

        tk.Label(wrap, text=item.get("label", ""), bg=CARD, fg=TEXT_MUTED,
                 font=(FAMILY, 9), anchor="e", width=7
                 ).grid(row=r, column=0, sticky="e", padx=(0, 10))

        text = item["text"].rjust(width)
        marks = item.get("marks") or {}
        plain = item.get("plain")
        pad = width - len(text)
        for i, ch in enumerate(text):
            if ch == " ":
                bg, fg = CARD, TEXT_MUTED
            elif plain:                      # 进位行不铺底色，只换字色
                bg, fg = CARD, item.get("fg", TEXT)
            else:
                bg, fg = _bit_style(ch, marks.get(i - pad))
            tk.Label(wrap, text=ch, bg=bg, fg=fg,
                     font=(MONO, size, "bold" if item.get("bold") else "normal"),
                     width=1, padx=3, pady=2).grid(row=r, column=1 + i)
        r += 1
    return wrap


def division_ladder(parent, rows, base: int = 2, size: int = 12) -> tk.Frame:
    """除基取余的短除竖式：除数 | 被除数 … 余数，商落到下一行。"""
    wrap = tk.Frame(parent, bg=CARD)
    width = max(len(str(d)) for d, _q, _r in rows)
    n = len(rows)
    # 16 位的阶梯有十几层，行距压紧一点，少滚半屏
    pad = 1 if n > 8 else 3

    tk.Label(wrap, text=f"{base}", bg=CARD, fg=PRIMARY, font=(MONO, size, "bold"),
             width=2).grid(row=0, column=0, rowspan=n, sticky="n")
    bar = tk.Frame(wrap, bg=SEP, width=1)
    bar.grid(row=0, column=1, rowspan=n, sticky="ns", padx=(0, 8))

    for i, (dividend, quotient, remainder) in enumerate(rows):
        tk.Label(wrap, text=str(dividend).rjust(width), bg=CARD, fg=TEXT,
                 font=(MONO, size), pady=pad).grid(row=i, column=2, sticky="e")
        tk.Label(wrap, text="…", bg=CARD, fg=TEXT_MUTED,
                 font=(MONO, size)).grid(row=i, column=3, padx=6)
        tk.Label(wrap, text=str(remainder), bg=CARD, fg=CARRY_FG,
                 font=(MONO, size, "bold"), width=2,
                 pady=pad).grid(row=i, column=4, sticky="w")
        if i == 0:
            tk.Label(wrap, text=f"{dividend} ÷ {base} = {quotient} 余 {remainder}",
                     bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 9)
                     ).grid(row=0, column=5, padx=(18, 0), sticky="w")

    tk.Label(wrap, text="商为 0，停", bg=CARD, fg=DIM_FG, font=(FAMILY, 9)
             ).grid(row=n, column=2, columnspan=2, sticky="w", pady=(3, 0))
    return wrap


# ---------------------------------------------------------------- 按权展开


def _expand_items(bits: str, base: int = 2, leading_negative: bool = False):
    """把位串拆成 [(该位, 指数, 权值, 贡献)]，最高位的权可按补码取负。

    前导 0 的贡献恒为 0，从第一个非 0 位开始写，省得 16 位时整行都是 0×2ⁿ。
    底 10 时最高位可能是 2–9，所以判的是「非 0」而不是「等于 1」。
    """
    n = len(bits)
    items = []
    for i, ch in enumerate(bits):
        exp = max(0, n - 1 - i)
        weight = -(base ** exp) if (leading_negative and i == 0) else base ** exp
        items.append((ch, exp, weight, int(ch) * weight))

    first = next((i for i, it in enumerate(items) if it[0] != "0"), None)
    if first is None:                 # 全 0
        return items[-1:]
    return items[first:]


def expand_block(parent, bits: str, base: int = 2, leading_negative: bool = False,
                 per: int = 6, size: int = 11) -> int:
    """按权展开：逐位乘 基数^k，再逐项相加，最后给出总和。

    返回总和，调用方可以顺手拿它做验算。
    """
    items = _expand_items(bits, base, leading_negative)

    def line(parts):
        row = tk.Frame(parent, bg=CARD)
        row.pack(anchor="w", pady=(0, 3))
        for text, color, bold in parts:
            tk.Label(row, text=text, bg=CARD, fg=color,
                     font=(FAMILY, size, "bold" if bold else "normal")
                     ).pack(side="left", padx=(0, 2))

    for start in range(0, len(items), per):
        chunk = items[start:start + per]
        parts = [("＋ " if start else "", TEXT_MUTED, False)] if start else []
        for j, (ch, exp, _w, _v) in enumerate(chunk):
            if start or j:
                parts.append(("+ ", TEXT_MUTED, False))
            zero = ch == "0"
            parts.append((f"{ch}×{_pow(base, exp)}",
                          TEXT_MUTED if zero else TEXT, not zero))
        line(parts)

    for start in range(0, len(items), per):
        chunk = items[start:start + per]
        parts = [("＝ " if start == 0 else "  ", TEXT_MUTED, False)]
        for j, (_ch, _exp, _w, value) in enumerate(chunk):
            if start or j:
                parts.append(("+ ", TEXT_MUTED, False))
            parts.append((str(value), TEXT_MUTED, False))
        line(parts)

    total = sum(v for _c, _e, _w, v in items)
    line([("＝ ", TEXT_MUTED, False), (str(total), PRIMARY_DARK, True)])
    return total


def _add_vertical(a: str, b: str):
    """一位一位地加，返回 (和, 每列上方的进位, 最高位溢出)。

    只为把进位画在正确的列上；补码结果仍以 Model 为准，调用方会核对。
    """
    n = max(len(a), len(b))
    a, b = a.rjust(n, "0"), b.rjust(n, "0")
    out = ["0"] * n
    carry = ["0"] * n          # carry[i]：加进第 i 列的那个进位，画在它上方
    c = 0
    for i in range(n - 1, -1, -1):
        s = int(a[i]) + int(b[i]) + c
        out[i] = str(s % 2)
        c = s // 2
        if i:
            carry[i - 1] = str(c)
    return "".join(out), "".join(carry), str(c)


# ---------------------------------------------------------------- 各面板


def _range_table(parent, m) -> tk.Frame:
    """4 / 8 / 16 三种字长下放不放得下这个数。"""
    wrap = tk.Frame(parent, bg=CARD)
    heads = ("字长", "可表示范围", f"{m.value} 在这儿")
    for c, text in enumerate(heads):
        tk.Label(wrap, text=text, bg=HEAD_BG, fg=TEXT_MUTED, font=(FAMILY, 9),
                 width=(8, 16, 18)[c], pady=3
                 ).grid(row=0, column=c, sticky="nsew")

    for r, w in enumerate(numeric.WIDTHS, start=1):
        low, high = numeric.bounds(w)
        here = w == m.width
        if numeric.fits(m.value, w):
            verdict = "放得下，就是这一屏" if here else "放得下"
        else:
            over = m.value - low if m.value < low else m.value - high
            verdict = f"放不下，超出 {abs(over)}"
        cells = (f"{w} 位", f"{low} ~ {high}", verdict)
        for c, text in enumerate(cells):
            tk.Label(wrap, text=text, bg="#EDF2FB" if here else CARD,
                     fg=PRIMARY_DARK if here else TEXT,
                     font=(FAMILY, 9, "bold" if here else "normal"),
                     width=(8, 16, 18)[c], pady=3
                     ).grid(row=r, column=c, sticky="nsew")
    return wrap


def _panel_dec(f, m):
    top = tk.Frame(f, bg=CARD)
    top.pack(fill="x", pady=(0, 12))
    tk.Label(top, text=str(m.value), bg=CARD, fg=TEXT,
             font=(FAMILY, 30, "bold")).pack(side="left")
    side = tk.Frame(top, bg=CARD)
    side.pack(side="left", padx=(18, 0), pady=(4, 0))
    tk.Label(side, text=f"{m.width} 位字长 · {'负数' if m.negative else '非负'}",
             bg=CARD, fg=TEXT, font=(FAMILY, 10)).pack(anchor="w")
    tk.Label(side, text=f"绝对值 {m.magnitude} · 补码 {m.comp} · {m.hex_text}",
             bg=CARD, fg=TEXT_MUTED, font=(MONO, 9)).pack(anchor="w", pady=(2, 0))

    box = _section(f, 1, "这个数落在哪儿", "字长决定范围")
    _note(box, "十进制只是人读的写法，机器里存的是定长的 0 和 1。"
               "同一个数，字长不同，能不能装下也不同：", pady=(0, 6))
    _range_table(box, m).pack(anchor="w")

    _hairline(f)
    box = _section(f, 2, "按权展开（底 10）", "每一位 × 10 的幂")
    expand_block(box, str(m.magnitude), base=10)
    if m.negative:
        _note(box, "负号不占位权：先按绝对值展开，最后整体取负。", pady=(4, 0))
    else:
        _note(box, "十进制的位权就是个位 10⁰、十位 10¹……换成底 2 就是下一格。", pady=(4, 0))

    _hairline(f)
    box = _section(f, 3, "五种写法对照", "统一到同一字长")
    bit_row(box, m.binary, sign=False, size=12, label="二进制（只表示大小）"
            ).pack(anchor="w", pady=(0, 7))
    bit_row(box, m.orig or "—" * m.width, size=12,
            marks={} if m.orig else {i: "dim" for i in range(m.width)},
            label="原码" if m.orig else "原码（这个数没有）").pack(anchor="w", pady=(0, 7))
    bit_row(box, m.inv or "—" * m.width, size=12,
            marks={} if m.inv else {i: "dim" for i in range(m.width)},
            label="反码").pack(anchor="w", pady=(0, 7))
    bit_row(box, m.comp, size=12, label="补码").pack(anchor="w")
    _note(box, "右边三行长度固定、符号位在最左；二进制那一行只表示大小，"
               "所以负号不写进 0/1 里。红底是符号位，竖线右边是数值位。", pady=(8, 0))


def _panel_bin(f, m):
    _lead(f, "除二取余，余数自下而上读",
          f"被除的是绝对值 |{m.value}| = {m.magnitude}；符号在这一格里不占位。")

    box = _section(f, 1, "竖式：反复除以 2", "商落下，余数记右")
    division_ladder(box, m.rows, base=2).pack(anchor="w")
    _note(box, "每一行的被除数是上一行的商。除到商为 0 就停，不用再往下写。",
          pady=(6, 0))

    _hairline(f)
    box = _section(f, 2, "余数自下而上读", "第一次的余数是最低位")
    read = "".join(str(r) for _d, _q, r in reversed(m.rows))
    n = len(read)

    # 位权排在位的正上方：同一个 grid 列，底下的方块多宽，上面的 2ᵏ 就跟着居中
    grid = tk.Frame(box, bg=CARD)
    grid.pack(anchor="w")
    tk.Label(grid, text="MSB", bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 8)
             ).grid(row=1, column=0, padx=(0, 7))
    for i, ch in enumerate(read):
        tk.Label(grid, text=_pow(2, n - 1 - i), bg=CARD, fg=TEXT_MUTED,
                 font=(FAMILY, 8)).grid(row=0, column=i + 1, pady=(0, 2))
        tk.Label(grid, text=ch, bg=ONE_BG if ch == "1" else ZERO_BG,
                 fg=ONE_FG if ch == "1" else ZERO_FG, font=(MONO, 13, "bold"),
                 width=2, pady=3).grid(row=1, column=i + 1, padx=1)
    tk.Label(grid, text="LSB", bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 8)
             ).grid(row=1, column=n + 1, padx=(7, 0))

    _note(box, f"从下往上读得 {read}₂，最高位的 2^{n - 1} 在最左。"
               "有余数在前、读法在后，所以才要倒着念——这是这一步最容易记反的地方。",
          pady=(6, 0))

    _hairline(f)
    box = _section(f, 3, "按权展开复核", "乘回去，看等不等于原数")
    total = expand_block(box, m.binary, base=2)
    ok = total == m.magnitude
    _note(box, f"逐位乘回 2 的幂再相加，得 {total}，" +
               ("正好是绝对值，说明竖式没除错。" if ok
                else f"和 {m.magnitude} 对不上，请检查这一屏。"),
          color=PRIMARY_DARK if ok else WARN_FG, pady=(4, 0))

    _hairline(f)
    box = _section(f, 4, "分组对齐", "每 4 位一组")
    bit_row(box, m.binary, sign=False, size=12).pack(anchor="w")
    _note(box, f"补齐到 {m.width} 位后，从最低位起每 4 位一组，"
               f"一组正好读成一位十六进制：{m.hex_text}。"
               "十六进制不是另一种数，只是二进制的缩写。", pady=(6, 0))

    if m.negative:
        _note(f, "− 这一格只处理绝对值。要让符号也占一位，看下一格的原码。",
              color=WARN_FG, pady=(4, 0))


def _no_representation(f, m, kind: str):
    """−2^(w−1) 只有补码：原码 / 反码面板走这里。"""
    w = m.width
    _lead(f, f"{m.value} 没有{kind}",
          f"不是程序算不出来，是这个数在 {w} 位里本来就放不进{kind}的格式。")

    box = _section(f, 1, "为什么放不下")
    _note(box, f"|{m.value}| = {m.magnitude}，二进制要占满 {w} 位（1 后面 {w - 1} 个 0）；"
               f"而{kind}的数值位只有 {w - 1} 位，第 {w} 位得留给符号。"
               f"少一位，就装不下这个绝对值。", pady=(0, 8))
    bit_row(box, numeric.magnitude_bits(m.magnitude, w), sign=False, size=12,
            label=f"|{m.value}| 的二进制，{w} 位全占满").pack(anchor="w")

    _hairline(f)
    box = _section(f, 2, "补码为什么可以", "符号位本身就是权")
    bit_row(box, m.comp, size=12, label="补码").pack(anchor="w")
    _note(box, "补码把最高位当成负权 −2^" + str(w - 1) + "，"
               f"“1 后面 {w - 1} 个 0”读出来正好是 {m.value}，"
               "不需要单独存一份绝对值。这也是补码比原码、反码多表示一个负数的原因。",
          pady=(8, 0))

    _hairline(f)
    box = _section(f, 3, "接着往下看")
    _note(box, f"点⑤补码，能看到这个数的竖式加法和按权展开；"
               f"它能表示的范围是 {numeric.bounds(w)[0]} ~ {numeric.bounds(w)[1]}，"
               f"而{kind}只能到 {numeric.orig_bounds(w)[0]}。", pady=(0, 0))


def _panel_orig(f, m):
    if m.orig is None:
        _no_representation(f, m, "原码")
        return

    w, body_len = m.width, m.width - 1
    _lead(f, "最高位当符号位，其余放绝对值",
          "0 表示正，1 表示负。原码是最贴近「人怎么写」的一种机器码。")

    box = _section(f, 1, "拼出来", "1 位符号 + " + str(body_len) + " 位数值")
    bit_row(box, m.orig, marks={0: "sign"}, size=13).pack(anchor="w", pady=(0, 6))
    _note(box, f"红底那一位是符号位：" +
               ("这个数是负的，所以填 1。" if m.negative else "这个数非负，所以填 0。") +
               f"竖线右边 {body_len} 位放绝对值，按 4 位一组排开，只为好读。")

    _hairline(f)
    box = _section(f, 2, "数值位从哪来", "|n| → 补零")
    row = tk.Frame(box, bg=CARD)
    row.pack(anchor="w", pady=(0, 3))
    tk.Label(row, text="|n| 的二进制", bg=CARD, fg=TEXT_MUTED, font=(FAMILY, 9),
             width=12, anchor="w").pack(side="left")
    bare = numeric.magnitude_bits(m.magnitude, w).lstrip("0") or "0"
    tk.Label(row, text=bare, bg=CARD, fg=TEXT, font=(MONO, 12)).pack(side="left")
    tk.Label(row, text=f"（{len(bare)} 位）", bg=CARD, fg=TEXT_MUTED,
             font=(FAMILY, 9)).pack(side="left", padx=(6, 0))

    row = tk.Frame(box, bg=CARD)
    row.pack(anchor="w")
    tk.Label(row, text="补到 " + str(body_len) + " 位", bg=CARD, fg=TEXT_MUTED,
             font=(FAMILY, 9), width=12, anchor="w").pack(side="left")
    tk.Label(row, text=numeric.magnitude_bits(m.magnitude, w)[1:], bg=CARD,
             fg=TEXT, font=(MONO, 12)).pack(side="left")
    if w - len(bare) - 1 > 0:
        tk.Label(row, text=f"← 左边补 {w - len(bare) - 1} 个 0", bg=CARD,
                 fg=TEXT_MUTED, font=(FAMILY, 9)).pack(side="left", padx=(8, 0))
    _note(box, "补零只改变写法，不改变大小。补到定长之后，每一位才有固定的位置。",
          pady=(6, 0))

    _hairline(f)
    box = _section(f, 3, "分组对齐", "符号位一条竖线")
    bit_row(box, m.orig, marks={0: "sign"}, size=12).pack(anchor="w")
    _note(box, "从最低位起每 4 位一组，一组读成一位十六进制。符号位单独隔开，"
               "因为它不参与数值的大小。", pady=(6, 0))

    _hairline(f)
    box = _section(f, 4, "值域与两个零", f"{w} 位")
    low, high = numeric.orig_bounds(w)
    _kv(box, "可表示", f"{low} … {high}", "比补码少一个负数")
    _kv(box, "+0", "0" * w, "符号位 0、数值位全 0")
    _kv(box, "−0", "1" + "0" * body_len, "符号位 1、数值位全 0")
    _note(box, "同一个 0 有两种写法，做加减法前还得先判符号——这两点让原码"
               "不适合直接拿去运算，所以才有了下面两格。", pady=(6, 0))


def _panel_inv(f, m):
    if m.inv is None:
        _no_representation(f, m, "反码")
        return

    w = m.width
    _lead(f, "符号位不动，数值位逐位取反",
          "0 变 1、1 变 0，只翻竖线右边那几位；符号位保持原样。")

    box = _section(f, 1, "原码 → 反码", "上下对照着看")
    bit_row(box, m.orig, marks={0: "sign"}, size=12,
            label="原码").pack(anchor="w", pady=(0, 2))
    if m.negative:
        tk.Label(box, text="↓   数值位逐位取反，符号位不动", bg=CARD, fg=FLIP_FG,
                 font=(FAMILY, 9, "bold"), anchor="w").pack(fill="x", padx=8, pady=2)

    flips = sum(1 for a, b in zip(m.orig[1:], m.inv[1:]) if a != b)
    marks = {i: "flip" for i in range(1, w)} if m.negative else {}
    bit_row(box, m.inv, marks=marks, size=12, label="反码").pack(anchor="w")

    if m.negative:
        _note(box, f"数值位 {w - 1} 位里翻了 {flips} 位；符号位的 1 一直没动，"
                   "这正是「符号位不参与取反」的意思。", pady=(6, 0))
    else:
        _note(box, "正数不用取反：反码和原码一模一样，逐位都不变。", pady=(6, 0))

    _hairline(f)
    box = _section(f, 2, "分组对齐", "每 4 位一组")
    bit_row(box, m.inv, marks=marks, size=12).pack(anchor="w")
    _note(box, "取反是按位做的事，位的位置没有变：原来在第几列，翻完还在第几列。"
               "每 4 位一组读成十六进制，方便和补码对照。", pady=(6, 0))

    _hairline(f)
    box = _section(f, 3, "值域与两个零", f"{w} 位")
    low, high = numeric.orig_bounds(w)
    _kv(box, "可表示", f"{low} … {high}", "和原码一样，比补码少一个负数")
    _kv(box, "+0", "0" * w, "全 0")
    _kv(box, "−0", "1" + "1" * (w - 1), "符号位 1，数值位全 1")
    _note(box, "反码只是求补码路上的中间产物：它把「取负」记了下来，"
               "但没解决两个零的问题。真正存进机器的是下一格的补码。", pady=(6, 0))


def _panel_comp(f, m):
    w = m.width
    unit = "0" * (w - 1) + "1"
    _lead(f, "反码末位加一，进位往左传",
          "正数的补码就是原码；负数的补码是反码加 1，加出来的进位会一路向左冲。")

    box = _section(f, 1, "竖式：反码 + 1", "进位写在被进的那一列上方")
    if m.inv is None:
        _note(box, f"{m.value} 没有反码（绝对值占满 {w} 位），补码直接是 1 后面 "
                   f"{w - 1} 个 0，不需要再加一。", pady=(0, 8))
        bit_row(box, m.comp, marks={0: "sign"}, size=12, label="补码").pack(anchor="w")
    else:
        total, carry_row, overflow = _add_vertical(m.inv, unit)
        if total != m.comp:                 # 以引擎的结果为准，显示层不擅自改数
            total, carry_row = m.comp, ""
        rows = [
            {"label": "进位", "text": carry_row, "plain": True, "fg": CARRY_FG},
            {"label": "反码", "text": m.inv, "marks": {0: "sign"} if m.negative else {}},
            {"label": "＋ 1", "text": unit, "marks": {}},
            {"rule": True},
            {"label": "补码", "text": total, "marks": {}, "bold": True},
        ]
        mono_stack(box, rows, size=12).pack(anchor="w")
        if not m.negative:
            _note(box, "正数不用加一：补码 = 反码 = 原码，下面这一行就是原样。",
                  pady=(6, 0))
        elif overflow == "1":
            _note(box, f"最高位往左还有进位，超出 {w} 位，按位宽丢掉——"
                       "这就是「模 2^" + str(w) + "」：加出来的数只在位宽内有效。",
                  color=WARN_FG, pady=(6, 0))
        elif "1" in carry_row:
            _note(box, f"最低位是 1，加 1 之后连续进位 {carry_row.count('1')} 次，"
                       "遇到第一个 0 才停下——进位止步的那一位由 0 变 1。", pady=(6, 0))
        else:
            _note(box, "最低位是 0，直接加 1，不进位。", pady=(6, 0))

    if m.negative and m.inv is not None:
        _hairline(f)
        box = _section(f, 2, "进位链", "从最低位起，遇 1 变 0 并进位")
        stops = [i for i, c in enumerate(m.carries) if c]
        if not stops:
            text = "反码最低位是 0，加 1 之后没有产生进位。"
        elif len(stops) == 1:
            text = ("从最低位起只改写了 1 位：最低位由 1 变 0 并产生一次进位，"
                    "再往左一位由 0 变 1，进位就停在这里。")
        else:
            text = (f"从最低位起连续改写了 {len(stops)} 位：最低 {len(stops)} 位由 1 变 0 "
                    "并各产生一次进位，再往左一位由 0 变 1，进位就停在这里。")
        _note(box, text, pady=(0, 6))
        carry_marks = {j: "carry" for j, c in enumerate(m.carries) if c}
        bit_row(box, m.comp, marks=carry_marks, size=12,
                label="补码（黄底 = 加一时被改写的位）").pack(anchor="w")

    _hairline(f)
    box = _section(f, 3, "按权展开验算", "最高位的权是负的")
    total = expand_block(box, m.comp, base=2, leading_negative=True)
    ok = total == m.value
    _note(box, f"补码的最高位不表示大小，表示 −2^{w - 1}。按这个权重加起来得 {total}，"
               + ("正好是原来的数，位串没问题。" if ok else "和原数对不上，请检查这一屏。"),
          color=PRIMARY_DARK if ok else WARN_FG, pady=(4, 0))

    _hairline(f)
    box = _section(f, 4, "位布局与值域", f"{w} 位")
    bit_row(box, m.comp, size=12).pack(anchor="w", pady=(0, 8))
    low, high = numeric.bounds(w)
    _kv(box, "可表示", f"{low} … {high}", "补码比原码、反码多一个负数")
    _kv(box, "零", "0" * w, "只有这一种写法")
    _kv(box, "十六进制", m.hex_text, "四位一组直接读")

    if m.negative:
        _hairline(f)
        box = _section(f, 5, "可逆校验", "取反再加一，回到绝对值")
        back = "".join("1" if ch == "0" else "0" for ch in m.comp)
        restored, _c, _o = _add_vertical(back, unit)
        tk.Label(box, text=f"补码 {m.comp}  →  取反 {back}  →  加 1 {restored}",
                 bg=CARD, fg=TEXT, font=(MONO, 10), anchor="w").pack(fill="x")
        ok = int(restored, 2) == m.magnitude
        _note(box, f"最后得到的 {restored} 就是 {m.magnitude} 的二进制——"
                   "补码能把负数还原成绝对值，所以同一个加法器既能算加法也能算减法。"
                   if ok else "还原结果和绝对值不一致，请检查这一屏。",
              color=TEXT_MUTED if ok else WARN_FG, pady=(6, 0))


_PANELS = {
    "dec": _panel_dec,
    "bin": _panel_bin,
    "orig": _panel_orig,
    "inv": _panel_inv,
    "comp": _panel_comp,
}


def render(key: str, model, parent=None) -> tk.Frame:
    """把某一格的推导铺进一个新 Frame 并返回。

    key    "dec" | "bin" | "orig" | "inv" | "comp"，认不出的按十进制处理
    model  core.numeric.describe() 的结果
    parent 可选。省略时用默认根窗口，调用方拿 in_ 塞进推导区。
    """
    master = parent if parent is not None else tk._default_root
    if master is None:
        raise RuntimeError("render() 之前得先有 Tk 根窗口，或者把 parent 传进来")

    frame = tk.Frame(master, bg=CARD)
    _PANELS.get(key, _panel_dec)(frame, model)
    return frame
