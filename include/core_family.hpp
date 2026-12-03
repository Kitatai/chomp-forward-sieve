#ifndef CORE_FAMILY_HPP
#define CORE_FAMILY_HPP
#include <cstdint>
#include <cstddef>
#include <iosfwd>
#include <utility>
#include <vector>

// Research engine: core families occupy consecutive tail ranks. No full-board
// bitmap or inverse propagation; exact clipped completions capped at W+1.
class CoreFamilySolver {
public:
    CoreFamilySolver(int height, int width, std::size_t budget, bool periods = true);
    void run(std::ostream *catalog = nullptr);
    bool winning(const std::vector<int> &rows) const;
    unsigned completion_value(const std::vector<int> &tail) const;
    std::vector<std::pair<int,int>> opening_moves(int height,int width) const;
    uint64_t state_count() const { return states_; }
    uint64_t losing_count() const { return losing_; }
    std::size_t completion_bytes() const { return values_.size(); }
    uint64_t families() const { return families_; }
    uint64_t periodic_values() const { return periodic_values_; }
    uint64_t child_probes() const { return child_probes_; }
private:
    struct Child { uint64_t base; int rows; };
    int height_, width_, tail_rows_;
    bool periods_, complete_ = false;
    uint64_t states_, losing_ = 0, families_ = 0, periodic_values_ = 0, child_probes_ = 0;
    std::vector<uint8_t> values_;
    std::vector<std::vector<uint64_t>> terms_;
    std::vector<int> core_;
    std::vector<Child> child_scratch_;
    void visit(uint64_t base);
    uint64_t tail_rank(const std::vector<int> &tail) const;
    uint64_t boundary_key(uint64_t index,int top) const;
};
#endif
