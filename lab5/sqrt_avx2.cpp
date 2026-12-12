#include "sqrt_avx2.h"
#include <immintrin.h>
#include <math.h>

void sqrt_avx2(int N, float initialGuess,
               float values[], float output[])
{
    const __m256 vThreshold = _mm256_set1_ps(0.00001f);
    const __m256 vOne       = _mm256_set1_ps(1.0f);
    const __m256 vThree     = _mm256_set1_ps(3.0f);
    const __m256 vHalf      = _mm256_set1_ps(0.5f);
    const __m256 vSignMask  = _mm256_set1_ps(-0.0f);

    int i = 0;
    for (; i + 8 <= N; i += 8) {
        __m256 x     = _mm256_loadu_ps(&values[i]);
        __m256 guess = _mm256_set1_ps(initialGuess);

        __m256 g2   = _mm256_mul_ps(guess, guess);
        __m256 g2x  = _mm256_mul_ps(g2, x);
        __m256 diff = _mm256_sub_ps(g2x, vOne);
        __m256 pred = _mm256_andnot_ps(vSignMask, diff);
        __m256 active = _mm256_cmp_ps(pred, vThreshold, _CMP_GT_OQ);

        while (_mm256_movemask_ps(active) != 0) {
            __m256 g3     = _mm256_mul_ps(g2, guess);
            __m256 xg3    = _mm256_mul_ps(x, g3);
            __m256 threeG = _mm256_mul_ps(vThree, guess);
            __m256 num    = _mm256_sub_ps(threeG, xg3);
            __m256 newG   = _mm256_mul_ps(num, vHalf);

            guess = _mm256_blendv_ps(guess, newG, active);

            g2   = _mm256_mul_ps(guess, guess);
            g2x  = _mm256_mul_ps(g2, x);
            diff = _mm256_sub_ps(g2x, vOne);
            pred = _mm256_andnot_ps(vSignMask, diff);
            active = _mm256_cmp_ps(pred, vThreshold, _CMP_GT_OQ);
        }

        __m256 res = _mm256_mul_ps(x, guess);
        _mm256_storeu_ps(&output[i], res);
    }

    // Хвост
    for (; i < N; i++) {
        float x = values[i];
        float guess = initialGuess;
        float err = fabsf(guess * guess * x - 1.f);
        while (err > 0.00001f) {
            guess = (3.f * guess - x * guess * guess * guess) * 0.5f;
            err = fabsf(guess * guess * x - 1.f);
        }
        output[i] = x * guess;
    }
}