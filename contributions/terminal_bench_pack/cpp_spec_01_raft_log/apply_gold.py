import pathlib, sys
GOLD = r'''#pragma once
#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

struct LogEntry {
    uint64_t term;
    std::string command;
};

class RaftLog {
public:
    size_t last_index() const { return entries_.size(); }
    uint64_t last_term() const { return entries_.empty() ? 0 : entries_.back().term; }
    uint64_t term_at(size_t idx) const { return (idx == 0 || idx > entries_.size()) ? 0 : entries_[idx - 1].term; }
    size_t commit_index() const { return commit_index_; }
    const std::vector<LogEntry>& entries() const { return entries_; }

    size_t append_local(uint64_t term, std::string cmd) {
        entries_.push_back({term, std::move(cmd)});
        return entries_.size();
    }

    bool append_entries(size_t prev_log_index, uint64_t prev_log_term,
                        const std::vector<LogEntry>& entries, size_t leader_commit) {
        if (prev_log_index > entries_.size()) return false;
        if (prev_log_index > 0 && term_at(prev_log_index) != prev_log_term) return false;

        size_t insert_at = prev_log_index;
        size_t k = 0;
        while (k < entries.size() && insert_at < entries_.size()) {
            if (entries_[insert_at].term != entries[k].term) {
                entries_.resize(insert_at);
                break;
            }
            ++insert_at;
            ++k;
        }
        for (; k < entries.size(); ++k) {
            entries_.push_back(entries[k]);
        }
        if (leader_commit > commit_index_) {
            commit_index_ = std::max(commit_index_, std::min(leader_commit, entries_.size()));
        }
        return true;
    }

private:
    std::vector<LogEntry> entries_;
    size_t commit_index_ = 0;
};
'''
pathlib.Path(sys.argv[1], "include", "raft_log.hpp").write_text(GOLD, encoding="utf-8")
