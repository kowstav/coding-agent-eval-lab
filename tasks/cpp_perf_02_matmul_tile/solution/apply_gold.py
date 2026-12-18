import pathlib, sys
GOLD = r'''#pragma once
#include <algorithm>
#include <cstddef>

inline void matmul(const double* __restrict__ A, const double* __restrict__ B, double* __restrict__ C, size_t n) {
    std::fill(C, C + n * n, 0.0);
    constexpr size_t BS = 48;
    for (size_t ii = 0; ii < n; ii += BS) {
        const size_t i_max = std::min(n, ii + BS);
        for (size_t kk = 0; kk < n; kk += BS) {
            const size_t k_max = std::min(n, kk + BS);
            for (size_t jj = 0; jj < n; jj += BS) {
                const size_t j_max = std::min(n, jj + BS);
                for (size_t i = ii; i < i_max; ++i) {
                    double* c_row = C + i * n;
                    for (size_t k = kk; k < k_max; ++k) {
                        const double a_ik = A[i * n + k];
                        const double* b_row = B + k * n;
                        for (size_t j = jj; j < j_max; ++j) {
                            c_row[j] += a_ik * b_row[j];
                        }
                    }
                }
            }
        }
    }
}
'''
pathlib.Path(sys.argv[1], "include", "matmul.hpp").write_text(GOLD, encoding="utf-8")
