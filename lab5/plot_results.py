#!/usr/bin/env python3
"""
Строит 3 графика по results.json:
  1) Времена выполнения (bar, log-scale)
  2) Ускорения относительно serial (bar)
  3) SIMD vs MultiCore разложение ускорения (grouped bar)
Сохраняет PNG в plot_*.png
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def load(path="results.json"):
    with open(path) as f:
        return json.load(f)

def main():
    res = load()
    modes = [r["mode"] for r in res]

    serial = np.array([r.get("TIME_SERIAL_MS", 0) for r in res])
    ispc   = np.array([r.get("TIME_ISPC_MS",   0) for r in res])
    task   = np.array([r.get("TIME_TASK_MS",   0) for r in res])
    avx2   = np.array([r.get("TIME_AVX2_MS",   0) for r in res])

    x = np.arange(len(modes))
    w = 0.2

    # -------- График 1: времена --------
    fig, ax = plt.subplots(figsize=(9,5))
    ax.bar(x - 1.5*w, serial, w, label="Serial")
    ax.bar(x - 0.5*w, ispc,   w, label="ISPC")
    ax.bar(x + 0.5*w, task,   w, label="ISPC+Tasks")
    ax.bar(x + 1.5*w, avx2,   w, label="AVX2")
    ax.set_xticks(x); ax.set_xticklabels(modes)
    ax.set_ylabel("Время, мс (лог. шкала)")
    ax.set_yscale("log")
    ax.set_title("Время выполнения по режимам")
    ax.legend(); ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("plot_times.png", dpi=140)
    plt.close(fig)

    # -------- График 2: ускорения относительно serial --------
    sp_ispc = np.array([r.get("SPEEDUP_ISPC", 0) for r in res])
    sp_task = np.array([r.get("SPEEDUP_TASK", 0) for r in res])
    sp_avx2 = np.array([r.get("SPEEDUP_AVX2", 0) for r in res])

    fig, ax = plt.subplots(figsize=(9,5))
    ax.bar(x - w, sp_ispc, w, label="ISPC (SIMD)")
    ax.bar(x,     sp_task, w, label="ISPC+Tasks (общее)")
    ax.bar(x + w, sp_avx2, w, label="AVX2 (ручной)")
    ax.set_xticks(x); ax.set_xticklabels(modes)
    ax.set_ylabel("Ускорение (x раз)")
    ax.axhline(1.0, color="gray", linestyle="--", linewidth=0.8)
    ax.set_title("Ускорение относительно serial")
    ax.legend(); ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("plot_speedup.png", dpi=140)
    plt.close(fig)

    # -------- График 3: разложение ускорения --------
    sp_core = np.array([r.get("SPEEDUP_MULTICORE", 0) for r in res])
    fig, ax = plt.subplots(figsize=(9,5))
    ax.bar(x - w/2, sp_ispc, w, label="SIMD (serial → ispc)")
    ax.bar(x + w/2, sp_core, w, label="Multi-core (ispc → task)")
    ax.set_xticks(x); ax.set_xticklabels(modes)
    ax.set_ylabel("Ускорение (x раз)")
    ax.axhline(1.0, color="gray", linestyle="--", linewidth=0.8)
    ax.set_title("Разложение ускорения: SIMD vs Multi-core")
    ax.legend(); ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("plot_breakdown.png", dpi=140)
    plt.close(fig)

    print("[done] plot_times.png, plot_speedup.png, plot_breakdown.png")

if __name__ == "__main__":
    main()