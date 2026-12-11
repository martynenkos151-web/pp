#!/usr/bin/env python3
# make_table.py
import csv
import os
import statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CUDA_CSV = "run_results/timings_cuda.csv"   # из mainmain.py
OPENMP_CSV = "timings.csv"                  # OpenMP-результаты (для ускорения)
OUT_DIR = "reports"

# Какое число потоков OpenMP использовать как эталон для ускорения
OPENMP_THREADS = 8


def read_openmp_avg(path, threads=8):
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
                result[n] = float(row["Время C++ (сек)"].replace(",", "."))
            except (ValueError, KeyError):
                continue
    return result


def read_cuda(path):
    """Возвращает {n: {tile: {'times': [...], 'grid': (gx,gy)}}} по строкам, где Запуск — число."""
    data = {}
    if not os.path.exists(path):
        return data
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                run = row["Запуск"].strip()
                if run == "СРЕДНЕЕ" or run == "":
                    continue
                int(run)  # валидация
                n = int(row["Размер"])
                bx = int(row["block_x"])
                by = int(row["block_y"])
                sec = float(row["Время ядра (сек)"].replace(",", "."))
            except (ValueError, KeyError):
                continue
            key = (bx, by)
            data.setdefault(n, {}).setdefault(key, {"times": [], "grid": None})
            data[n][key]["times"].append(sec)
            try:
                gx = int(row["grid_x"])
                gy = int(row["grid_y"])
                data[n][key]["grid"] = (gx, gy)
            except (ValueError, KeyError):
                pass
    return data


def build_rows(cuda_data, openmp_avg):
    """
    Возвращает список строк в формате:
    N, tile_x, tile_y, grid_x, grid_y, repeats,
    time_ms_avg, time_ms_min, time_ms_max,
    gflops, openmp_ms, speedup
    """
    rows = []
    for n in sorted(cuda_data):
        for (bx, by) in sorted(cuda_data[n]):
            info = cuda_data[n][(bx, by)]
            times = info["times"]
            if not times:
                continue
            avg_sec = statistics.mean(times)
            min_sec = min(times)
            max_sec = max(times)

            avg_ms = avg_sec * 1000.0
            min_ms = min_sec * 1000.0
            max_ms = max_sec * 1000.0

            gflops = (2.0 * n ** 3) / avg_sec / 1e9 if avg_sec > 0 else 0.0
            gx, gy = info["grid"] if info["grid"] else ("", "")

            omp_sec = openmp_avg.get(n)
            omp_ms = omp_sec * 1000.0 if omp_sec else None
            speedup = (omp_sec / avg_sec) if (omp_sec and avg_sec > 0) else None

            rows.append({
                "N": n,
                "tile_x": bx,
                "tile_y": by,
                "tile_size": bx,   # совместимость с форматом "N,tile_size,time_ms"
                "grid_x": gx,
                "grid_y": gy,
                "repeats": len(times),
                "time_ms_avg": round(avg_ms, 4),
                "time_ms_min": round(min_ms, 4),
                "time_ms_max": round(max_ms, 4),
                "gflops": round(gflops, 4),
                "openmp_ms": round(omp_ms, 4) if omp_ms else "",
                "speedup": round(speedup, 3) if speedup else "",
            })
    return rows


def write_csv(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = [
        "N", "tile_size", "time_ms_avg", "time_ms_min", "time_ms_max",
        "gflops", "openmp_ms", "speedup",
        "tile_x", "tile_y", "grid_x", "grid_y", "repeats",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})
    print(f"Сохранено: {path}")


def write_md(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = (
        "| N | tile_size | time_ms (avg) | time_ms (min) | time_ms (max) "
        "| GFLOPS | OpenMP, ms | Ускорение |\n"
        "|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    )
    lines = [header]
    for r in rows:
        lines.append(
            f"| {r['N']} | {r['tile_size']} | {r['time_ms_avg']} "
            f"| {r['time_ms_min']} | {r['time_ms_max']} "
            f"| {r['gflops']} | {r['openmp_ms']} | {r['speedup']} |\n"
        )
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"Сохранено: {path}")


def write_png(rows, path):
    if not rows:
        print("Нет строк для PNG-таблицы")
        return
    columns = ["N", "tile_size", "time_ms_avg", "gflops", "openmp_ms", "speedup"]
    cell_text = [[str(r[c]) for c in columns] for r in rows]

    fig, ax = plt.subplots(figsize=(8.5, 0.4 * len(rows) + 1.2))
    ax.axis("off")
    table = ax.table(cellText=cell_text, colLabels=columns, loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.4)
    for j in range(len(columns)):
        table[(0, j)].set_facecolor("#dbeafe")
        table[(0, j)].set_text_props(weight="bold")
    plt.tight_layout()
    plt.savefig(path, dpi=140)
    plt.close()
    print(f"Сохранено: {path}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    openmp_avg = read_openmp_avg(OPENMP_CSV, threads=OPENMP_THREADS)
    cuda_data = read_cuda(CUDA_CSV)

    if not cuda_data:
        print(f"Нет данных в {CUDA_CSV}. Сначала запустите mainmain.py")
        return

    rows = build_rows(cuda_data, openmp_avg)
    write_csv(rows, os.path.join(OUT_DIR, "cuda_summary.csv"))
    write_md(rows,  os.path.join(OUT_DIR, "cuda_summary.md"))
    write_png(rows, os.path.join(OUT_DIR, "cuda_summary.png"))


if __name__ == "__main__":
    main()