"""Build the offline project's exact and four-or-more matches from public counts."""
import json
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDICATORS = ("bollinger", "cci", "ema", "macd", "momentum", "ppo", "roc", "rsi", "sma", "stochastic")


def main():
    source = json.loads((ROOT / "replay" / "designs.json").read_text(encoding="utf-8"))
    terms = []
    matches = {
        ",".join(keys): [] for keys in combinations(INDICATORS, 5)
        if not {"bollinger", "rsi", "sma"}.issubset(keys)
    }
    overlap = {key: [] for key in matches}
    for name, rows in source["terms"].items():
        counts = {",".join(sorted(keys)): n for keys, n in rows}
        if len(counts) != len(rows):
            raise ValueError(f"Duplicate indicator set in {name}")
        sizes = sorted(counts.values(), reverse=True)
        terms.append({
            "name": name.replace("_", " "),
            "students": sum(sizes),
            "sets": len(sizes),
            "squares": sum(n * n for n in sizes),
            "top": sizes[:3],
        })
        designs = [(set(keys), n) for keys, n in rows]
        for key, series in matches.items():
            series.append(counts.get(key, 0))
            chosen = set(key.split(","))
            overlap[key].append(sum(n for design, n in designs if len(chosen & design) >= 4))

    data = json.dumps({"terms": terms, "matches": matches, "overlap": overlap}, separators=(",", ":"))
    target = ROOT / "docs" / "assets" / "design-counts.js"
    target.write_bytes(f"const designCounts = {data};\n".encode("ascii"))


if __name__ == "__main__":
    main()
