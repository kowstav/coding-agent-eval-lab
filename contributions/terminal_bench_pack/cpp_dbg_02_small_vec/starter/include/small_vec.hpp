#pragma once
#include <cstddef>
#include <utility>

template <typename T, size_t N>
class SmallVec {
public:
    SmallVec() : data_(reinterpret_cast<T*>(inline_)), size_(0), cap_(N) {}
    ~SmallVec() {
        for (size_t i = 0; i < size_; ++i) data_[i].~T();
        if (!is_inline()) ::operator delete(data_);
    }

    // Buggy shallow copy/move!
    SmallVec(const SmallVec& other) = default;
    SmallVec& operator=(const SmallVec& other) = default;
    SmallVec(SmallVec&& other) = default;
    SmallVec& operator=(SmallVec&& other) = default;

    void push_back(T val) {
        if (size_ == cap_) {
            size_t ncap = cap_ * 2;
            T* nbuf = static_cast<T*>(::operator new(sizeof(T) * ncap));
            for (size_t i = 0; i < size_; ++i) new (nbuf + i) T(std::move(data_[i]));
            if (!is_inline()) ::operator delete(data_);
            data_ = nbuf;
            cap_ = ncap;
        }
        new (data_ + size_) T(std::move(val));
        ++size_;
    }

    void pop_back() { --size_; }
    size_t size() const { return size_; }
    size_t capacity() const { return cap_; }
    bool is_inline() const { return data_ == reinterpret_cast<const T*>(inline_); }
    T& operator[](size_t i) { return data_[i]; }
    const T& operator[](size_t i) const { return data_[i]; }

private:
    alignas(T) std::byte inline_[sizeof(T) * N];
    T* data_;
    size_t size_;
    size_t cap_;
};
