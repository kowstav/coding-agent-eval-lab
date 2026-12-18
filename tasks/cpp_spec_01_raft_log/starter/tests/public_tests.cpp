#include "raft_log.hpp"
#include <cassert>

int main() {
    RaftLog log;
    assert(log.append_entries(0, 0, {{1, "set x=1"}}, 1));
    assert(log.last_index() == 1 && log.commit_index() == 1);
    return 0;
}
