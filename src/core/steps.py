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


def steps(model, key):
    value = _get_value(model, "value")
    width = _get_value(model, "width", 8)

    if value is None:
        raise ValueError("model 中必须提供 value")

    if key == "binary":
        raw_steps, binary_str = build_division_steps(value)
        result = [
            _to_step(i, item)
            for i, item in enumerate(raw_steps)
        ]
        final_step = _make_final_step(
            len(result),
            "二进制",
            binary_str,
        )
        if final_step is not None:
            result.append(final_step)
        return result

    raw_steps, orig, inv, comp = build_sign_steps(value, width)
    result = [
        _to_step(i, item)
        for i, item in enumerate(raw_steps)
    ]

    if key == "orig":
        final_step = _make_final_step(len(result), "原码", orig)
    elif key == "inv":
        final_step = _make_final_step(len(result), "反码", inv)
    elif key == "comp":
        final_step = _make_final_step(len(result), "补码", comp)
    else:
        raise ValueError(f"不支持的 key：{key}")

    if final_step is not None:
        result.append(final_step)

    return result
