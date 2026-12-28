from src.core.numeric import divide_rows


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