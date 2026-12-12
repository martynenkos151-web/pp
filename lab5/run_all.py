#!/usr/bin/env python3
"""
Запускает сборку и прогоны sqrt для режимов random / best / worst.
Кроссплатформенная версия: ищет make / mingw32-make / gmake / nmake / msbuild.
Сохраняет результаты в results.json.
"""
import subprocess, json, sys, os, re, shutil, platform

MODES = ["random", "best", "worst"]

def find_make():
    # 1) Явно заданная переменная окружения
    env_make = os.environ.get("MAKE")
    if env_make and shutil.which(env_make):
        return env_make
    # 2) Стандартные имена (порядок важен: на Windows сначала mingw32-make)
    if platform.system() == "Windows":
        candidates = ["mingw32-make", "make", "gmake", "nmake", "msbuild"]
    else:
        candidates = ["make", "gmake", "mingw32-make"]
    for c in candidates:
        path = shutil.which(c)
        if path:
            return path
    return None

def binary_name():
    if platform.system() == "Windows":
        return os.path.join(".", "sqrt.exe")
    return "./sqrt"

def build():
    make = find_make()
    if not make:
        print("[error] не найден make (mingw32-make / make / nmake).")
        print("        Установите MinGW-w64 + mingw32-make и добавьте bin в PATH,")
        print("        либо задайте переменную окружения MAKE.")
        sys.exit(1)

    print(f"[build] {make} clean ...")
    r = subprocess.run([make, "clean"], capture_output=True, text=True)
    # clean может вернуть non-zero, если файлов не было — это не страшно
    if r.returncode != 0:
        print("[build] make clean вернул non-zero (это нормально, если нечего чистить)")
        if r.stdout.strip(): print(r.stdout)
        if r.stderr.strip(): print(r.stderr)

    print(f"[build] {make} ...")
    r = subprocess.run([make], capture_output=True, text=True)
    if r.returncode != 0:
        print("[build] make failed:")
        print("--- stdout ---"); print(r.stdout)
        print("--- stderr ---"); print(r.stderr)
        sys.exit(1)
    if r.stdout.strip():
        print(r.stdout)

def run_mode(mode):
    print(f"[run] mode={mode}")
    exe = binary_name()
    try:
        out = subprocess.run([exe, mode], capture_output=True, text=True, check=True)
    except FileNotFoundError:
        print(f"[error] не найден исполняемый файл: {exe}")
        print("        Убедитесь, что сборка прошла успешно (sqrt.exe рядом с run_all.py).")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"[error] {exe} {mode} завершился с кодом {e.returncode}")
        print("--- stdout ---"); print(e.stdout)
        print("--- stderr ---"); print(e.stderr)
        sys.exit(1)

    txt = out.stdout
    data = {"mode": mode}
    for line in txt.splitlines():
        m = re.match(r"^(\w+)\s+([\d.]+)$", line.strip())
        if m:
            data[m.group(1)] = float(m.group(2))

    needed = ["TIME_SERIAL_MS","TIME_ISPC_MS","TIME_TASK_MS",
              "TIME_AVX2_MS","SPEEDUP_ISPC","SPEEDUP_TASK",
              "SPEEDUP_AVX2","SPEEDUP_MULTICORE"]
    missing = [k for k in needed if k not in data]
    if missing:
        print(f"[warn] в выводе mode={mode} не хватает: {missing}")
        print(txt)
    return data

def main():
    build()
    results = [run_mode(m) for m in MODES]

    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\n[done] results.json сохранён")

    print("\n=== Сводка ===")
    hdr = f"{'mode':<8}{'serial':>10}{'ispc':>10}{'task':>10}{'avx2':>10}" \
          f"{'x ispc':>9}{'x task':>9}{'x avx2':>9}{'x core':>9}"
    print(hdr); print("-" * len(hdr))
    for r in results:
        print(f"{r['mode']:<8}"
              f"{r.get('TIME_SERIAL_MS',0):>10.2f}"
              f"{r.get('TIME_ISPC_MS',0):>10.2f}"
              f"{r.get('TIME_TASK_MS',0):>10.2f}"
              f"{r.get('TIME_AVX2_MS',0):>10.2f}"
              f"{r.get('SPEEDUP_ISPC',0):>9.2f}"
              f"{r.get('SPEEDUP_TASK',0):>9.2f}"
              f"{r.get('SPEEDUP_AVX2',0):>9.2f}"
              f"{r.get('SPEEDUP_MULTICORE',0):>9.2f}")

if __name__ == "__main__":
    main()