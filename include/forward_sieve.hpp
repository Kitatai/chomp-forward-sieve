#ifndef FORWARD_SIEVE_HPP
#define FORWARD_SIEVE_HPP

#include <cstdint>
#include <cstddef>
#include <cstdlib>
#include <memory>
#include <iosfwd>
#include <utility>
#include <vector>

struct ForwardSieveOptions {
    unsigned tail_rows = 4;
    std::size_t decode_table_bytes = 256 * 1024;
    bool cache_prefix = true;
    bool huge_pages = true;
    bool absorption_mask = true;
    bool projected = false;
    bool streaming = false;
    bool deferred_absorption = true;
    bool retain_checkpoint = false; // Internal experimental segmented-prefix mode.
    std::ostream *progress = nullptr;
    int opening_height = 0, opening_width = 0; // Zero means all rectangles.
    std::size_t completion_table_bytes = 256 * 1024 * 1024;
};

// Experimental forward classification of every oriented Ferrers diagram.
// Future main-bitmap bits mark N. The absorption engine replaces each completed
// word by P bits; the legacy engine retains N bits. Queries select the correct
// representation. Streaming keeps only the current top-row N block and
// opening summaries, and can still export every P. All preserve rank order.
class ForwardSieve {
public:
    ForwardSieve(int height, int width, std::size_t bitmap_budget, ForwardSieveOptions options = {});
    void run(std::ostream *catalog = nullptr);
    bool winning(const std::vector<int> &rows) const;
    std::vector<std::pair<int,int>> opening_moves(int height, int width) const;
    uint64_t state_count() const { return states_; }
    uint64_t losing_count() const { return losing_; }
    std::size_t bitmap_bytes() const { return bytes_; }
    unsigned decode_tail_rows() const { return tail_rows_; }
    std::size_t decode_table_bytes() const { return tail_decode_.size() * sizeof(uint32_t); }
    bool huge_page_advice() const { return huge_page_advice_; }
    bool uses_absorption_mask() const { return absorption_enabled_; }
    std::size_t absorption_mask_bytes() const { return absorption_bytes_; }
    bool uses_deferred_absorption() const { return options_.streaming && options_.deferred_absorption; }
    uint64_t peak_bitmap_bytes() const { return arena_bytes_ ? arena_bytes_ : uint64_t(bytes_)+absorption_bytes_; }
    unsigned completion_value(const std::vector<int> &tail) const;
    std::size_t completion_table_bytes() const { return completion_.size(); }
    uint64_t absorbed_tails() const { return absorbed_tails_; }
    uint64_t projected_candidate_probes() const { return projected_probes_; }
    uint64_t last_opening_probes() const { return opening_probes_; }
    std::size_t catalog_buffer_bytes() const { return catalog_buffer_bytes_; }
private:
    friend class SegmentedForwardSieve;
    int height_, width_;
    uint64_t states_, losing_ = 0;
    std::size_t bytes_;
    bool complete_ = false;
    bool absorption_enabled_ = false;
    std::size_t absorption_bytes_ = 0, arena_bytes_ = 0;
    uint64_t *completion_marks_ = nullptr; // View: separately owned mask or shared arena.
    std::unique_ptr<uint64_t, decltype(&std::free)> completed_tails_{nullptr, &std::free};
    ForwardSieveOptions options_;
    unsigned tail_rows_ = 0;
    int tail_start_ = 0;
    uint64_t decode_base_ = 0, decode_limit_ = 0;
    std::vector<uint32_t> tail_decode_;
    bool huge_page_advice_ = false;
    std::vector<uint8_t> completion_;
    uint64_t absorbed_tails_ = 0, projected_probes_ = 0;
    mutable uint64_t opening_probes_ = 0;
    std::size_t catalog_buffer_bytes_ = 0;
    std::vector<std::vector<uint64_t>> terms_;
    std::vector<int> source_;
    std::unique_ptr<uint64_t, decltype(&std::free)> bitmap_{nullptr, &std::free};
    uint64_t *marks_ = nullptr; // Non-owning active work map, possibly the final mask.
    std::vector<std::vector<std::pair<int,int>>> streamed_openings_;
    void run_streaming(std::ostream *catalog);
    void capture_opening();
    void grow_completion_mask(int top, uint64_t count);
    void copy_completion_bits(uint64_t source, uint64_t target, uint64_t count);
    void run_absorbing(std::ostream *catalog);
    void record_completion(uint64_t rank);
    void extend_completion(int row, int end, int minimum, int maximum, uint64_t rank);
    void mark_completion_range(uint64_t first, uint64_t last);
    uint64_t completion_word(uint64_t first_rank, uint64_t top_base) const;
    void run_projected(std::ostream *catalog);
    void decode(uint64_t rank);
    void mark_range(uint64_t first, uint64_t last);
    uint64_t boundary_key() const;
    uint64_t rank(const std::vector<int> &rows) const;
    void extend(int row, int end, int minimum, int maximum, uint64_t rank);
    void propagate(uint64_t rank);
};
#endif
