#!/usr/bin/env python3
# plot_graphs.py
import csv
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CPU_CSV = "timings.csv"               # OpenMP-результаты
GPU_CSV = "results_cuda_size.csv"     # CUDA-результаты (N, tile_size, time_ms)
OUT_DIR = "plots"

# Для линии CPU берём фиксированное число потоков (как в примере — 8)
CPU_THREADS = 8
# Для линии GPU берём фиксированный tile_size
GPU_TILE = 32
# Размер для bar-plot «влияние tile_size»
BAR_N = 2000


def read_cpu_avg(path, threads=8):
    """Возвращает {n: cpp_sec_avg} по строкам 'СРЕДНЕЕ' для заданного числа потоков."""
    result = {}
    if not os.path.exists(path):
        return result
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("Запуск", "").strip() != "СРЕДНЕЕ":
                continue
            try:
                if int(row["Потоки"]) != threads:
                    continue
                n = int(row["Размер"])
                sec = float(row["Время C++ (сек)"].replace(",", "."))
            except (ValueError, KeyError):
                continue
            result[n] = sec
    return result


def read_gpu(path):
    """Возвращает список (n, tile, ms)."""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                rows.append((int(r["N"]), int(r["tile_size"]), float(r["time_ms"])))
            except (ValueError, KeyError):
                continue
    return rows


def plot_line(cpu, gpu, out_png):
    gpu_sorted = sorted([(n, ms) for n, t, ms in gpu if t == GPU_TILE])
    if not cpu and not gpu_sorted:
        print("Нет данных для line-plot")
        return

    cpu_sorted = sorted(cpu.items())

    plt.figure(figsize=(10, 5.5))
    if cpu_sorted:
        xs = [n for n, _ in cpu_sorted]
        ys = [s * 1000.0 for _, s in cpu_sorted]  # сек -> мс
        plt.plot(xs, ys, "o-", color="red", label=f"OpenMP ({CPU_THREADS} потоков CPU)")
    if gpu_sorted:
        xs = [n for n, _ in gpu_sorted]
        ys = [ms for _, ms in gpu_sorted]
        plt.plot(xs, ys, "o-", color="green", label=f"CUDA (TILE={GPU_TILE})")

    plt.xlabel("Размер матрицы (N)")
    plt.ylabel("Время, мс")
    plt.title("Сравнение времени: CPU (OpenMP) vs GPU (CUDA)")
    plt.legend()
    plt.grid(True, alpha=0.4)
    plt.tight_layout()
    plt.savefig(out_png, dpi=140)
    plt.close()
    print(f"Сохранено: {out_png}")


def plot_bar(gpu, out_png, n=2000):
    # агрегируем: {tile: ms} для выбранного N
    by_tile = {}
    for nn, tile, ms in gpu:
        if nn != n:
            continue
        by_tile.setdefault(tile, []).append(ms)

    if not by_tile:
        # fallback — берём максимальный N, который есть
        all_n = sorted({nn for nn, _, _ in gpu})
        if not all_n:
            print("Нет данных для bar-plot")
            return
        n = all_n[-1]
        for nn, tile, ms in gpu:
            if nn == n:
                by_tile.setdefault(tile, []).append(ms)

    tiles = sorted(by_tile)
    values = [sum(by_tile[t]) / len(by_tile[t]) for t in tiles]

    plt.figure(figsize=(9, 5.5))
    plt.bar([str(t) for t in tiles], values, color="#7ec8e3")
    plt.xlabel("Размер плитки (TILE_SIZE)")
    plt.ylabel(f"Время для N={n}, мс")
    plt.title("Влияние размера блока на производительность CUDA")
    plt.grid(True, axis="y", alpha=0.4)
    plt.tight_layout()
    plt.savefig(out_png, dpi=140)
    plt.close()
    print(f"Сохранено: {out_png}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cpu = read_cpu_avg(CPU_CSV, threads=CPU_THREADS)
    gpu = read_gpu(GPU_CSV)

    plot_line(cpu, gpu, os.path.join(OUT_DIR, "cpu_vs_gpu.png"))
    plot_bar(gpu, os.path.join(OUT_DIR, "tile_size_impact.png"), n=BAR_N)


if __name__ == "__main__":
    main()
    