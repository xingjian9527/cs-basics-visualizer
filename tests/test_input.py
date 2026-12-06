"""tests/test_input.py — src/ui/input.py 的校验逻辑单元测试

只测纯函数 parse() / validate()，不开窗口、不依赖显示环境，
因此可以在任何机器和 CI 上直接跑：

    python -m unittest discover -s tests -v

覆盖范围：
    1. 十进制的基本形式（正负号、前导零、全角数字）
    2. 多进制前缀的识别（0b / 0o / 0x，大小写混合）
    3. 4 / 8 / 16 三种字长的上下界边界
    4. 各类非法输入的分类提示
    5. validate() 旧接口的向后兼容
"""

import os
import sys
import unittest

# 让测试能从项目根目录导入 ui.input（不要求 ui 是已安装的包）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.ui.input import parse, validate  # noqa: E402


class TestDecimalInput(unittest.TestCase):
    """十进制输入的常规形式。"""

    def test_positive(self):
        self.assertEqual(parse("37", 8)[0], 37)

    def test_negative(self):
        self.assertEqual(parse("-37", 8)[0], -37)

    def test_explicit_plus(self):
        self.assertEqual(parse("+56", 8)[0], 56)

    def test_zero(self):
        self.assertEqual(parse("0", 8)[0], 0)

    def test_leading_zeros(self):
        """007 应被当作 7，而不是八进制。"""
        value, error, info = parse("007", 8)
        self.assertEqual(value, 7)
        self.assertIsNone(error)
        self.assertEqual(info["base"], 10)

    def test_fullwidth_digits(self):
        """全角数字是中文输入法下的常见误输入，应自动转半角。"""
        self.assertEqual(parse("１２３", 8)[0], 123)

    def test_fullwidth_minus(self):
        self.assertEqual(parse("－37", 8)[0], -37)

    def test_whitespace_trimmed(self):
        self.assertEqual(parse("  -37  ", 8)[0], -37)


class TestOtherBases(unittest.TestCase):
    """0b / 0o / 0x 前缀识别。"""

    def test_binary(self):
        value, error, info = parse("0b1010", 8)
        self.assertEqual(value, 10)
        self.assertIsNone(error)
        self.assertEqual(info["base"], 2)
        self.assertEqual(info["prefix"], "0b")

    def test_binary_uppercase_prefix(self):
        self.assertEqual(parse("0B1010", 8)[0], 10)

    def test_binary_negative(self):
        self.assertEqual(parse("-0b101", 8)[0], -5)

    def test_octal(self):
        value, _error, info = parse("0o17", 8)
        self.assertEqual(value, 15)
        self.assertEqual(info["base"], 8)

    def test_hex(self):
        value, _error, info = parse("0x2F", 8)
        self.assertEqual(value, 47)
        self.assertEqual(info["base"], 16)

    def test_hex_uppercase_digits(self):
        self.assertEqual(parse("0X2f", 8)[0], 47)

    def test_underscore_grouping(self):
        """允许 1_000 这类下划线分组写法。"""
        self.assertEqual(parse("1_000", 16)[0], 1000)
        self.assertEqual(parse("0b1010_1010", 16)[0], 170)

    def test_hex_value_converted_to_decimal(self):
        """0x7F 在 8 位下有符号补码正好是 127。"""
        self.assertEqual(parse("0x7F", 8)[0], 127)


class TestWidthBounds(unittest.TestCase):
    """三种字长的上下界与越界一格。"""

    def test_4bit_bounds(self):
        self.assertEqual(parse("-8", 4)[0], -8)
        self.assertEqual(parse("7", 4)[0], 7)

    def test_4bit_overflow(self):
        self.assertIsNotNone(parse("-9", 4)[1])
        self.assertIsNotNone(parse("8", 4)[1])

    def test_8bit_bounds(self):
        self.assertEqual(parse("-128", 8)[0], -128)
        self.assertEqual(parse("127", 8)[0], 127)

    def test_8bit_overflow(self):
        self.assertIsNotNone(parse("-129", 8)[1])
        self.assertIsNotNone(parse("128", 8)[1])

    def test_16bit_bounds(self):
        self.assertEqual(parse("-32768", 16)[0], -32768)
        self.assertEqual(parse("32767", 16)[0], 32767)

    def test_16bit_overflow(self):
        self.assertIsNotNone(parse("-32769", 16)[1])
        self.assertIsNotNone(parse("32768", 16)[1])

    def test_overflow_message_contains_range(self):
        """越界提示里必须带上当前字长的具体区间，否则用户不知道能填多大。"""
        _value, error, _info = parse("300", 8)
        self.assertIn("-128", error)
        self.assertIn("127", error)

    def test_hex_overflow(self):
        """0x80 = 128，在 8 位有符号下越界。"""
        _value, error, _info = parse("0x80", 8)
        self.assertIsNotNone(error)
        self.assertEqual(parse("0x80", 16)[0], 128)

    def test_same_input_differs_by_width(self):
        """同一个 200 在 8 位越界、在 16 位合法，字长确实生效。"""
        self.assertIsNotNone(parse("200", 8)[1])
        self.assertEqual(parse("200", 16)[0], 200)


class TestInvalidInput(unittest.TestCase):
    """非法输入必须给出可读的中文提示，且 value 为 None。"""

    def test_empty(self):
        value, error, _info = parse("", 8)
        self.assertIsNone(value)
        self.assertIn("请先输入", error)

    def test_spaces_only(self):
        self.assertIsNone(parse("   ", 8)[0])

    def test_sign_only(self):
        _value, error, _info = parse("-", 8)
        self.assertIn("符号", error)

    def test_prefix_without_digits(self):
        _value, error, _info = parse("0b", 8)
        self.assertIn("0b", error)

    def test_decimal_point(self):
        _value, error, _info = parse("12.5", 8)
        self.assertIn("整数", error)

    def test_letters(self):
        _value, error, _info = parse("abc", 8)
        self.assertIsNotNone(error)

    def test_space_inside_number(self):
        self.assertIsNone(parse("- 8", 8)[0])

    def test_binary_has_no_digit_2(self):
        _value, error, _info = parse("0b12", 8)
        self.assertIn("二进制", error)

    def test_octal_has_no_digit_8(self):
        self.assertIsNone(parse("0o18", 8)[0])

    def test_hex_with_invalid_letter(self):
        _value, error, _info = parse("0xGG", 8)
        self.assertIn("十六进制", error)


class TestInputPanelState(unittest.TestCase):
    """界面状态一致性：设值之后 get_value() 必须立刻可用。

    这组用例需要图形环境（会真的建一个隐藏的 Tk 窗口）。
    在无显示器的机器或 CI 上会自动 skip，不影响纯函数那 38 项。
    """

    def setUp(self):
        try:
            import tkinter as tk
        except Exception:
            self.skipTest("当前环境没有 tkinter")

        try:
            self.root = tk.Tk()
            self.root.withdraw()          # 不弹窗，只借用事件循环
        except Exception:
            self.skipTest("当前环境无法创建 Tk 窗口")

        from src.ui.input import InputPanel
        self.panel = InputPanel(self.root)
        self.panel.pack()

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_set_value_updates_value(self):
        """评审意见复现：set_value 之后 get_value 不能还是 None。"""
        self.panel.set_value(-37)
        self.assertEqual(self.panel.get_value(), -37)

    def test_set_value_updates_info(self):
        self.panel.set_value(-37)
        info = self.panel.get_info()
        self.assertEqual(info["value"], -37)
        self.assertEqual(info["base"], 10)

    def test_set_value_accepts_prefixed_text(self):
        """set_value 也要能接受 0b1010 这类带前缀的字符串。"""
        self.panel.set_value("0b1010")
        self.assertEqual(self.panel.get_value(), 10)
        self.assertEqual(self.panel.get_info()["base"], 2)

    def test_set_value_out_of_range_clears_value(self):
        """越界值不该被当成合法值，_value 应置空等 _commit 报错。"""
        self.panel.set_value(300)
        self.assertIsNone(self.panel.get_value())

    def test_set_width_resyncs_state(self):
        """8 位下 200 越界，切到 16 位后应立刻变成合法值。"""
        self.panel.set_value(200)
        self.assertIsNone(self.panel.get_value())

        self.panel.set_width(16)
        self.assertEqual(self.panel.get_value(), 200)

    def test_set_width_clears_state_when_overflow(self):
        """反方向：16 位的合法值切到 4 位后越界，_value 应变回 None。"""
        self.panel.set_width(16)
        self.panel.set_value(-1234)
        self.assertEqual(self.panel.get_value(), -1234)

        self.panel.set_width(4)
        self.assertIsNone(self.panel.get_value())


class TestValidateBackwardCompatible(unittest.TestCase):
    """validate() 保持 (value, error) 两元组，老代码不需要改。"""

    def test_returns_two_tuple(self):
        result = validate("37", 8)
        self.assertEqual(len(result), 2)
        self.assertEqual(result, (37, None))

    def test_error_case(self):
        value, error = validate("300", 8)
        self.assertIsNone(value)
        self.assertIsNotNone(error)

    def test_default_width_is_8(self):
        """不传字长时按 8 位处理，与界面默认值一致。"""
        self.assertEqual(validate("127")[0], 127)
        self.assertIsNotNone(validate("128")[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
