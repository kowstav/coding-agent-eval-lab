import pathlib, sys
GOLD = r'''#pragma once
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

class ArenaAllocator {
public:
    explicit ArenaAllocator(size_t cap) : buf_(cap, std::byte{0}), cap_(cap), offset_(0) {}

    void* alloc(size_t bytes, size_t align = 8) {
        if (align == 0 || (align & (align - 1)) != 0) {
            throw std::invalid_argument("align must be a positive power of two");
        }
        size_t mask = align - 1;
        if (offset_ > cap_ || cap_ - offset_ < 0) {
            return nullptr;
        }
        if (offset_ > std::numeric_limits<size_t>::max() - mask) {
            return nullptr;
        }
        size_t aligned = (offset_ + mask) & ~mask;
        if (aligned > cap_ || bytes > cap_ - aligned) {
            return nullptr;
        }
        void* ptr = buf_.data() + aligned;
        offset_ = aligned + bytes;
        return ptr;
    }

    void reset() { offset_ = 0; }
    size_t used() const { return offset_; }

private:
    std::vector<std::byte> buf_;
    size_t cap_;
    size_t offset_;
};
'''.replace('#include <vector>', '#include <limits>\n#include <vector>')
pathlib.Path(sys.argv[1], "include", "arena.hpp").write_text(GOLD, encoding="utf-8")
