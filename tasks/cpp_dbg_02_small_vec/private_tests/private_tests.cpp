#include "small_vec.hpp"
#include <cassert>
#include <string>

struct Tracked {
    static inline int alive = 0;
    std::string s;
    Tracked(std::string x) : s(std::move(x)) { ++alive; }
    Tracked(const Tracked& o) : s(o.s) { ++alive; }
    Tracked(Tracked&& o) noexcept : s(std::move(o.s)) { ++alive; }
    Tracked& operator=(const Tracked& o) { s = o.s; return *this; }
    Tracked& operator=(Tracked&& o) noexcept { s = std::move(o.s); return *this; }
    ~Tracked() { --alive; }
};

int main() {
    {
        SmallVec<Tracked, 2> a;
        a.push_back(Tracked("alpha"));
        a.push_back(Tracked("beta"));
        assert(a.is_inline() && Tracked::alive == 2);

        // Move inline SmallVec: destination MUST use its own inline buffer
        SmallVec<Tracked, 2> b(std::move(a));
        assert(b.is_inline() && b.size() == 2);
        assert(b[0].s == "alpha" && b[1].s == "beta");

        // Spill to heap
        b.push_back(Tracked("gamma"));
        b.push_back(Tracked("delta"));
        assert(!b.is_inline() && b.size() == 4);

        // Copy & self-assign & pop_back destructor check
        SmallVec<Tracked, 2> c;
        c = b;
        c = c;
        assert(c.size() == 4 && c[3].s == "delta");
        c.pop_back();
        assert(c.size() == 3);
    }
    assert(Tracked::alive == 0);
    return 0;
}
