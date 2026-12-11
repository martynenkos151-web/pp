#include <iostream>
#include <fstream>
#include <vector>
#include <chrono>
#include <string>
#include <filesystem>
#include <cuda_runtime.h>

namespace fs = std::filesystem;

#define CUDA_CHECK(call)                                                     \
    do {                                                                     \
        cudaError_t err = (call);                                            \
        if (err != cudaSuccess) {                                            \
            std::cerr << "CUDA error: " << cudaGetErrorString(err)           \
                      << " at " << __FILE__ << ":" << __LINE__ << std::endl; \
            exit(1);                                                         \
        }                                                                    \
    } while (0)

std::vector<std::vector<int>> readMatrix(const std::string& filename, int& n) {
    std::ifstream file(filename);
    if (!file.is_open()) {
        std::cerr << "Ошибка: не удалось открыть файл " << filename << std::endl;
        exit(1);
    }

    file >> n;
    std::vector<std::vector<int>> matrix(n, std::vector<int>(n));
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            file >> matrix[i][j];

    file.close();
    return matrix;
}

void writeMatrix(const std::string& filename,
                 const std::vector<std::vector<int>>& matrix, int n) {
    std::ofstream file(filename);
    file << n << "\n";
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            file << matrix[i][j];
            if (j < n - 1) file << " ";
        }
        file << "\n";
    }
    file.close();
}

// ---------------------------------------------------------------------------
// CUDA-ядро: классическое (наивное) умножение матриц, одна нить = один C[i][j]
// ---------------------------------------------------------------------------
__global__ void matMulKernel(const int* __restrict__ A,
                             const int* __restrict__ B,
                             int* __restrict__ C,
                             int n) {
    int j = blockIdx.x * blockDim.x + threadIdx.x;
    int i = blockIdx.y * blockDim.y + threadIdx.y;

    if (i < n && j < n) {
        int sum = 0;
        for (int k = 0; k < n; ++k) {
            sum += A[i * n + k] * B[k * n + j];
        }
        C[i * n + j] = sum;
    }
}

int main(int argc, char* argv[]) {
    // Использование: main.exe <размер_матрицы> <block_x> [block_y]
    if (argc < 3) {
        std::cerr << "Использование: main.exe <размер_матрицы> <block_x> [block_y]"
                  << std::endl;
        std::cerr << "Пример: main.exe 800 16 16" << std::endl;
        return 1;
    }

    int n      = std::stoi(argv[1]);
    int blockX = std::stoi(argv[2]);
    int blockY = (argc >= 4) ? std::stoi(argv[3]) : blockX;

    std::cout << "Размер матрицы: " << n << "x" << n << std::endl;
    std::cout << "Конфигурация блока: " << blockX << "x" << blockY << std::endl;

    std::string fileA      = "data/matrix_a_" + std::to_string(n) + ".txt";
    std::string fileB      = "data/matrix_b_" + std::to_string(n) + ".txt";
    std::string fileResult = "results/result_" + std::to_string(n) + ".txt";

    fs::create_directories("results");

    std::cout << "Чтение матриц..." << std::endl;
    int nA = 0, nB = 0;
    auto A = readMatrix(fileA, nA);
    auto B = readMatrix(fileB, nB);

    if (nA != nB || nA != n) {
        std::cerr << "Ошибка: размеры матриц не совпадают!" << std::endl;
        return 1;
    }

    // "Плоские" копии для передачи на GPU
    std::vector<int> hA(n * n), hB(n * n), hC(n * n, 0);
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j) {
            hA[i * n + j] = A[i][j];
            hB[i * n + j] = B[i][j];
        }

    int *dA = nullptr, *dB = nullptr, *dC = nullptr;
    CUDA_CHECK(cudaMalloc(&dA, sizeof(int) * n * n));
    CUDA_CHECK(cudaMalloc(&dB, sizeof(int) * n * n));
    CUDA_CHECK(cudaMalloc(&dC, sizeof(int) * n * n));

    CUDA_CHECK(cudaMemcpy(dA, hA.data(), sizeof(int) * n * n, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(dB, hB.data(), sizeof(int) * n * n, cudaMemcpyHostToDevice));

    dim3 block(blockX, blockY);
    dim3 grid((n + block.x - 1) / block.x, (n + block.y - 1) / block.y);

    std::cout << "Сетка: (" << grid.x << ", " << grid.y << "), "
              << "блок: (" << block.x << ", " << block.y << ")" << std::endl;

    // --- «Горячий» запуск ядра с замером через CUDA events ---
    cudaEvent_t start, stop;
    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));

    CUDA_CHECK(cudaEventRecord(start));
    matMulKernel<<<grid, block>>>(dA, dB, dC, n);
    CUDA_CHECK(cudaGetLastError());
    CUDA_CHECK(cudaEventRecord(stop));
    CUDA_CHECK(cudaEventSynchronize(stop));

    float kernel_ms = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&kernel_ms, start, stop));
    double kernel_elapsed = kernel_ms / 1000.0;

    CUDA_CHECK(cudaMemcpy(hC.data(), dC, sizeof(int) * n * n, cudaMemcpyDeviceToHost));

    std::cout << "Время ядра: " << kernel_elapsed << " секунд" << std::endl;

    long long operations = 2LL * n * n * n;
    std::cout << "Количество операций: " << operations << std::endl;

    // Перекладываем обратно в vector<vector<int>> для writeMatrix
    std::vector<std::vector<int>> C(n, std::vector<int>(n, 0));
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            C[i][j] = hC[i * n + j];

    writeMatrix(fileResult, C, n);
    std::cout << "Результат записан в " << fileResult << std::endl;

    CUDA_CHECK(cudaFree(dA));
    CUDA_CHECK(cudaFree(dB));
    CUDA_CHECK(cudaFree(dC));
    CUDA_CHECK(cudaEventDestroy(start));
    CUDA_CHECK(cudaEventDestroy(stop));

    return 0;
}