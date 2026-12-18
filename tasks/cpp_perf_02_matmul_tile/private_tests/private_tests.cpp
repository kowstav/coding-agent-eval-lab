#include "matmul.hpp"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cmath>
#include <ctime>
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

#if defined(__GNUC__) || defined(__clang__)
__attribute__((noinline))
#endif
static void dut_call_matmul(const double* A, const double* B, double* C, size_t n) {
    matmul(A, B, C, n);
}

int main() {
    const size_t n = 512;
    std::vector<double> A(n * n), B(n * n), C(n * n, 99.0), C_ref(n * n, 99.0);
    for (size_t i = 0; i < n; ++i) {
        for (size_t j = 0; j < n; ++j) {
            A[i * n + j] = static_cast<double>((i + 2 * j) % 7) * 0.25;
            B[i * n + j] = (i == j) ? 2.0 : 0.0;
        }
    }
    // Warm up allocator/pages once for both buffers
    naive_ref_matmul(A.data(), B.data(), C_ref.data(), 64);
    dut_call_matmul(A.data(), B.data(), C.data(), 64);

    double best_naive = 1e18;
    double best_dut = 1e18;
    double best_wall_dut = 1e18;

    for (int rep = 0; rep < 2; ++rep) {
        std::fill(C_ref.begin(), C_ref.end(), 99.0);
        std::clock_t r0 = std::clock();
        naive_ref_matmul(A.data(), B.data(), C_ref.data(), n);
        std::clock_t r1 = std::clock();
        double ms_naive = 1000.0 * static_cast<double>(r1 - r0) / static_cast<double>(CLOCKS_PER_SEC);
        best_naive = std::min(best_naive, ms_naive);

        std::fill(C.begin(), C.end(), 99.0);
        auto w0 = std::chrono::steady_clock::now();
        std::clock_t c0 = std::clock();
        dut_call_matmul(A.data(), B.data(), C.data(), n);
        std::clock_t c1 = std::clock();
        double wall_dut = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - w0).count();
        double ms_dut = 1000.0 * static_cast<double>(c1 - c0) / static_cast<double>(CLOCKS_PER_SEC);
        best_dut = std::min(best_dut, ms_dut);
        best_wall_dut = std::min(best_wall_dut, wall_dut);

        for (size_t i = 0; i < n * n; ++i) {
            assert(std::abs(C[i] - 2.0 * A[i]) < 1e-9);
            assert(std::abs(C[i] - C_ref[i]) < 1e-9);
        }
    }

    assert(best_dut < best_naive * 0.55);
    assert(best_wall_dut < 5000.0);
    return 0;
}
