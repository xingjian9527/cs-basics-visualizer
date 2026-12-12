"""tests/test_numeric.py — src/core/numeric.py 的推导逻辑单元测试

只测纯函数，不开窗口、不依赖显示环境，因此可以在任何机器上直接跑：

    python -m unittest discover -s tests -v

覆盖范围：
    1. 4 / 8 / 16 三种字长的上下界，以及越界时 describe() 抛 ValueError
    2. 每个字长的最小负数 -2^(w-1)：原码 / 反码为 None，补码是 1 后面全 0
    3. 补码与按权展开互验：weighted_sum(comp) 必须等于原数
    4. 进位链：谁被改写、补码说明是否跟实际进位一致
    5. frozen dataclass 里带 list 字段时仍然可哈希（能放进 set / dict）
    6. 除基取余竖式的正确性
"""

import os
import sys
import unittest

# 让测试能从项目根目录导入 src.core.numeric（不要求 src 是已安装的包）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.core.numeric import (  # noqa: E402
    DEFAULT_WIDTH,
    WIDTHS,
    add_one_chain,
    bits_of,
    bounds,
    describe,
    divide_rows,
    fits,
    magnitude_bits,
    orig_bounds,
    to_comp,
    to_inv,
    to_orig,
    weighted_sum,
    weighted_terms,
)


class TestBounds(unittest.TestCase):
    """字长决定表示范围。"""

    def test_default_width(self):
        self.assertEqual(DEFAULT_WIDTH, 8)
        self.assertEqual(WIDTHS, (4, 8, 16))

    def test_bounds_of_each_width(self):
        self.assertEqual(bounds(4), (-8, 7))
        self.assertEqual(bounds(8), (-128, 127))
        self.assertEqual(bounds(16), (-32768, 32767))

    def test_orig_bounds_is_narrower_by_one(self):
        for w in WIDTHS:
            low, high = bounds(w)
            o_low, o_high = orig_bounds(w)
            self.assertEqual(o_low, low + 1)
            self.assertEqual(o_high, high)

    def test_fits_includes_both_ends(self):
        for w in WIDTHS:
            low, high = bounds(w)
            self.assertTrue(fits(low, w))
            self.assertTrue(fits(high, w))
            self.assertFalse(fits(low - 1, w))
            self.assertFalse(fits(high + 1, w))

    def test_describe_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            describe(-129, 8)
        with self.assertRaises(ValueError):
            describe(128, 8)

    def test_describe_rejects_unknown_width(self):
        with self.assertRaises(ValueError):
            describe(0, 7)


class TestMinimumNegative(unittest.TestCase):
    """-2^(w-1) 是有补码、没原码没反码的那个特例。"""

    def test_each_width(self):
        for w in WIDTHS:
            low, _high = bounds(w)
            m = describe(low, w)
            self.assertIsNone(m.orig, f"{w} 位 {low} 不该有原码")
            self.assertIsNone(m.inv, f"{w} 位 {low} 不该有反码")
            self.assertEqual(m.comp, "1" + "0" * (w - 1))
            self.assertEqual(weighted_sum(m.comp), low)

    def test_note_explains_the_special_case(self):
        m = describe(-128, 8)
        self.assertIn("没有原码和反码", m.comp_note)


class TestKnownValues(unittest.TestCase):
    """几个手算过的数字，防止推导偷偷改错。"""

    def test_minus_twenty_in_eight_bits(self):
        m = describe(-20, 8)
        self.assertEqual(m.binary, "00010100")
        self.assertEqual(m.orig, "10010100")
        self.assertEqual(m.inv, "11101011")
        self.assertEqual(m.comp, "11101100")
        self.assertEqual(m.hex_text, "0xEC")
        self.assertEqual(m.magnitude, 20)
        self.assertTrue(m.negative)

    def test_minus_eight_in_four_bits(self):
        m = describe(-8, 4)
        self.assertIsNone(m.orig)
        self.assertIsNone(m.inv)
        self.assertEqual(m.comp, "1000")
        self.assertEqual(m.hex_text, "0x8")

    def test_zero(self):
        m = describe(0, 8)
        self.assertEqual(m.orig, "00000000")
        self.assertEqual(m.inv, "00000000")
        self.assertEqual(m.comp, "00000000")
        self.assertFalse(m.negative)
        self.assertEqual(m.sign_bit, "0")

    def test_positive_numbers_have_identical_orig_inv_comp(self):
        for v in (1, 7, 25, 127):
            m = describe(v, 8)
            self.assertEqual(m.orig, m.inv)
            self.assertEqual(m.inv, m.comp)


class TestCompIsSelfConsistent(unittest.TestCase):
    """补码按权展开必须还原成原数，这条是整个模块的地基。"""

    def test_all_values_in_four_bits(self):
        for v in range(-8, 8):
            self.assertEqual(weighted_sum(describe(v, 4).comp), v)

    def test_all_values_in_eight_bits(self):
        for v in range(-128, 128):
            self.assertEqual(weighted_sum(describe(v, 8).comp), v)

    def test_sixteen_bit_edges_and_samples(self):
        values = [-32768, -32767, -1234, -256, -255, -1, 0, 1,
                  255, 256, 1234, 32766, 32767]
        for v in values:
            self.assertEqual(weighted_sum(describe(v, 16).comp), v)

    def test_weighted_terms_negates_only_the_top_bit(self):
        terms = weighted_terms("10000000")
        self.assertEqual(terms[0], (7, -128, 1))
        self.assertTrue(all(w > 0 for _e, w, _b in terms[1:]))

    def test_bits_of_matches_describe(self):
        for w in WIDTHS:
            low, high = bounds(w)
            for v in (low, low + 1, -1, 0, 1, high):
                self.assertEqual(bits_of(v, w), describe(v, w).comp)


class TestCarryChain(unittest.TestCase):
    """反码加一到补码，进位到哪一位必须跟画面一致。"""

    def test_no_carry_when_last_bit_is_zero(self):
        inv = describe(-5, 8).inv          # 11111010
        comp, carries = add_one_chain(inv)
        self.assertEqual(comp, "11111011")
        self.assertFalse(any(carries))

    def test_two_carries_for_minus_twenty(self):
        inv = describe(-20, 8).inv         # 11101011
        comp, carries = add_one_chain(inv)
        self.assertEqual(comp, "11101100")
        self.assertEqual([i for i, c in enumerate(carries) if c], [6, 7])

    def test_carries_length_equals_width(self):
        for w in WIDTHS:
            _c, carries = add_one_chain(describe(-1, w).inv or "1" * w)
            self.assertEqual(len(carries), w)

    def test_note_matches_actual_carries(self):
        self.assertIn("没有产生进位", describe(-5, 8).comp_note)
        self.assertIn("连续进位 2 位", describe(-20, 8).comp_note)

    def test_note_never_claims_full_chain_when_it_is_not(self):
        for v, w in ((-5, 8), (-1, 8), (-3, 4), (-7, 8)):
            m = describe(v, w)
            changed = sum(1 for c in m.carries if c)
            if changed == 0:
                self.assertNotIn("传到最高位", m.comp_note)
                self.assertNotIn("连续进位", m.comp_note)

    def test_positive_numbers_have_no_carry_chain(self):
        """正数的补码就是原码，根本没有「反码加一」这一步，不该亮进位。"""
        for v in (0, 1, 7, 25, 127):
            m = describe(v, 8)
            self.assertFalse(any(m.carries), f"{v} 不该有进位链")

    def test_comp_equals_inv_plus_one(self):
        for w in WIDTHS:
            low, _high = bounds(w)
            for v in range(low + 1, 0):
                m = describe(v, w)
                comp, _carries = add_one_chain(m.inv)
                self.assertEqual(comp, m.comp, f"{w} 位 {v}")


class TestOrigAndInv(unittest.TestCase):
    """原码是符号位 + 绝对值，反码是符号位不动、数值位取反。"""

    def test_orig_is_sign_plus_magnitude(self):
        for v in (-1, -20, -127):
            self.assertEqual(to_orig(v, 8)[0], "1" + magnitude_bits(abs(v), 7))

    def test_inv_flips_every_bit_but_the_sign(self):
        for v in (-1, -5, -20, -127):
            orig = to_orig(v, 8)[0]
            inv = to_inv(v, 8)[0]
            self.assertEqual(inv[0], "1")
            self.assertEqual(inv[1:], "".join("1" if ch == "0" else "0" for ch in orig[1:]))

    def test_positive_notes_say_identical(self):
        self.assertIn("符号位是 0", to_orig(5, 8)[1])
        self.assertIn("相同", to_inv(5, 8)[1])
        self.assertIn("相同", to_comp(5, 8)[1])


class TestModel(unittest.TestCase):
    """Model 是 frozen dataclass，界面直接拿去用，不该有副作用。"""

    def test_hashable_despite_list_fields(self):
        m = describe(-20, 8)
        self.assertIsInstance(hash(m), int)
        self.assertEqual(len({m, describe(-20, 8)}), 1)

    def test_sign_bit_and_value_bits(self):
        m = describe(-20, 8)
        self.assertEqual(m.sign_bit, "1")
        self.assertEqual(m.value_bits, "1101100")

    def test_bits_for_each_cell(self):
        m = describe(-20, 8)
        self.assertIsNone(m.bits_for("dec"))
        self.assertEqual(m.bits_for("bin"), "00010100")
        self.assertEqual(m.bits_for("orig"), "10010100")
        self.assertEqual(m.bits_for("inv"), "11101011")
        self.assertEqual(m.bits_for("comp"), "11101100")

    def test_bits_for_returns_none_on_the_special_case(self):
        m = describe(-128, 8)
        self.assertIsNone(m.bits_for("orig"))
        self.assertIsNone(m.bits_for("inv"))
        self.assertEqual(m.bits_for("comp"), "10000000")

    def test_title(self):
        m = describe(0, 8)
        self.assertEqual(m.title("comp"), "补码")
        self.assertEqual(m.title("bin"), "二进制")


class TestDivideRows(unittest.TestCase):
    """除基取余的竖式。"""

    def test_twenty(self):
        self.assertEqual(divide_rows(20), [(20, 10, 0), (10, 5, 0), (5, 2, 1),
                                           (2, 1, 0), (1, 0, 1)])

    def test_zero_terminates(self):
        self.assertEqual(divide_rows(0), [(0, 0, 0)])

    def test_remainders_read_bottom_up_are_the_bits(self):
        rows = divide_rows(20)
        bits = "".join(str(r) for _n, _q, r in reversed(rows))
        self.assertEqual(bits, "10100")

    def test_negative_uses_absolute_value(self):
        self.assertEqual(divide_rows(-20), divide_rows(20))


if __name__ == "__main__":
    unittest.main()