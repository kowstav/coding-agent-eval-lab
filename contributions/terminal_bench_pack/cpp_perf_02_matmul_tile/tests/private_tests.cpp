#include "matmul.hpp"
#include <cassert>
#include <chrono>
#include <cmath>
#include <vector>

int main() {
    const size_t n = 768;
    std::vector<double> A(n * n), B(n * n), C(n * n, 99.0);
    for (size_t i = 0; i < n; ++i) {
        for (size_t j = 0; j < n; ++j) {
            A[i * n + j] = static_cast<double>((i + 2 * j) % 7) * 0.25;
            B[i * n + j] = (i == j) ? 2.0 : 0.0;
        }
    }
    auto t0 = std::chrono::steady_clock::now();
    matmul(A.data(), B.data(), C.data(), n);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();

    for (size_t i = 0; i < n * n; ++i) {
        assert(std::abs(C[i] - 2.0 * A[i]) < 1e-9);
    }
    assert(ms < 180.0);
    return 0;
}
