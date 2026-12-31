"""Score live retrieval on the published Turkish questions without training on them."""
import argparse
import json
from pathlib import Path

from planfirst.plans import match

ROOT = Path(__file__).resolve().parents[1]


def score(rows, key):
    first = sum(r["expected"] in r[key][:1] for r in rows)
    top3 = sum(r["expected"] in r[key] for r in rows)
    empty = sum(not r[key] for r in rows)
    return first, top3, empty


def evaluate(verbose=False):
    cases = json.loads((ROOT / "benchmarks/search-tr.json").read_text("utf-8"))
    for case in cases:
        case["live"] = [g["id"] for g in match(case["query"], 3)]
    for key in ("release_040", "release_050", "live"):
        first, top3, empty = score(cases, key)
        print(f"{key} · n={len(cases)} first={first} top3={top3} empty={empty}")
    changes = sum(r["live"] != r["release_050"] for r in cases)
    print(f"Rankings changed since 0.5.0 · {changes}")
    if verbose:
        for row in cases:
            if row["expected"] not in row["live"][:1]:
                print(f"{row['query']} · expected={row['expected']} · got={row['live']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true", help="Show missed first results")
    evaluate(parser.parse_args().verbose)
