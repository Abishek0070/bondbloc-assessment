import json
import unittest

from evaluation import equal, matching, score
from receipt import Receipt, normalize, parse_prediction


def item(name="Tea", quantity=2, unit_price=1.50, amount=3):
    return {"name": name, "quantity": quantity, "unit_price": unit_price, "amount": amount}


def receipt(**overrides):
    return {
        "vendor": "Corner Cafe", "date": "2026-12-01", "receipt_number": None, "currency": "USD",
        "items": [item()], "subtotal": 3, "tax": None, "discount": None, "total": 3, **overrides,
    }


class ValidationTests(unittest.TestCase):
    def test_normalization_retains_original(self):
        raw = json.dumps(receipt(vendor="  Corner   Cafe ", date="01 Dec 2026", currency="usd"))
        result = parse_prediction(raw)
        self.assertEqual(result["raw"], raw)
        self.assertEqual(result["normalized"], normalize(Receipt.model_validate(receipt())))
        self.assertIn("missing_value", {issue["code"] for issue in result["validation_issues"]})

    def test_invalid_json_and_missing_key(self):
        self.assertEqual(parse_prediction("{")["validation_issues"][0]["code"], "json_invalid")
        data = receipt()
        del data["total"]
        self.assertIn("missing", {issue["code"] for issue in
                                  parse_prediction(json.dumps(data))["validation_issues"]})

    def test_strict_numbers(self):
        for value in ("3.00", "1,000", True, float("inf")):
            with self.subTest(value=value):
                result = parse_prediction(json.dumps(receipt(total=value)))
                self.assertIsNone(result["normalized"])
                self.assertEqual(result["validation_issues"][0]["field"], "total")
        self.assertIsNotNone(parse_prediction(json.dumps(receipt(items=[item(quantity=0.5)])))["normalized"])

    def test_invalid_date_and_arithmetic_are_flagged(self):
        result = parse_prediction(json.dumps(receipt(date="2026-02-30", items=[item(amount=4)],
                                                     tax=0.25, discount=0.50)))
        issues = {(issue["code"], issue["field"]) for issue in result["validation_issues"]}
        self.assertTrue({("invalid_date", "date"), ("inconsistent_amount", "items.0.amount"),
                         ("inconsistent_amount", "subtotal"),
                         ("inconsistent_amount", "total")} <= issues)
        self.assertEqual(result["normalized"]["items"][0]["amount"], 4)
        self.assertEqual(result["normalized"]["date"], "2026-02-30")


class EvaluationTests(unittest.TestCase):
    def test_comparisons(self):
        self.assertTrue(equal(" Corner   CAFE ", "corner cafe", "vendor"))
        self.assertTrue(equal("2026-12-01", "December 1, 2026", "date"))
        self.assertFalse(equal("2026-02-30", "2026-02-30", "date"))
        self.assertTrue(equal(3, 3.02, "total"))
        self.assertFalse(equal(3, 3.03, "total"))
        self.assertFalse(equal(None, 0, "tax"))

    def test_reordered_and_extra_items(self):
        tea, coffee = item(), item("Coffee")
        rows, tp, found, wanted = score(
            receipt(items=[tea, coffee]), receipt(items=[coffee, tea, tea]),
        )
        self.assertEqual((tp, found, wanted), (2, 3, 2))
        self.assertEqual(sum(not row[-1] for row in rows), 4)

    def test_partial_match_scores_only_correct_fields(self):
        rows, tp, found, wanted = score(receipt(), receipt(items=[item(amount=4)]))
        self.assertEqual((tp, found, wanted), (0, 1, 1))
        self.assertEqual([row[0] for row in rows if not row[-1]], ["item.amount"])

    def test_matching_finds_maximum_with_overlapping_tolerance(self):
        wanted = [item(amount=3.02), item(amount=2.99)]
        found = [item(amount=3), item(amount=3.04)]
        self.assertEqual(len(matching(wanted, found)), 2)

    def test_failed_receipt_penalizes_even_null_fields(self):
        rows, tp, found, wanted = score(receipt(), None)
        self.assertEqual((tp, found, wanted), (0, 0, 1))
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(not row[-1] for row in rows))


if __name__ == "__main__":
    unittest.main()
