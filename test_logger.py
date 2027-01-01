import unittest
from logger import parse

FRAME = "CS,1,5000,0,OK,4800,450,21,44,OK,4900,440,20,43"


class Bench(unittest.TestCase):
    def test_swap(self):
        for control, delta in [("A", 10), ("B", -10)]:
            row = parse(FRAME, "demo", control)
            self.assertEqual(row["control_minus_test_ppm"], delta)
            self.assertEqual(row["sensor_a_id"], "A-ch0")
            self.assertEqual(row["pressure_hPa"], "")

    def test_invalid(self):
        for old, new, flag in [
            ("OK,4900,440,20,43", "I2C,,,,", "b_I2C"),
            ("450", "399", "a_ppm_range"), ("44,", "96,", "a_condensation_risk"),
            ("21,", "51,", "a_temperature"), ("4800", "1000", "a_stale"),
            ("4800", "3500", "skew"), ("450", "nan", "a_ppm_range")]:
            row = parse(FRAME.replace(old, new), "demo")
            self.assertIn(flag, row["flags"])
            self.assertEqual(row["control_minus_test_ppm"], "")

    def test_parse(self):
        self.assertRaises(ValueError, parse, FRAME[:-5], "demo")
        self.assertEqual(parse(FRAME, "demo", previous=9)["flags"], "restart")
        self.assertEqual(parse(FRAME.replace("450", "440"), "demo")["control_minus_test_ppm"], 0)
