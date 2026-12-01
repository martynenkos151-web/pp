#include <iostream>
#include <fstream>
#include <vector>
#include <chrono>
#include <string>
#include <filesystem> 
#include <print>

namespace fs = std::filesystem;

std::vector<std::vector<int>> readMatrix(const std::string& filename, int& n) {
    std::ifstream file(filename);
    if (!file.is_open()) {
        std::cerr << "Ошибка: не удалось открыть файл " << filename << std::endl;
        exit(1);
    }

    file >> n;
    std::vector<std::vector<int>> matrix(n, std::vector<int>(n));

    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            file >> matrix[i][j];
        }
    }
    file.close();
    return matrix;
}

void writeMatrix(const std::string& filename, const std::vector<std::vector<int>>& matrix, int n) {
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

int main(int argc, char* argv[]) 
{
    if (argc < 2) {
        std::cerr << "Использование: main.exe <размер_матрицы>" << std::endl;
        std::cerr << "Пример: main.exe 200" << std::endl;
        return 1;
    }

    int n = std::stoi(argv[1]);
    std::println("Размер матрицы: {}x{}", n, n);
    std::string fileA = "data/matrix_a_" + std::to_string(n) + ".txt";
    std::string fileB = "data/matrix_b_" + std::to_string(n) + ".txt";
    std::string fileResult = "results/result_" + std::to_string(n) + ".txt";

    fs::create_directories("results");

    std::println("Чтение матриц...");
    int nA = 0, nB = 0;
    auto A = readMatrix(fileA, nA);
    auto B = readMatrix(fileB, nB);

    if (nA != nB || nA != n) {
        std::cerr << "Ошибка: размеры матриц не совпадают!" << std::endl;
        return 1;
    }

    std::vector<std::vector<int>> C(n, std::vector<int>(n, 0));

    std::println("Начало умножения...");
    auto start = std::chrono::high_resolution_clock::now();

    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            int sum = 0;
            for (int k = 0; k < n; ++k) {
                sum += A[i][k] * B[k][j];
            }
            C[i][j] = sum;
        }
    }

    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double> elapsed = end - start;

    long long operations = 2LL * n * n * n;

    std::println("Время выполнения: {:.6f} секунд", elapsed.count());
    std::println("Количество операций: {}", operations);
    writeMatrix(fileResult, C, n);
    std::println("Результат записан в {}", fileResult);
    return 0;
}