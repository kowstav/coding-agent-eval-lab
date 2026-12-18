#include "prefix_index.hpp"
#include <cassert>
#include <chrono>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> words;
    words.reserve(30000);
    for (int i = 0; i < 30000; ++i) {
        words.push_back("k_" + std::to_string(i % 500) + "_item_" + std::to_string(i));
    }
    PrefixIndex idx;
    idx.build(std::move(words));

    auto t0 = std::chrono::steady_clock::now();
    size_t total = 0;
    for (int q = 0; q < 5000; ++q) {
        std::string p = "k_" + std::to_string(q % 500) + "_";
        total += idx.count_prefix(p);
        auto tk = idx.top_k(p, 3);
        assert(tk.size() == 3 && tk[0] <= tk[1] && tk[1] <= tk[2]);
    }
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    assert(total == 300000);
    assert(idx.count_prefix("missing") == 0);
    assert(idx.top_k("", 2).size() == 2);
    assert(ms < 80.0);
    return 0;
}
