#include "prefix_index.hpp"
#include <cassert>

int main() {
    PrefixIndex idx;
    idx.build({"apple", "app", "banana", "application"});
    assert(idx.count_prefix("app") == 3);
    auto top = idx.top_k("app", 2);
    assert(top.size() == 2 && top[0] == "app" && top[1] == "apple");
    return 0;
}
