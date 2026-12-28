from dataclasses import dataclass, field
from . import numeric



def build_division_steps(value: int):
    """
    封装除基取余步骤，调用 numeric 的 divide_rows
    返回 (步骤列表, 二进制字符串)
    """
    # 处理0的特殊情况
    if value == 0:
        return [{"current":0, "quotient":0, "remainder":0, "text":"0，二进制结果：0"}], "0"

    rows = numeric.divide_rows(value)
    steps = []
    for n, q, r in rows:
        steps.append({
            "current": n,
            "quotient": q,
            "remainder": r,
            "text": f"{n} ÷ 2 = {q}，余数 {r}"
        })
    # 倒序拼接二进制
    binary_str = "".join(str(r) for _, _, r in reversed(rows))
    return steps, binary_str
    

def build_sign_steps(value: int, width: int):
    """生成原码、反码、补码的推导步骤。"""
    desc = numeric.describe(value, width)
    steps = []

    if value > 0:
        steps.append({
            "text": f"{value} 是正数，符号位为 0"
        })
    elif value < 0:
        steps.append({
            "text": f"{value} 是负数，符号位为 1，绝对值为 {abs(value)}"
        })
    else:
        steps.append({
            "text": "数值为 0，符号位为 0"
        })

    if desc.orig is None:
        steps.append({
            "text": "该数值在当前字长下没有原码（最小负数）。",
            "orig": None
        })
    else:
        steps.append({
            "text": f"原码：{desc.orig}",
            "orig": desc.orig
        })

    if desc.inv is None:
        steps.append({
            "text": "该数值在当前字长下没有反码（最小负数）。",
            "inv": None
        })
    else:
        steps.append({
            "text": f"反码：{desc.inv}",
            "inv": desc.inv
        })

    steps.append({
        "text": f"补码：{desc.comp}",
        "comp": desc.comp
    })

    return steps, desc.orig, desc.inv, desc.comp


@dataclass(frozen=True)
class Step:
    index: int
    title: str
    detail: str
    state: dict = field(default_factory=dict, compare=False)


def _get_value(model, name, default=None):
    if isinstance(model, dict):
        return model.get(name, default)
    return getattr(model, name, default)


def _to_step(index: int, raw):
    if isinstance(raw, dict):
        text = raw.get("text", "")
        return Step(
            index=index,
            title=text,
            detail=text,
            state=raw,
        )

    text = str(raw)
    return Step(
        index=index,
        title=text,
        detail=text,
        state={"value": raw},
    )


def _make_final_step(index: int, title: str, bits: str):
    if bits is None:
        return None

    return Step(
        index=index,
        title=title,
        detail=title,
        state={"bits": bits},
    )


def _build_orig_steps(value: int, width: int):

    desc = numeric.describe(value, width)
    steps = []

    if value > 0:
        steps.append({
            "text": f"{value} 是正数，符号位为 0"
        })
    elif value < 0:
        steps.append({
            "text": f"{value} 是负数，符号位为 1，绝对值为 {abs(value)}"
        })
    else:
        steps.append({
            "text": "数值为 0，符号位为 0"
        })

    if desc.orig is None:
        steps.append({
            "text": "该数值在当前字长下没有原码（最小负数）。",
            "orig": None,
        })

    return steps, desc


def _build_inv_steps(value: int, width: int):
    desc = numeric.describe(value, width)
    items = []

    if value > 0:
        items.append({
            "text": f"{value} 是正数，符号位为 0"
        })
    elif value < 0:
        items.append({
            "text": f"{value} 是负数，符号位为 1，绝对值为 {abs(value)}"
        })
    else:
        items.append({
            "text": "数值为 0，符号位为 0"
        })

    if desc.orig is None:
        items.append({
            "text": "该数值在当前字长下没有原码（最小负数）。",
            "bits": None,
        })
        return items, desc

    items.append({
        "text": f"原码：{desc.orig}",
        "bits": desc.orig,
    })

    if value >= 0:
        items.append({
            "text": "正数的反码与原码相同，无需取反。",
            "bits": desc.orig,
        })
    else:
        bits = list(desc.orig)

        # 第 0 位是符号位，不动；后面每一位依次取反
        for pos in range(1, width):
            old = bits[pos]
            bits[pos] = "1" if old == "0" else "0"
            new_bits = "".join(bits)

            items.append({
                "text": f"第 {pos + 1} 位取反：{old} → {bits[pos]}",
                "bits": new_bits,
            })


    if desc.inv is None:
        items.append({
            "text": "该数值在当前字长下没有反码（最小负数）。",
            "bits": None,
        })

    return items, desc


def _build_comp_steps(value: int, width: int):
    desc = numeric.describe(value, width)
    items = []

    if value > 0:
        items.append({
            "text": f"{value} 是正数，符号位为 0"
        })
    elif value < 0:
        items.append({
            "text": f"{value} 是负数，符号位为 1，绝对值为 {abs(value)}"
        })
    else:
        items.append({
            "text": "数值为 0，符号位为 0"
        })

    if desc.comp is None:
        items.append({
            "text": "当前字长下无法表示该数值。",
            "bits": None,
        })
        return items, desc

    if value >= 0:
        items.append({
            "text": f"原码：{desc.orig}",
            "bits": desc.orig,
        })
        items.append({
            "text": "正数的补码与原码相同，无需加 1。",
            "bits": desc.comp,
        })
        return items, desc

    if desc.inv is None:
        items.append({
            "text": "该数值在当前字长下没有反码（最小负数），直接得到补码。",
            "bits": desc.comp,
        })
        return items, desc

    items.append({
        "text": f"反码：{desc.inv}",
        "bits": desc.inv,
    })

    bits = list(desc.inv)
    carry = 1

    for pos in range(width - 1, -1, -1):
        if carry == 0:
            break

        old = bits[pos]

        if old == "0":
            bits[pos] = "1"
            carry = 0
            new_bits = "".join(bits)
            items.append({
                "text": f"第 {pos + 1} 位加 1：0 → 1，没有继续进位。",
                "bits": new_bits,
            })
        else:
            bits[pos] = "0"
            new_bits = "".join(bits)
            items.append({
                "text": f"第 {pos + 1} 位加 1：1 → 0，继续向前进位。",
                "bits": new_bits,
            })

    if carry == 1:
        items.append({
            "text": "发生了超出字长范围的进位。",
            "bits": "".join(bits),
        })

    return items, desc

def steps(model, key):
    value = _get_value(model, "value")
    width = _get_value(model, "width", 8)

    if value is None:
        raise ValueError("model 中必须提供 value")

    # 兼容旧名字，主程序使用 bin
    if key == "binary":
        key = "bin"

    if key not in {"dec", "bin", "orig", "inv", "comp"}:
        raise ValueError(f"不支持的 key: {key}")

    if key == "dec":
        return [
            Step(
                index=1,
                title=f"十进制：{value}",
                detail=f"当前十进制数值为 {value}",
                state={"text": str(value)},
            )
        ]

    if key == "bin":
        raw_steps, _ = build_division_steps(value)
        binary_str = numeric.describe(value, width).binary

        result = [
        _to_step(i, item)
        for i, item in enumerate(raw_steps, start=1)
    ]
        final_step = _make_final_step(
        len(result) + 1,
        "二进制",
        binary_str,
    )

        if final_step is not None:
            result.append(final_step)
            return result

    if key == "orig":
        raw_orig, desc = _build_orig_steps(value, width)
        result = [
            _to_step(i, item)
            for i, item in enumerate(raw_orig, start=1)
        ]

        if desc.orig is not None:
            final_step = _make_final_step(
                len(result) + 1,
                "原码",
                desc.orig,
            )
            if final_step is not None:
                result.append(final_step)

        return result
    if key == "inv":
        raw_inv, desc = _build_inv_steps(value, width)
        result = [
            _to_step(i, item)
            for i, item in enumerate(raw_inv, start=1)
        ]

        if desc.inv is not None:
            final_step = _make_final_step(
                len(result) + 1,
                "反码",
                desc.inv,
            )
            if final_step is not None:
                result.append(final_step)

        return result
    if key == "comp":
        raw_comp, desc = _build_comp_steps(value, width)
        result = [
            _to_step(i, item)
            for i, item in enumerate(raw_comp, start=1)
        ]

        if desc.comp is not None:
            final_step = _make_final_step(
                len(result) + 1,
                "补码",
                desc.comp,
            )
            if final_step is not None:
                result.append(final_step)

        return result

    raw_steps, orig, inv, comp = build_sign_steps(value, width)
    result = [
        _to_step(i, item)
        for i, item in enumerate(raw_steps, start=1)
    ]

    result = [
    _to_step(i, item)
    for i, item in enumerate(raw_steps, start=1)]

    if key == "orig":
        final_step = _make_final_step(len(result)+1, "原码", orig)
    elif key == "inv":
        final_step = _make_final_step(len(result)+1, "反码", inv)
    elif key == "comp":
        final_step = _make_final_step(len(result)+1, "补码", comp)
    else:
        raise ValueError(f"不支持的 key：{key}")

    if final_step is not None:
        result.append(final_step)

    return result
