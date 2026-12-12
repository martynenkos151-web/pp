#!/usr/bin/env python3
"""
Читает results.json и выдаёт:
  - таблицу в консоль (markdown + plain)
  - results_table.md
  - results_table.csv
"""
import json, csv, sys

def load(path="results.json"):
    with open(path) as f:
        return json.load(f)

def fmt(v, w=10, d=2):
    return f"{v:>{w}.{d}f}"

def main():
    res = load()
    cols = [
        ("mode",                 "Mode",            8),
        ("TIME_SERIAL_MS",       "Serial (ms)",    12),
        ("TIME_ISPC_MS",         "ISPC (ms)",      12),
        ("TIME_TASK_MS",         "ISPC+Tasks(ms)", 14),
        ("TIME_AVX2_MS",         "AVX2 (ms)",      12),
        ("SPEEDUP_ISPC",         "SIMD x",          9),
        ("SPEEDUP_TASK",         "Total x",        10),
        ("SPEEDUP_MULTICORE",    "MultiCore x",    12),
        ("SPEEDUP_AVX2",         "AVX2 x",         10),
    ]

    # ----- Markdown -----
    lines = []
    lines.append("| " + " | ".join(c[1] for c in cols) + " |")
    lines.append("|" + "|".join(["---"]*len(cols)) + "|")
    for r in res:
        row = []
        for key, _, _ in cols:
            v = r.get(key, "")
            if isinstance(v, float):
                row.append(f"{v:.2f}")
            else:
                row.append(str(v))
        lines.append("| " + " | ".join(row) + " |")
    md = "\n".join(lines)
    print("\n=== Markdown ===")
    print(md)
    with open("results_table.md", "w") as f:
        f.write(md + "\n")

    # ----- Plain/CSV -----
    with open("results_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([c[1] for c in cols])
        for r in res:
            w.writerow([r.get(k, "") for k,_,_ in cols])
    print("\n[done] results_table.md, results_table.csv")

if __name__ == "__main__":
    main()