#!/bin/bash
#SBATCH --job-name=mpi_lab
#SBATCH --ntasks-per-node=8
#SBATCH --time=00:40:00
#SBATCH --partition=batch
#SBATCH --output=slurm-%j.out

module load intel/icc18
module load intel/mpi4

for N in 200 400 800 1200 1600 2000; do
    if [ ! -f "data/matrix_a_$N.txt" ]; then
        echo "Генерация матрицы $N..."
        python3 generator.py $N
    fi

    for P in 1 2 4 8; do
        echo "========================================"
        echo "Запуск: Размер $N, Процессов $P"
        echo "========================================"
        
        srun -n $P ./main $N
    done
done
