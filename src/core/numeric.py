"""src/core/numeric.py — 「数值表示」的数值引擎

职责：
    1. 位宽相关的范围判定；
    2. 十进制 → 二进制 / 原码 / 反码 / 补码 的推导；
    3. 为界面提供「一步一步」需要的中间量：除基取余竖式、逐位取反、进位链。

本模块不引用 tkinter，也不引用同项目其它文件；全部是纯函数，
可以脱离界面直接跑单元测试（tests/test_numeric.py，由雷志博的 tests/ 承接）。

对外接口：
    WIDTHS, DEFAULT_WIDTH
    bounds(width)                -> (lo, hi)
    fits(value, width)           -> bool
    magnitude_bits(value, width) -> str                # 绝对值二进制，定长
    bits_of(value, width)        -> str                # 补码位串（机器里真正存的）
    to_orig(value, width)        -> (bits | None, note)
    to_inv(value, width)         -> (bits | None, note)
    to_comp(value, width)        -> (bits | None, note)
    divide_rows(value, base=2)   -> [(被除数, 商, 余数), ...]
    add_one_chain(inv_bits)      -> (comp_bits, carries)
    weighted_terms(bits)         -> [(指数, 位权, 该位取值), ...]
    describe(value, width)       -> Model

关于 -2^(w-1) 这个特例：
    8 位下 -128 的绝对值是 128，要占满 8 个二进制位，而原码/反码的数值位只有 7 个，
    放不下。所以 -128 有补码、没有原码和反码。这里不抛异常，返回 (None, 说明文字)，
    由界面照常展示那一行说明——这个特例恰恰是最值得讲的地方。
"""

from dataclasses import dataclass, field

WIDTHS = (4, 8, 16)
DEFAULT_WIDTH = 8

# 每个字长下，原码 / 反码能表示的负数下界比补码大 1
# 8 位：补码 -128 ~ 127，原码/反码 -127 ~ 127


def bounds(width: int):
    """该字长下补码能表示的十进制区间。"""
    return -(2 ** (width - 1)), 2 ** (width - 1) - 1


def orig_bounds(width: int):
    """该字长下原码 / 反码能表示的十进制区间（比补码少一个负数）。"""
    return -(2 ** (width - 1) - 1), 2 ** (width - 1) - 1


def fits(value: int, width: int) -> bool:
    low, high = bounds(width)
    return low <= value <= high


def _pad(bits: str, width: int) -> str:
    """高位补 0 到定长；超长时原样返回，交给调用方判断。"""
    return bits.zfill(width) if len(bits) < width else bits


def magnitude_bits(value: int, width: int) -> str:
    """绝对值的二进制，补到 width 位。"""
    return _pad(bin(abs(value))[2:], width)


def bits_of(value: int, width: int) -> str:
    """补码位串——计算机里真正存下来的那串 0 和 1。"""
    return _pad(bin(value & (2 ** width - 1))[2:], width)


def to_bin(value: int, width: int):
    """二进制一格的位串：绝对值，不带符号。"""
    return magnitude_bits(abs(value), width), ""


def to_orig(value: int, width: int):
    """原码：最高位是符号位，其余是绝对值的二进制。"""
    if value >= 0:
        return "0" + magnitude_bits(value, width - 1), "正数的符号位是 0，数值位照抄"
    mag = abs(value)
    if mag > 2 ** (width - 1) - 1:
        return None, (f"|{value}| = {mag} 要占满 {width} 个二进制位，"
                      f"而原码的数值位只有 {width - 1} 个，放不下。"
                      f"{width} 位下 {value} 没有原码，只有补码。")
    return "1" + magnitude_bits(mag, width - 1), "符号位取 1，数值位放绝对值"


def to_inv(value: int, width: int):
    """反码：符号位不动，其余逐位取反。"""
    orig, note = to_orig(value, width)
    if orig is None:
        return None, note.replace("原码", "反码")
    if value >= 0:
        return orig, "正数的反码与原码相同"
    flipped = orig[0] + "".join("1" if ch == "0" else "0" for ch in orig[1:])
    return flipped, "符号位 1 保持不动，数值位逐位取反"


def to_comp(value: int, width: int):
    """补码：反码末位加一。进不进位、进几位，取决于反码末尾有几个 1。"""
    if value >= 0:
        return bits_of(value, width), "正数的补码与原码相同"

    inv, _note = to_inv(value, width)
    if inv is None:  # -2^(w-1)：反码不存在，补码就是 1 后面全 0
        return bits_of(value, width), (
            f"{width} 位下最小负数 {value} 没有原码和反码，"
            f"补码直接是 1 后面跟 {width - 1} 个 0")

    comp, carries = add_one_chain(inv)
    changed = sum(1 for c in carries if c)
    if changed == 0:
        note = "反码末位加 1，最低位是 0，直接进 1，没有产生进位"
    elif changed == 1:
        note = "反码末位加 1，只有最低位被改写，进位止步于此"
    else:
        note = f"反码末位加 1，从最低位起连续进位 {changed} 位"
    return comp, note


def divide_rows(value: int, base: int = 2):
    """除基取余的竖式，返回 [(被除数, 商, 余数), ...]，直到商为 0。"""
    n = abs(value)
    if n == 0:
        return [(0, 0, 0)]
    rows = []
    while n:
        q, r = divmod(n, base)
        rows.append((n, q, r))
        n = q
    return rows


def add_one_chain(inv_bits: str):
    """把反码末位加一，返回 (补码位串, 每一位是否发生了进位)。

    carries[i] 为 True 表示第 i 位（从左往右数）在加一时被进位改写过，
    界面据此把整条进位链点亮。进位从末位起逐个翻转连续的 1，停在第一个 0 上；
    只有反码全 0 的最小负数，进位才会一路传到符号位。
    """
    bits = list(inv_bits)
    carries = [False] * len(bits)
    i = len(bits) - 1
    while i >= 0 and bits[i] == "1":
        bits[i] = "0"
        carries[i] = True
        i -= 1
    if i >= 0:
        bits[i] = "1"
    return "".join(bits), carries


def weighted_terms(bits: str):
    """按权展开。最高位的权取负，这是补码的定义，也是它能表示负数的原因。

    返回 [(指数, 位权, 该位取值), ...]，从最高位到最低位。
    """
    n = len(bits)
    terms = []
    for i, ch in enumerate(bits):
        exp = n - 1 - i
        weight = -(2 ** exp) if i == 0 else 2 ** exp
        terms.append((exp, weight, int(ch)))
    return terms


def weighted_sum(bits: str) -> int:
    """按权展开的求和结果，用来验算位串是不是真的等于那个数。"""
    return sum(w * b for _e, w, b in weighted_terms(bits))


@dataclass(frozen=True)
class Model:
    """一个数在某字长下的全部表示，界面直接拿去渲染，不再二次计算。"""

    value: int
    width: int
    negative: bool
    magnitude: int

    binary: str                 # 绝对值的二进制（定长）
    orig: str | None            # 原码，-2^(w-1) 时为 None
    inv: str | None             # 反码，同上
    comp: str                   # 补码，永远存在

    orig_note: str = ""
    inv_note: str = ""
    comp_note: str = ""

    carries: list = field(default_factory=list, compare=False)   # 补码加一时的进位链
    rows: list = field(default_factory=list, compare=False)      # 除基取余竖式

    @property
    def sign_bit(self) -> str:
        return self.comp[0]

    @property
    def value_bits(self) -> str:
        return self.comp[1:]

    @property
    def hex_text(self) -> str:
        return f"0x{self.value & (2 ** self.width - 1):0{self.width // 4}X}"

    def title(self, key: str) -> str:
        return {"dec": "十进制", "bin": "二进制", "orig": "原码",
                "inv": "反码", "comp": "补码"}[key]

    def bits_for(self, key: str):
        """取某一格要显示的位串；拿不到时返回 None（例如 -128 的原码）。"""
        if key == "dec":
            return None
        if key == "bin":
            return self.binary
        if key == "orig":
            return self.orig
        if key == "inv":
            return self.inv
        return self.comp


def describe(value: int, width: int) -> Model:
    """把一个整数摊开成五种写法的全部中间量。"""
    if width not in WIDTHS:
        raise ValueError(f"字长只支持 {WIDTHS}，收到 {width}")
    if not fits(value, width):
        low, high = bounds(width)
        raise ValueError(f"{value} 超出 {width} 位字长能表示的范围 {low} ~ {high}")

    orig, orig_note = to_orig(value, width)
    inv, inv_note = to_inv(value, width)
    comp, comp_note = to_comp(value, width)

    carries = []
    if inv is not None and value < 0:
        _c, carries = add_one_chain(inv)

    return Model(
        value=value,
        width=width,
        negative=value < 0,
        magnitude=abs(value),
        binary=magnitude_bits(abs(value), width),
        orig=orig,
        inv=inv,
        comp=comp,
        orig_note=orig_note,
        inv_note=inv_note,
        comp_note=comp_note,
        carries=carries,
        rows=divide_rows(value, 2),
    )


if __name__ == "__main__":
    # 手工验算几个关键值，跑 `python src/core/numeric.py` 可直接看
    for v, w in ((-20, 8), (-37, 8), (25, 8), (0, 8), (-128, 8), (7, 4), (-8, 4)):
        m = describe(v, w)
        assert weighted_sum(m.comp) == v, (v, w, m.comp)
        print(f"{w:>2} 位  {v:>5}  "
              f"二进制 {m.binary}  原码 {m.orig or '—':<8}  "
              f"反码 {m.inv or '—':<8}  补码 {m.comp}  验算 {weighted_sum(m.comp)}")
    print("位串与十进制全部自洽。")
