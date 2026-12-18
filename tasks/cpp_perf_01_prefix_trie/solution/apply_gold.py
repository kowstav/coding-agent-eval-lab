import pathlib, sys
GOLD = r'''#pragma once
#include <algorithm>
#include <string>
#include <vector>

class PrefixIndex {
public:
    void build(std::vector<std::string> words) {
        words_ = std::move(words);
        std::sort(words_.begin(), words_.end());
    }

    size_t count_prefix(const std::string& prefix) const {
        auto [lo, hi] = range(prefix);
        return static_cast<size_t>(hi - lo);
    }

    std::vector<std::string> top_k(const std::string& prefix, size_t k) const {
        auto [lo, hi] = range(prefix);
        size_t take = std::min(k, static_cast<size_t>(hi - lo));
        return std::vector<std::string>(lo, lo + take);
    }

private:
    std::vector<std::string> words_;

    std::pair<std::vector<std::string>::const_iterator, std::vector<std::string>::const_iterator>
    range(const std::string& prefix) const {
        auto lo = std::lower_bound(words_.begin(), words_.end(), prefix);
        auto hi = std::partition_point(lo, words_.end(), [&](const std::string& s) {
            return s.size() >= prefix.size() && s.compare(0, prefix.size(), prefix) == 0;
        });
        return {lo, hi};
    }
};
'''
pathlib.Path(sys.argv[1], "include", "prefix_index.hpp").write_text(GOLD, encoding="utf-8")
