from src.core.numeric import divide_rows, describe


def build_division_steps(value: int):
    """
    封装除基取余步骤，调用 numeric 的 divide_rows
    返回 (步骤列表, 二进制字符串)
    """
    # 处理0的特殊情况
    if value == 0:
        return [{"current":0, "quotient":0, "remainder":0, "text":"0，二进制结果：0"}], "0"

    rows = divide_rows(value)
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
    desc = describe(value, width)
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