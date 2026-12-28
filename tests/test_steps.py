"""tests/test_steps.py 对steps模块单元测试"""
import os
import sys
import unittest

# 和test_numeric保持一致，处理导入路径
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.core.steps import build_division_steps  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()