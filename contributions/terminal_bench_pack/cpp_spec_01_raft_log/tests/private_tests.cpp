#include "raft_log.hpp"
#include <cassert>

int main() {
    RaftLog log;
    log.append_local(1, "a");
    log.append_local(1, "b");
    log.append_local(2, "stale");

    // Wrong prev_log_term rejected
    assert(!log.append_entries(3, 9, {{3, "c"}}, 3));
    assert(!log.append_entries(5, 1, {{1, "x"}}, 1));

    // Conflict at index 3 replaces stale suffix cleanly
    assert(log.append_entries(2, 1, {{3, "new1"}, {3, "new2"}}, 10));
    assert(log.last_index() == 4);
    assert(log.term_at(3) == 3 && log.entries()[2].command == "new1");
    assert(log.commit_index() == 4);

    // Out-of-order shorter RPC matching prefix must NOT erase index 4!
    assert(log.append_entries(1, 1, {{1, "b"}}, 2));
    assert(log.last_index() == 4 && log.commit_index() == 4);
    return 0;
}
