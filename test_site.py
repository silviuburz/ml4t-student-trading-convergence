"""Check the indicator experiment and stock comparison against the replication bundle."""
import hashlib
import json
import os
import unittest
from html.parser import HTMLParser
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class PaperPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.indicators = []
        self.scripts = []
        self.in_table = False
        self.row = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.scripts.append(dict(attrs)["src"])
        elif tag == "input" and dict(attrs).get("name") == "indicator":
            self.indicators.append(dict(attrs)["value"])
        elif tag == "table":
            self.in_table = dict(attrs).get("id") == "pooled-sharpe"
        elif self.in_table and tag == "th" and dict(attrs).get("scope") == "row":
            self.row = []

    def handle_data(self, data):
        if self.row is not None and data.strip():
            self.row.append(data.strip().replace("\u2212", "-"))

    def handle_endtag(self, tag):
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == "table":
            self.in_table = False


class PaperSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PaperPage()
        cls.page.feed((ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
        cls.page.close()
        cls.terms = json.loads((ROOT / "replay" / "designs.json").read_text(encoding="utf-8"))["terms"]
        cls.asset = (ROOT / "docs" / "assets" / "design-counts.js").read_bytes()
        cls.lookup = json.loads(cls.asset.decode().strip().removeprefix("const designCounts = ").removesuffix(";"))

    def test_exact_and_near_matches_for_every_five_indicator_choice(self):
        version = hashlib.sha256(self.asset).hexdigest()[:7]
        self.assertEqual(self.page.scripts[0], f"assets/design-counts.js?v={version}")
        matches = self.lookup["matches"]
        options = [frozenset(keys) for keys in combinations(self.page.indicators, 5)
                   if not {"bollinger", "rsi", "sma"}.issubset(keys)]
        self.assertEqual(len(matches), len(options))
        self.assertEqual(matches.keys(), self.lookup["overlap"].keys())
        for i, designs in enumerate(self.terms.values()):
            observed = {frozenset(keys): n for keys, n in designs}
            for choice in options:
                key = ",".join(sorted(choice))
                self.assertEqual(matches[key][i], observed.get(choice, 0), (i, key))
                near = sum(n for design, n in observed.items() if len(choice - design) <= 1)
                self.assertEqual(self.lookup["overlap"][key][i], near, (i, key))

    @unittest.skipUnless(os.environ.get("SITE_BROWSER"), "Set SITE_BROWSER for the Playwright checks")
    def test_sixth_pick_replaces_oldest_eligible_choice(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.environ["SITE_BROWSER"])
            page = browser.new_page(reduced_motion="reduce")
            page.set_default_timeout(4000)
            page.goto((ROOT / "docs" / "index.html").as_uri() + "#demo")
            demo = page.locator("#demo")
            choices = demo.locator(".choices")
            matches = demo.locator(".students")
            self.assertEqual(matches.all_inner_texts(), ["2 of 893", "165 of 1,164"])
            choices.locator("[value=roc]").press("Space")
            self.assertFalse(choices.locator("[value=rsi]").is_checked())
            self.assertEqual(matches.all_inner_texts(), ["0 of 893", "0 of 1,164"])
            demo.locator("[value=overlap]").check()
            self.assertEqual(matches.all_inner_texts(), ["49 of 893", "265 of 1,164"])
            demo.locator("#example-set").click()
            self.assertEqual(matches.all_inner_texts(), ["130 of 893", "607 of 1,164"])

            demo.locator("#clear-set").click()
            self.assertEqual(demo.locator("output:visible").count(), 0)
            for key in ("momentum", "rsi", "macd", "sma", "cci", "bollinger"):
                choices.locator(f"[value={key}]").check()
            self.assertFalse(choices.locator("[value=rsi]").is_checked())
            self.assertTrue(choices.locator("[value=momentum]").is_checked())
            choices.locator("[value=stochastic]").check()
            self.assertFalse(choices.locator("[value=momentum]").is_checked())
            self.assertEqual(choices.locator(":checked").count(), 5)
            self.assertEqual(choices.locator(":disabled").count(), 0)
            browser.close()

    def test_exclusions_reproduce_variety_across_all_designs(self):
        self.assertEqual(len(self.lookup["terms"]), len(self.terms))
        for (term, designs), row in zip(self.terms.items(), self.lookup["terms"]):
            with self.subTest(term=term):
                counts = sorted((n for _, n in designs), reverse=True)
                self.assertEqual(row["name"], term.replace("_", " "))
                self.assertEqual(row["sets"], len(counts))
                for excluded in range(4):
                    remaining = counts[excluded:]
                    removed = row["top"][:excluded]
                    n = row["students"] - sum(removed)
                    self.assertEqual(n, sum(remaining))
                    squares = row["squares"] - sum(x * x for x in removed)
                    self.assertAlmostEqual(n * n / squares, 1 / sum((x / n) ** 2 for x in remaining))

    def test_pooled_sharpe_changes_and_intervals(self):
        paper = json.loads((ROOT / "paper_data.json").read_text(encoding="utf-8"))
        stocks = paper["data"]["designs"]["robustness"]["by_symbol"]
        expected = []
        for symbol, results in stocks.items():
            sharpe = results["ensemble_sharpe"]
            low, high = sharpe["percentile_95_ci"]
            expected.append([symbol, f"{sharpe['difference']:+.3f}", f"[{low:+.3f}, {high:+.3f}]"])
        self.assertCountEqual(self.page.rows, expected)


if __name__ == "__main__":
    unittest.main()
