#ifndef FORWARD_SIEVE_HPP
#define FORWARD_SIEVE_HPP

#include <cstdint>
#include <cstdlib>
#include <memory>
#include <iosfwd>
#include <utility>
#include <vector>

// Experimental forward classification of every oriented Ferrers diagram.
// A set bit means N (winning); an unset nonempty position becomes P when
// visited in increasing rank. No recursive search or P catalog is needed.
class ForwardSieve {
public:
    ForwardSieve(int height, int width, std::size_t bitmap_budget);
    void run(std::ostream *catalog = nullptr);
    bool winning(const std::vector<int> &rows) const;
    std::vector<std::pair<int,int>> opening_moves(int height, int width) const;
    uint64_t state_count() const { return states_; }
    uint64_t losing_count() const { return losing_; }
    std::size_t bitmap_bytes() const { return bytes_; }
private:
    int height_, width_;
    uint64_t states_, losing_ = 0;
    std::size_t bytes_;
    bool complete_ = false;
    std::vector<std::vector<uint64_t>> terms_;
    std::vector<int> source_;
    std::unique_ptr<uint64_t, decltype(&std::free)> bitmap_{nullptr, &std::free};
    void decode(uint64_t rank);
    void mark_range(uint64_t first, uint64_t last);
    uint64_t boundary_key() const;
    uint64_t rank(const std::vector<int> &rows) const;
    void extend(int row, int end, int minimum, int maximum, uint64_t rank);
    void propagate(uint64_t rank);
};
#endif
