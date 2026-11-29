"""Recompute every number and counted claim printed in the paper.

    python reproduce.py               check everything (exit status 1 on any mismatch)
    python reproduce.py --show 67.1   show where printed text containing "67.1" comes from

Everything is read from paper_data.json. Each entry under "numbers" names the
text as printed, the raw value, and a reference or formula into the "data"
section that produces it. This script recomputes the raw value, formats it as
the paper does, and compares both with the entry. Each entry under "claims"
is re-derived by claims.py. Output goes to the console and to reproduce.log.
"""

from __future__ import annotations

import argparse
import ast
import json
import logging
import math
import operator
import re
import sys
from pathlib import Path
from typing import Any

import claims

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "paper_data.json"
LOG_FILE = ROOT / "reproduce.log"

# "designs:/crowd/per_term/Spring_2022/ensemble_sharpe" names a value inside
# paper_data.json["data"]["designs"], by an RFC 6901 JSON pointer.
REFERENCE = re.compile(r"\b([a-z][a-z0-9_]*):(/[^\s,()\]]*)")

_BINARY = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {"abs": abs, "min": min, "max": max, "sqrt": math.sqrt,
              "log": math.log, "exp": math.exp, "round": round, "sum": sum,
              "len": len}

log = logging.getLogger("reproduce")


class ReproductionError(Exception):
    """A reference or formula could not be evaluated."""


def resolve(data: dict[str, Any], section: str, pointer: str) -> Any:
    """Follow a JSON pointer inside one data section."""
    if section not in data:
        raise ReproductionError(f"no data section {section!r}")
    node: Any = data[section]
    walked = section + ":"
    for segment in pointer[1:].split("/"):
        segment = segment.replace("~1", "/").replace("~0", "~")
        walked += "/" + segment
        if isinstance(node, list):
            try:
                node = node[int(segment)]
            except (ValueError, IndexError) as exc:
                raise ReproductionError(f"{walked} is not a valid list index") from exc
        elif isinstance(node, dict) and segment in node:
            node = node[segment]
        else:
            raise ReproductionError(f"{walked} does not exist")
    return node


def evaluate(expression: str) -> Any:
    """Evaluate arithmetic with a whitelist of operations, never with eval()."""
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ReproductionError(f"cannot parse {expression!r}") from exc

    def visit(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            return _BINARY[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](visit(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in _FUNCTIONS and not node.keywords:
            return _FUNCTIONS[node.func.id](*[visit(a) for a in node.args])
        if isinstance(node, (ast.Tuple, ast.List)):
            return [visit(e) for e in node.elts]
        raise ReproductionError(f"{type(node).__name__} is not allowed in a formula")

    return visit(tree)


def render(value: Any, fmt: str | None) -> str:
    """Format a value as the paper prints it; a list fills one slot per element."""
    if fmt is None:
        return str(value)
    if isinstance(value, (list, tuple)):
        return fmt.format(*value)
    return fmt.format(value)


def recompute(entry: dict[str, Any], data: dict[str, Any]) -> tuple[Any, str]:
    """Return the raw value and the printed text for one entry under "numbers"."""
    source = entry["from"]
    single = REFERENCE.fullmatch(source.strip())
    if single:
        value = resolve(data, single.group(1), single.group(2))
    else:
        def substitute(match: re.Match[str]) -> str:
            found = resolve(data, match.group(1), match.group(2))
            if isinstance(found, bool) or not isinstance(found, (int, float)):
                raise ReproductionError(f"{match.group(0)} is not a number")
            return repr(found)
        value = evaluate(REFERENCE.sub(substitute, source))
    if "scale" in entry:
        factor = float(entry["scale"])
        value = [v * factor for v in value] if isinstance(value, list) else value * factor
    printed = render(value, entry.get("format"))
    for old, new in entry.get("replace", {}).items():
        printed = printed.replace(old, new)
    return value, printed


def check_numbers(paper: dict[str, Any]) -> list[str]:
    """Every printed number must be recomputed exactly, both raw and as printed."""
    failures = []
    for entry in paper["numbers"]:
        try:
            value, printed = recompute(entry, paper["data"])
        except (ReproductionError, TypeError, ValueError, ZeroDivisionError) as exc:
            failures.append(f"{entry['id']}: {exc}")
            continue
        if printed != entry["printed"]:
            failures.append(f"{entry['id']}: recomputed {printed!r}, "
                            f"the paper prints {entry['printed']!r}")
        elif value != entry["value"]:
            failures.append(f"{entry['id']}: raw value {value!r} differs from "
                            f"{entry['value']!r}")
    return failures


def check_claims(paper: dict[str, Any]) -> list[str]:
    """Every counted claim must be re-derived with the phrase the paper prints."""
    derived = {r["claim"]: r for r in claims.derive_all(paper["data"])}
    failures = []
    for entry in paper["claims"]:
        result = derived.get(entry["id"])
        if result is None:
            failures.append(f"{entry['id']}: claims.py has no such claim")
        elif result["phrase"] != entry["printed"]:
            failures.append(f"{entry['id']}: data give {result['fact']!r}, so the "
                            f"phrase would be {result['phrase']!r}, not "
                            f"{entry['printed']!r}")
    return failures


def show(paper: dict[str, Any], text: str) -> None:
    """Print every number or claim whose printed text contains the given text."""
    matches = [e for e in paper["numbers"] + paper["claims"] if text in e["printed"]]
    for entry in matches:
        log.info("%s", entry["id"])
        log.info("  printed:   %s", entry["printed"])
        log.info("  where:     %s", ", ".join(entry["where"]))
        if "from" in entry:
            log.info("  from:      %s", entry["from"])
            log.info("  raw value: %r", entry["value"])
        else:
            log.info("  derived:   claims.py, from data section %r: %s",
                     entry["data"], entry["fact"])
    if not matches:
        log.info("no printed number or claim contains %r", text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--show", metavar="TEXT",
                        help="trace every printed value that contains TEXT")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(LOG_FILE, mode="w",
                                                      encoding="utf-8")])
    paper = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if args.show:
        show(paper, args.show)
        return 0

    number_failures = check_numbers(paper)
    claim_failures = check_claims(paper)
    for failure in number_failures + claim_failures:
        log.error("MISMATCH %s", failure)
    numbers, found = len(paper["numbers"]), len(paper["claims"])
    log.info("%d of %d printed numbers reproduced", numbers - len(number_failures), numbers)
    log.info("%d of %d counted claims reproduced", found - len(claim_failures), found)
    log.info("%d literal numbers are declared, with the reason each is fixed",
             len(paper["literals"]))
    return 1 if number_failures or claim_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
