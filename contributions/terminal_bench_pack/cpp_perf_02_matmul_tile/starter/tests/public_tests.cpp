#include "matmul.hpp"
#include <cassert>
#include <cmath>
#include <vector>

int main() {
    std::vector<double> A = {1, 2, 3, 4};
    std::vector<double> B = {5, 6, 7, 8};
    std::vector<double> C(4, 0.0);
    matmul(A.data(), B.data(), C.data(), 2);
    assert(std::abs(C[0] - 19.0) < 1e-9 && std::abs(C[3] - 50.0) < 1e-9);
    return 0;
}
