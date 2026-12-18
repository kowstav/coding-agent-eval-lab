#include "arena.hpp"
#include <cassert>

int main() {
    ArenaAllocator arena(128);
    void* p = arena.alloc(16, 8);
    assert(p != nullptr);
    assert(arena.used() >= 16);
    return 0;
}
