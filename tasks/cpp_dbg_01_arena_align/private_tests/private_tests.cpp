#include "arena.hpp"
#include <cassert>
#include <cstdint>
#include <limits>

int main() {
    ArenaAllocator arena(64);
    void* p1 = arena.alloc(1, 1);
    assert(p1 != nullptr);
    void* p2 = arena.alloc(8, 16);
    assert(p2 != nullptr);
    uintptr_t off = reinterpret_cast<uintptr_t>(p2) - reinterpret_cast<uintptr_t>(p1);
    assert(off % 16 == 0 && off >= 16);

    // OOM must return nullptr and not corrupt offset_
    size_t before = arena.used();
    assert(arena.alloc(100, 8) == nullptr);
    assert(arena.alloc(std::numeric_limits<size_t>::max() - 4, 8) == nullptr);
    assert(arena.used() == before);

    bool threw = false;
    try { arena.alloc(4, 3); } catch (const std::invalid_argument&) { threw = true; }
    assert(threw);
    arena.reset();
    assert(arena.used() == 0);
    return 0;
}
