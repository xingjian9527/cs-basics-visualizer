"""tests/test_steps.py 对steps模块单元测试"""
import os
import sys
import unittest

# 和test_numeric保持一致，处理导入路径
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.core.steps import build_division_steps, build_sign_steps
  # noqa: E402


class TestSteps(unittest.TestCase):
    def test_value_zero(self):
        steps, binary = build_division_steps(0)
        self.assertEqual(binary, "0")
        self.assertEqual(len(steps), 1)

    def test_value_thirteen(self):
        steps, binary = build_division_steps(13)
        self.assertEqual(binary, "1101")
        self.assertEqual(len(steps), 4)
        self.assertEqual(steps[0]["remainder"], 1)
        self.assertEqual(steps[3]["remainder"], 1)

    def test_value_one(self):
        steps, binary = build_division_steps(1)
        self.assertEqual(binary, "1")

    def test_build_sign_steps_negative(self):
        steps, orig, inv, comp = build_sign_steps(-5, 8)

        self.assertEqual(orig, "10000101")
        self.assertEqual(inv, "11111010")
        self.assertEqual(comp, "11111011")
        self.assertEqual(len(steps), 4)

    def test_build_sign_steps_positive(self):
        steps, orig, inv, comp = build_sign_steps(5, 8)

        self.assertEqual(orig, "00000101")
        self.assertEqual(inv, "00000101")
        self.assertEqual(comp, "00000101")
        self.assertEqual(len(steps), 4)

    def test_build_sign_steps_zero(self):
        steps, orig, inv, comp = build_sign_steps(0, 8)

        self.assertEqual(orig, "00000000")
        self.assertEqual(inv, "00000000")
        self.assertEqual(comp, "00000000")
        self.assertEqual(len(steps), 4)

    def test_build_sign_steps_minimum_negative(self):
        steps, orig, inv, comp = build_sign_steps(-128, 8)

        self.assertIsNone(orig)
        self.assertIsNone(inv)
        self.assertEqual(comp, "10000000")
        self.assertEqual(len(steps), 4)

    def test_steps_entry_binary(self):
        from src.core.steps import steps, Step

        result = steps({"value": 5, "width": 8}, "binary")

        self.assertTrue(len(result) > 0)
        self.assertIsInstance(result[0], Step)
        self.assertEqual(result[0].index, 1)
        self.assertEqual(result[-1].state["bits"], "00000101")
        self.assertEqual(result[-1].index, len(result))
        {item for item in result}

    def test_steps_entry_complement(self):
        from src.core.steps import steps, Step

        result = steps({"value": -5, "width": 8}, "comp")

        self.assertTrue(len(result) > 0)
        self.assertIsInstance(result[0], Step)
        self.assertEqual(result[-1].state["bits"], "11111011")
        self.assertEqual(result[0].index, 1)
        self.assertEqual(result[-1].index, len(result))
        for i, item in enumerate(result, start=1):
            self.assertEqual(item.index, i)
        {item for item in result}
    def test_steps_entry_original(self):
        from src.core.steps import steps, Step

        result = steps({"value": -5, "width": 8}, "orig")

        self.assertTrue(len(result) > 0)
        self.assertIsInstance(result[0], Step)
        self.assertEqual(result[-1].state["bits"], "10000101")
        self.assertEqual(result[0].index, 1)
        self.assertEqual(result[-1].index, len(result))
        for i, item in enumerate(result, start=1):
            self.assertEqual(item.index, i)
        {item for item in result}
    def test_steps_entry_inverse(self):
        from src.core.steps import steps, Step

        result = steps({"value": -5, "width": 8}, "inv")

        self.assertTrue(len(result) > 0)
        self.assertIsInstance(result[0], Step)
        self.assertEqual(result[-1].state["bits"], "11111010")
        self.assertEqual(result[0].index, 1)
        self.assertEqual(result[-1].index, len(result))
        for i, item in enumerate(result, start=1):
            self.assertEqual(item.index, i)
        {item for item in result}
    def test_steps_entry_decimal(self):
        from src.core.steps import steps, Step

        result = steps({"value": 5, "width": 8}, "dec")

        self.assertTrue(len(result) > 0)
        self.assertIsInstance(result[0], Step)
        self.assertEqual(result[-1].state["text"], "5")
        self.assertEqual(result[0].index, 1)
        self.assertEqual(result[-1].index, len(result))
        for i, item in enumerate(result, start=1):
            self.assertEqual(item.index, i)
        {item for item in result}

    def test_steps_entry_minimum_negative(self):
        from src.core.steps import steps

        result = steps({"value": -128, "width": 8}, "comp")

        self.assertEqual(result[-1].state["bits"], "10000000")

if __name__ == "__main__":
    unittest.main()