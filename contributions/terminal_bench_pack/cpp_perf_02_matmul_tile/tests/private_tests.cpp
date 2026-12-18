#include "matmul.hpp"
#include <cassert>
#include <chrono>
#include <cmath>
#include <vector>

#if defined(__GNUC__) || defined(__clang__)
__attribute__((noinline))
#endif
static void naive_ref_matmul(const double* A, const double* B, double* C, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        for (size_t j = 0; j < n; ++j) {
            double acc = 0.0;
            for (size_t k = 0; k < n; ++k) {
                acc += A[i * n + k] * B[k * n + j];
            }
            C[i * n + j] = acc;
        }
    }
}

int main() {
    const size_t n = 512;
    std::vector<double> A(n * n), B(n * n), C(n * n, 99.0), C_ref(n * n, 0.0);
    for (size_t i = 0; i < n; ++i) {
        for (size_t j = 0; j < n; ++j) {
            A[i * n + j] = static_cast<double>((i + 2 * j) % 7) * 0.25;
            B[i * n + j] = (i == j) ? 2.0 : 0.0;
        }
    }
    // Warm up allocator/pages once
    matmul(A.data(), B.data(), C.data(), 64);

    auto r0 = std::chrono::steady_clock::now();
    naive_ref_matmul(A.data(), B.data(), C_ref.data(), n);
    double ms_naive = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - r0).count();

    std::fill(C.begin(), C.end(), 99.0);
    auto t0 = std::chrono::steady_clock::now();
    matmul(A.data(), B.data(), C.data(), n);
    double ms_dut = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();

    for (size_t i = 0; i < n * n; ++i) {
        assert(std::abs(C[i] - 2.0 * A[i]) < 1e-9);
    }
    assert(ms_dut < ms_naive * 0.45);
    assert(ms_dut < 1500.0);
    return 0;
}
