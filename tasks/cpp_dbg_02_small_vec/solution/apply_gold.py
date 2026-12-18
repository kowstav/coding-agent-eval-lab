import pathlib, sys
GOLD = r'''#pragma once
#include <cstddef>
#include <new>
#include <utility>

template <typename T, size_t N>
class SmallVec {
public:
    SmallVec() : data_(inline_ptr()), size_(0), cap_(N) {}

    ~SmallVec() { clear_and_free(); }

    SmallVec(const SmallVec& other) : data_(inline_ptr()), size_(0), cap_(N) {
        if (other.size_ > N) {
            data_ = static_cast<T*>(::operator new(sizeof(T) * other.cap_));
            cap_ = other.cap_;
        }
        for (size_t i = 0; i < other.size_; ++i) {
            new (data_ + i) T(other.data_[i]);
            ++size_;
        }
    }

    SmallVec& operator=(const SmallVec& other) {
        if (this == &other) return *this;
        clear_and_free();
        data_ = inline_ptr();
        cap_ = N;
        if (other.size_ > N) {
            data_ = static_cast<T*>(::operator new(sizeof(T) * other.cap_));
            cap_ = other.cap_;
        }
        for (size_t i = 0; i < other.size_; ++i) {
            new (data_ + i) T(other.data_[i]);
            ++size_;
        }
        return *this;
    }

    SmallVec(SmallVec&& other) noexcept : data_(inline_ptr()), size_(0), cap_(N) {
        move_from(std::move(other));
    }

    SmallVec& operator=(SmallVec&& other) noexcept {
        if (this == &other) return *this;
        clear_and_free();
        data_ = inline_ptr();
        cap_ = N;
        move_from(std::move(other));
        return *this;
    }

    void push_back(T val) {
        if (size_ == cap_) {
            size_t ncap = cap_ * 2;
            T* nbuf = static_cast<T*>(::operator new(sizeof(T) * ncap));
            for (size_t i = 0; i < size_; ++i) {
                new (nbuf + i) T(std::move(data_[i]));
                data_[i].~T();
            }
            if (!is_inline()) ::operator delete(data_);
            data_ = nbuf;
            cap_ = ncap;
        }
        new (data_ + size_) T(std::move(val));
        ++size_;
    }

    void pop_back() {
        if (size_ > 0) {
            --size_;
            data_[size_].~T();
        }
    }

    size_t size() const { return size_; }
    size_t capacity() const { return cap_; }
    bool is_inline() const { return data_ == inline_ptr(); }
    T& operator[](size_t i) { return data_[i]; }
    const T& operator[](size_t i) const { return data_[i]; }

private:
    alignas(T) std::byte inline_[sizeof(T) * N];
    T* data_;
    size_t size_;
    size_t cap_;

    T* inline_ptr() { return std::launder(reinterpret_cast<T*>(inline_)); }
    const T* inline_ptr() const { return std::launder(reinterpret_cast<const T*>(inline_)); }

    void clear_and_free() {
        for (size_t i = 0; i < size_; ++i) data_[i].~T();
        size_ = 0;
        if (!is_inline()) ::operator delete(data_);
        data_ = inline_ptr();
        cap_ = N;
    }

    void move_from(SmallVec&& other) {
        if (!other.is_inline()) {
            data_ = other.data_;
            size_ = other.size_;
            cap_ = other.cap_;
            other.data_ = other.inline_ptr();
            other.size_ = 0;
            other.cap_ = N;
        } else {
            for (size_t i = 0; i < other.size_; ++i) {
                new (data_ + i) T(std::move(other.data_[i]));
                other.data_[i].~T();
                ++size_;
            }
            other.size_ = 0;
        }
    }
};
'''
pathlib.Path(sys.argv[1], "include", "small_vec.hpp").write_text(GOLD, encoding="utf-8")
