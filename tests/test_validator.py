import unittest
from datetime import date

from validator import date_review, route


class Tests(unittest.TestCase):
    def test_window(self):
        d = date(2026, 12, 22)
        self.assertTrue(date_review("2028-11-13", 0.96, d))
        self.assertFalse(date_review("2028-11-13", 0.96, d, max_days_ahead=None))
        self.assertFalse(date_review("2026-12-22", 0.96, d))
        self.assertTrue(date_review("2026-02-30", 0.99, d))
        self.assertTrue(date_review("2026-11-15", 0.08, d))

    def test_money(self):
        a = dict(
            currency="USD",
            quantity="3",
            unit_price="13.01",
            line_amount="39.03",
            handling="3.75",
            total="42.78",
        )
        g = dict.fromkeys(a, 0.99)
        e = dict(g, handling=0.18)
        self.assertEqual(route(a, e, g, simple_template=True), "corroborated")
        self.assertTrue(route(a, e, g).startswith("review"))
        for k, v in [
            ("handling", "3.76"),
            ("quantity", "4"),
            ("currency", "EUR"),
            ("total", ""),
            ("unit_price", "13.02"),
        ]:
            self.assertTrue(
                route(dict(a, **{k: v}), e, g, simple_template=True).startswith(
                    "review"
                )
            )


if __name__ == "__main__":
    unittest.main()
