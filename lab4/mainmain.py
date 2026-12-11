import subprocess
import time
import os
import re
import csv
import numpy as np

SIZES = [200, 400, 800, 1200, 1600, 2000]

# Конфигурации блоков (block_x, block_y). Можно расширять.
BLOCK_CONFIGS = [
    (8, 8),
    (16, 16),
    (32, 8),
    (8, 32),
    (32, 32),
]

REPEATS = 3
EXE_PATH = "./main.exe"
DATA_DIR = "data"
RESULTS_DIR = "results"
OUTPUT_DIR = "run_results"


def run_cpp(n, bx, by):
    py_start = time.perf_counter()
    result = subprocess.run(
        [EXE_PATH, str(n), str(bx), str(by)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    py_elapsed = time.perf_counter() - py_start

    if result.returncode != 0:
        return None, None, None, result.stderr

    kernel_elapsed = None
    m = re.search(r"Время ядра:\s*([\d.eE+-]+)", result.stdout)
    if m:
        try:
            kernel_elapsed = float(m.group(1))
        except ValueError:
            kernel_elapsed = None

    grid_x = grid_y = None
    m = re.search(r"Сетка:\s*\((\d+),\s*(\d+)\)", result.stdout)
    if m:
        grid_x, grid_y = int(m.group(1)), int(m.group(2))

    return py_elapsed, kernel_elapsed, (grid_x, grid_y), result.stdout


def read_matrix_from_file(filename):
    with open(filename, "r") as f:
        n = int(f.readline().strip())
        matrix = np.zeros((n, n), dtype=np.int64)
        for i in range(n):
            row = f.readline().strip().split()
            matrix[i] = [int(x) for x in row]
    return matrix


def verify_result(n):
    file_a = f"{DATA_DIR}/matrix_a_{n}.txt"
    file_b = f"{DATA_DIR}/matrix_b_{n}.txt"
    file_c = f"{RESULTS_DIR}/result_{n}.txt"

    if not (os.path.exists(file_a) and os.path.exists(file_b) and os.path.exists(file_c)):
        return False, "файлы не найдены", {}

    A = read_matrix_from_file(file_a)
    B = read_matrix_from_file(file_b)
    C_cpp = read_matrix_from_file(file_c)

    C_numpy = A @ B
    diff = np.abs(C_cpp - C_numpy)
    max_abs_error = int(diff.max())
    mean_abs_error = float(diff.mean())

    denom = np.maximum(np.abs(C_numpy), 1)
    rel_error = diff / denom
    max_rel_error = float(rel_error.max())
    mean_rel_error = float(rel_error.mean())

    if np.array_equal(C_cpp, C_numpy):
        ok, message = True, "OK"
    else:
        ok, message = False, f"РАСХОЖДЕНИЕ (макс. абс.: {max_abs_error})"

    stats = {
        "max_abs_error": max_abs_error,
        "mean_abs_error": mean_abs_error,
        "max_rel_error": max_rel_error,
        "mean_rel_error": mean_rel_error,
    }
    return ok, message, stats


def format_seconds(seconds):
    if seconds is None:
        return "N/A"
    if seconds < 1.0:
        return f"{seconds * 1000:.3f} мс"
    return f"{seconds:.4f} сек"


def main():
    print("=" * 78)
    print("БЕНЧМАРК УМНОЖЕНИЯ МАТРИЦ НА CUDA")
    print("=" * 78)
    print(f"Размеры:           {SIZES}")
    print(f"Конфигурации блоков: {BLOCK_CONFIGS}")
    print(f"Повторов на комбинацию: {REPEATS}")
    print("=" * 78)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUTPUT_DIR, "timings_cuda.csv")

    with open(csv_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow([
            "Размер",
            "block_x", "block_y",
            "grid_x", "grid_y",
            "Запуск",
            "Время Python (сек)",
            "Время ядра (сек)",
            "Операций", "Проверка",
            "Макс. абс. погрешность", "Средняя абс. погрешность",
            "Макс. отн. погрешность", "Средняя отн. погрешность",
        ])

        for n in SIZES:
            print(f"\n=== Размер {n}x{n} ===")

            file_a = f"{DATA_DIR}/matrix_a_{n}.txt"
            file_b = f"{DATA_DIR}/matrix_b_{n}.txt"
            if not os.path.exists(file_a) or not os.path.exists(file_b):
                print(f"  Пропуск: нет файлов {file_a} или {file_b}")
                continue

            for (bx, by) in BLOCK_CONFIGS:
                print(f"  --- Блок {bx}x{by} ---")

                py_times = []
                kernel_times = []
                grid = (None, None)

                for i in range(REPEATS):
                    print(f"    Запуск {i+1}/{REPEATS}...", end=" ", flush=True)
                    py_elapsed, kernel_elapsed, g, stdout = run_cpp(n, bx, by)
                    if py_elapsed is None:
                        print("ОШИБКА")
                        print(stdout)
                        continue

                    py_times.append(py_elapsed)
                    if kernel_elapsed is not None:
                        kernel_times.append(kernel_elapsed)
                    if g and g[0] is not None:
                        grid = g

                    print(
                        f"Python: {format_seconds(py_elapsed)} | "
                        f"Ядро: {format_seconds(kernel_elapsed)}"
                    )

                    writer.writerow([
                        n,
                        bx, by,
                        grid[0] if grid[0] is not None else "",
                        grid[1] if grid[1] is not None else "",
                        i + 1,
                        f"{py_elapsed:.6f}",
                        f"{kernel_elapsed:.6f}" if kernel_elapsed is not None else "",
                        2 * n ** 3,
                        "", "", "", "",
                    ])

                if not py_times:
                    continue

                print("    Проверка точности...", end=" ", flush=True)
                ok, message, stats = verify_result(n)
                print(message)
                if stats:
                    print(f"      Макс. абс. погрешность:   {stats['max_abs_error']}")
                    print(f"      Средняя абс. погрешность: {stats['mean_abs_error']:.4e}")
                    print(f"      Макс. отн. погрешность:   {stats['max_rel_error']:.4e}")
                    print(f"      Средняя отн. погрешность: {stats['mean_rel_error']:.4e}")

                py_avg = np.mean(py_times)
                py_min = np.min(py_times)
                py_max = np.max(py_times)

                k_avg = np.mean(kernel_times) if kernel_times else None
                k_min = np.min(kernel_times) if kernel_times else None
                k_max = np.max(kernel_times) if kernel_times else None

                print(f"    Python: среднее {format_seconds(py_avg)} "
                      f"(мин {format_seconds(py_min)}, макс {format_seconds(py_max)})")
                if k_avg is not None:
                    print(f"    Ядро:   среднее {format_seconds(k_avg)} "
                          f"(мин {format_seconds(k_min)}, макс {format_seconds(k_max)})")

                writer.writerow([
                    n,
                    bx, by,
                    grid[0] if grid[0] is not None else "",
                    grid[1] if grid[1] is not None else "",
                    "СРЕДНЕЕ",
                    f"{py_avg:.6f}",
                    f"{k_avg:.6f}" if k_avg is not None else "",
                    2 * n ** 3,
                    message,
                    stats.get("max_abs_error", ""),
                    f"{stats.get('mean_abs_error', 0):.6e}",
                    f"{stats.get('max_rel_error', 0):.6e}",
                    f"{stats.get('mean_rel_error', 0):.6e}",
                ])

    print("\n" + "=" * 78)
    print(f"Готово! Результаты сохранены в {csv_path}")
    print("=" * 78)


if __name__ == "__main__":
    main()