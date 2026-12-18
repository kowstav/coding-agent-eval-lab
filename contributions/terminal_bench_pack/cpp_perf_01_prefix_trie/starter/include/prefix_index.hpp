#pragma once
#include <algorithm>
#include <string>
#include <vector>

class PrefixIndex {
public:
    void build(std::vector<std::string> words) {
        words_ = std::move(words);
    }

    size_t count_prefix(const std::string& prefix) const {
        size_t cnt = 0;
        for (const auto& w : words_) {
            if (w.size() >= prefix.size() && w.compare(0, prefix.size(), prefix) == 0) {
                ++cnt;
            }
        }
        return cnt;
    }

    std::vector<std::string> top_k(const std::string& prefix, size_t k) const {
        std::vector<std::string> hits;
        for (const auto& w : words_) {
            if (w.size() >= prefix.size() && w.compare(0, prefix.size(), prefix) == 0) {
                hits.push_back(w);
            }
        }
        std::sort(hits.begin(), hits.end());
        if (hits.size() > k) hits.resize(k);
        return hits;
    }

private:
    std::vector<std::string> words_;
};
