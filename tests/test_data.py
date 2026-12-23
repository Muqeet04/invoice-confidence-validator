import unittest
from datetime import date

from benchmark import ROOT, load, summarize
from validator import assess, parse_fields


class Study(unittest.TestCase):
    def test_reference_counts(self):
        data = load()
        self.assertEqual(len(data), 37)
        for name, fields in data.items():
            self.assertEqual(len(fields), 8)
            self.assertTrue((ROOT / "data/invoices" / name).exists())
            self.assertTrue((ROOT / "data/previews" / (name[:-4] + ".png")).exists())
        rows = summarize(data, date(2026, 12, 22), 0.80, 0)
        self.assertEqual(
            [
                sum(row[k] for row in rows)
                for k in [
                    "Error",
                    "Score flag",
                    "Window flag",
                    "Handling score flag",
                    "Handling check",
                ]
            ],
            [5, 4, 5, 26, 3],
        )
        self.assertEqual(
            sum(
                v["value"] == v["expected"]
                for obj in data.values()
                for v in obj.values()
            ),
            291,
        )

    def test_json(self):
        obj = parse_fields((ROOT / "data/example.json").read_bytes())
        flags, _ = assess(obj, date(2026, 12, 22))
        self.assertEqual(flags["date"], ["After permitted invoice window"])
        self.assertTrue(flags["handling"])
        flags, _ = assess(obj, date(2026, 12, 22), 0.97, 3650)
        self.assertEqual(flags["date"], ["Check extraction"])

    def test_reject_invalid(self):
        for raw in [
            "{}",
            "null",
            "bogus",
            '{"date":{},"date":{}}',
            '{"total":{"value":123}}',
            '{"date":{"value":"x","score":{"grounding_score":true}}}',
            '{"date":{"value":"x","score":{"extraction_score":NaN}}}',
            "x" * 1048577,
        ]:
            with self.assertRaises(ValueError):
                parse_fields(raw)

    def test_missing(self):
        obj = parse_fields('{"date":{"value":"2026-01-01"}}')
        flags, _ = assess(obj, date(2026, 12, 22))
        self.assertTrue(all(flags.values()))


def test_confidence_bands():
    from benchmark import by_band

    data = load()
    bands = by_band(data, "All fields")
    assert sum(b["Fields"] for b in bands) == 296
    assert sum(b["Errors"] for b in bands) == 5
    assert by_band(data, "date")[-1]["Errors"] == 1
    assert sum(b["Errors"] for b in by_band(data, "handling")) == 0


def test_grounding_and_extraction_stay_separate():
    fields = load()["enhanced5-2.pdf"]
    flags, _ = assess(fields, date(2029, 1, 1), simple=True)
    assert not flags["date"]
    assert "Check grounding" in flags["currency"]
    assert fields["date"]["score"]["extraction_score"] == 0.96


def test_rule_boundaries():
    fields = load()["source5.pdf"]
    flags, _ = assess(fields, date(2026, 11, 14), days=1, simple=True)
    assert not flags["date"]
    flags, _ = assess(fields, date(2026, 11, 14), days=0, simple=True)
    assert flags["date"]
    fields["total"]["value"] = "75.94"
    flags, status = assess(fields, date(2026, 11, 15), simple=True)
    assert status == "review: arithmetic mismatch"
    assert flags["handling"]
