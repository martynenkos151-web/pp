CXX = g++
CXXFLAGS = -O3 -mavx2 -mfma -ffast-math -std=c++11 -I.
ISPC = C:\Program Files\ispc-v1.32.0-windows\bin\ispc.exe
ISPCFLAGS = -O3 --target=avx2-i32x8 --arch=x86-64

TARGET = sqrt.exe
OBJS = main.o sqrtSerial.o sqrt_ispc.obj sqrt_avx2.o

all: $(TARGET)

# Явная цель: сгенерировать и .obj, и .h за один вызов ispc
sqrt_ispc.obj sqrt_ispc.h: sqrt_ispc.ispc
	$(ISPC) $(ISPCFLAGS) -h sqrt_ispc.h -o sqrt_ispc.obj sqrt_ispc.ispc

main.o: main.cpp sqrt_ispc.h sqrt_avx2.h
	$(CXX) $(CXXFLAGS) -c main.cpp -o main.o

sqrtSerial.o: sqrtSerial.cpp
	$(CXX) $(CXXFLAGS) -c sqrtSerial.cpp -o sqrtSerial.o

sqrt_avx2.o: sqrt_avx2.cpp sqrt_avx2.h
	$(CXX) $(CXXFLAGS) -c sqrt_avx2.cpp -o sqrt_avx2.o

$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) $(OBJS) -o $(TARGET) -pthread

clean:
	-del /Q *.o *.obj $(TARGET) sqrt_ispc.h 2>NUL

.PHONY: all clean