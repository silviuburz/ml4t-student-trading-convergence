"""Check the project page's stock comparison against the replication bundle."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class StockTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_table = False
        self.row = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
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
    def test_pooled_sharpe_changes_and_intervals(self):
        table = StockTable()
        table.feed((ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
        table.close()
        paper = json.loads((ROOT / "paper_data.json").read_text(encoding="utf-8"))
        stocks = paper["data"]["designs"]["robustness"]["by_symbol"]
        expected = []
        for symbol, results in stocks.items():
            sharpe = results["ensemble_sharpe"]
            low, high = sharpe["percentile_95_ci"]
            expected.append([symbol, f"{sharpe['difference']:+.3f}", f"[{low:+.3f}, {high:+.3f}]"])
        self.assertCountEqual(table.rows, expected)


if __name__ == "__main__":
    unittest.main()
