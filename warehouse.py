"""Build the demo warehouse, run SQL and export a portable analytical report."""
import argparse
import csv
import json
import statistics
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
QUERIES = ("rollup", "cube", "grouping_sets", "rank", "ntile", "grouping_sets_union")


def connect(database=":memory:"):
    db = duckdb.connect(str(database))
    db.execute("SET threads=1")
    db.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
    return db


def query(db, name):
    if name not in QUERIES:
        raise ValueError("Unknown query")
    cur = db.execute((ROOT / "sql" / (name + ".sql")).read_text(encoding="utf-8"))
    columns = [c[0] for c in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def benchmark(db, repetitions=9):
    """Warm both queries and alternate their execution order; include result fetch."""
    names = ("grouping_sets", "grouping_sets_union")
    if query(db, names[0]) != query(db, names[1]):
        raise ValueError("Compared queries produce different results")
    timings = {name: [] for name in names}
    for i in range(repetitions):
        for name in (names if i % 2 == 0 else names[::-1]):
            start = time.perf_counter()
            query(db, name)
            timings[name].append((time.perf_counter() - start) * 1000)
    return {name: {"median_ms": round(statistics.median(v), 3),
                   "min_ms": round(min(v), 3), "max_ms": round(max(v), 3),
                   "samples": len(v)} for name, v in timings.items()}


def export(db, output):
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in QUERIES:
        rows = query(db, name)
        results[name] = rows
        with (output / (name + ".csv")).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    # A compact leaf-level cube is sufficient for additive measures in the browser.
    timings = benchmark(db)
    data = {"benchmark": timings, "dataset": "Synthetic demonstration data", "currency": "GBP",
            "engine": duckdb.__version__, "leaf": [r for r in results["cube"] if r["grouping_id"] == 0],
            "rollup": results["rollup"], "grouping_sets": results["grouping_sets"],
            "rank": results["rank"], "ntile": results["ntile"]}
    (output / "analytics.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    template = (ROOT / "web/report.html").read_text(encoding="utf-8")
    (output / "report.html").write_text(template.replace("__DATA__", json.dumps(data).replace("<", "\\u003c")), encoding="utf-8")
    (output / "benchmark.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"grand_total": [r for r in results["rollup"] if r["grouping_id"] == 7][0],
                      "cube_rows": len(results["cube"]), "leaf_rows": len(data["leaf"]),
                      "benchmark": timings, "sample_rank": results["rank"][:4]}))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--database", type=Path, help="New DuckDB database file (optional)")
    args = parser.parse_args()
    if args.database and args.database.exists():
        parser.error("Database already exists; choose a new path")
    with connect(args.database or ":memory:") as db:
        export(db, args.output)
