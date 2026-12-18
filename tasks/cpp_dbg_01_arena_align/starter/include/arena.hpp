#pragma once
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

class ArenaAllocator {
public:
    explicit ArenaAllocator(size_t cap) : buf_(cap, std::byte{0}), cap_(cap), offset_(0) {}

    void* alloc(size_t bytes, size_t align = 8) {
        size_t aligned = offset_ + (offset_ % align);
        if (aligned + bytes > cap_) {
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
