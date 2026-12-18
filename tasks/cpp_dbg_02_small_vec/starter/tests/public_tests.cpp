#include "small_vec.hpp"
#include <cassert>

int main() {
    SmallVec<int, 4> v;
    v.push_back(1);
    v.push_back(2);
    assert(v.size() == 2 && v.is_inline());
    return 0;
}
