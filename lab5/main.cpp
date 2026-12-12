#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <algorithm>
#include <math.h>
#include <thread>
#include <vector>

#include "CycleTimer.h"
#include "sqrt_ispc.h"
#include "sqrt_avx2.h"

extern void sqrtSerial(int N, float startGuess, float* values, float* output);

// ------------------------------------------------------------------
// Многопоточная обёртка над векторизованной ISPC-функцией.
// Делит массив на numThreads чанков и в каждом вызывает ispc::sqrt_ispc.
// ------------------------------------------------------------------
static void sqrt_ispc_threads(int N,
                              float initialGuess,
                              float values[],
                              float output[],
                              int numThreads)
{
    if (numThreads < 1) numThreads = 1;
    if (numThreads > N) numThreads = N;

    std::vector<std::thread> threads;
    threads.reserve(numThreads);

    int chunk = (N + numThreads - 1) / numThreads; // округление вверх

    for (int t = 0; t < numThreads; ++t) {
        int start = t * chunk;
        int end   = std::min(N, start + chunk);
        if (start >= end) break;

        threads.emplace_back([=]() {
            ispc::sqrt_ispc(end - start, initialGuess,
                            values + start, output + start);
        });
    }

    for (auto& th : threads) th.join();
}

// ------------------------------------------------------------------
// Проверка результата
// ------------------------------------------------------------------
static void verifyResult(int N, float* result, float* gold) {
    for (int i = 0; i < N; i++) {
        if (fabs(result[i] - gold[i]) > 1e-4) {
            printf("Error: [%d] Got %f expected %f\n",
                   i, result[i], gold[i]);
            return;
        }
    }
}

// ------------------------------------------------------------------
// Заполнение массива в зависимости от режима
//   random  — случайные числа в (0, 3)
//   best    — все 2.999f (максимум итераций, идеальная балансировка)
//   worst   — чередование 1.0f и 2.999f (максимальный SIMD divergence)
// ------------------------------------------------------------------
static void fillValues(int N, float* values, const char* mode) {
    if (strcmp(mode, "best") == 0) {
        for (int i = 0; i < N; i++) values[i] = 2.999f;
    } else if (strcmp(mode, "worst") == 0) {
        for (int i = 0; i < N; i++)
            values[i] = (i % 2 == 0) ? 1.0f : 2.999f;
    } else { // random
        for (int i = 0; i < N; i++)
            values[i] = 0.001f + 2.998f * static_cast<float>(rand()) / RAND_MAX;
    }
}

// ------------------------------------------------------------------
int main(int argc, char** argv) {
    const unsigned int N = 20 * 1000 * 1000;
    const float initialGuess = 1.0f;

    const char* mode = (argc > 1) ? argv[1] : "random";

    int numThreads = (int)std::thread::hardware_concurrency();
    if (numThreads < 1) numThreads = 4;

    float* values = new float[N];
    float* output = new float[N];
    float* gold   = new float[N];

    fillValues(N, values, mode);

    for (unsigned int i = 0; i < N; i++)
        gold[i] = sqrt(values[i]);

    // ---------- Serial ----------
    double minSerial = 1e30;
    for (int i = 0; i < 3; ++i) {
        double t0 = CycleTimer::currentSeconds();
        sqrtSerial(N, initialGuess, values, output);
        double t1 = CycleTimer::currentSeconds();
        minSerial = std::min(minSerial, t1 - t0);
    }
    verifyResult(N, output, gold);

    // ---------- ISPC (SIMD, один поток) ----------
    double minISPC = 1e30;
    for (int i = 0; i < 3; ++i) {
        double t0 = CycleTimer::currentSeconds();
        ispc::sqrt_ispc(N, initialGuess, values, output);
        double t1 = CycleTimer::currentSeconds();
        minISPC = std::min(minISPC, t1 - t0);
    }
    verifyResult(N, output, gold);

    // ---------- ISPC + std::thread (SIMD + multicore) ----------
    for (unsigned int i = 0; i < N; ++i) output[i] = 0;
    double minTaskISPC = 1e30;
    for (int i = 0; i < 3; ++i) {
        double t0 = CycleTimer::currentSeconds();
        sqrt_ispc_threads(N, initialGuess, values, output, numThreads);
        double t1 = CycleTimer::currentSeconds();
        minTaskISPC = std::min(minTaskISPC, t1 - t0);
    }
    verifyResult(N, output, gold);

    // ---------- AVX2 (ручная реализация) ----------
    for (unsigned int i = 0; i < N; ++i) output[i] = 0;
    double minAVX2 = 1e30;
    for (int i = 0; i < 3; ++i) {
        double t0 = CycleTimer::currentSeconds();
        sqrt_avx2(N, initialGuess, values, output);
        double t1 = CycleTimer::currentSeconds();
        minAVX2 = std::min(minAVX2, t1 - t0);
    }
    verifyResult(N, output, gold);

    // ---------- Вывод (парсится Python-скриптом) ----------
    printf("NUM_THREADS %d\n", numThreads);
    printf("MODE %s\n", mode);
    printf("TIME_SERIAL_MS %.4f\n",  minSerial   * 1000);
    printf("TIME_ISPC_MS %.4f\n",    minISPC     * 1000);
    printf("TIME_TASK_MS %.4f\n",    minTaskISPC * 1000);
    printf("TIME_AVX2_MS %.4f\n",    minAVX2     * 1000);
    printf("SPEEDUP_ISPC %.4f\n",    minSerial / minISPC);
    printf("SPEEDUP_TASK %.4f\n",    minSerial / minTaskISPC);
    printf("SPEEDUP_AVX2 %.4f\n",    minSerial / minAVX2);
    printf("SPEEDUP_MULTICORE %.4f\n", minISPC / minTaskISPC);

    delete [] values;
    delete [] output;
    delete [] gold;
    return 0;
}