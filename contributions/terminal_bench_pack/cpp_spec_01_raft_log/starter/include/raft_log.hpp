#pragma once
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

    bool append_entries(size_t /*prev_log_index*/, uint64_t /*prev_log_term*/,
                        const std::vector<LogEntry>& /*entries*/, size_t /*leader_commit*/) {
        return false;
    }

private:
    std::vector<LogEntry> entries_;
    size_t commit_index_ = 0;
};
