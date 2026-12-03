// Algorithm and predecessor/range-marking design reference: George Yancey's
// chomp-fast, Forward Sieve V1 at 5441d3ca283c250b4334b74b203be42690ac7892.
// See README.md: "What comes from chomp-fast" for specific source mappings.
#include "forward_sieve.hpp"
#include "memo_table.hpp"
#include <algorithm>
#include <bit>
#include <limits>
#include <ostream>
#include <stdexcept>

ForwardSieve::ForwardSieve(int height, int width, std::size_t bitmap_budget)
    : height_(height), width_(width)
{
    if (height < 1 || width < 1 || height > 63 || width > 63 || height + width > 63)
        throw std::invalid_argument("Forward sieve requires positive dimensions with height + width <= 63");
    states_ = static_cast<uint64_t>(n_choose_k(height + width, height));
    const uint64_t words = (states_ + 63) / 64;
    if (words > std::numeric_limits<std::size_t>::max() / sizeof(uint64_t) ||
        words > bitmap_budget / sizeof(uint64_t))
        throw std::invalid_argument("Forward bitmap exceeds the requested memory budget");
    bytes_ = static_cast<std::size_t>(words) * sizeof(uint64_t);
    bitmap_.reset(static_cast<uint64_t *>(std::calloc(words, sizeof(uint64_t))));
    if (!bitmap_) throw std::bad_alloc();
    source_.resize(height);
    terms_.assign(height, std::vector<uint64_t>(width + 2));
    for (int row = 0; row < height; ++row)
        for (int length = 0; length <= width + 1; ++length)
            terms_[row][length] = static_cast<uint64_t>(n_choose_k(height - row - 1 + length, height - row));
}

void ForwardSieve::decode(uint64_t value)
{
    int cap = width_;
    for (int row = 0; row < height_; ++row)
    {
        // Greedy combinatorial unranking; the previous row bounds this one.
        int low = 0, high = cap;
        while (low < high)
        {
            const int middle = low + (high - low + 1) / 2;
            if (terms_[row][middle] <= value) low = middle;
            else high = middle - 1;
        }
        cap = source_[row] = low;
        value -= terms_[row][low];
    }
}

void ForwardSieve::mark_range(uint64_t first, uint64_t last)
{
    const uint64_t a = first / 64, b = last / 64;
    const uint64_t head = ~UINT64_C(0) << (first % 64);
    const uint64_t tail = ~UINT64_C(0) >> (63 - last % 64);
    auto *bits = bitmap_.get();
    if (a == b) bits[a] |= head & tail;
    else
    {
        bits[a] |= head;
        std::fill(bits + a + 1, bits + b, ~UINT64_C(0));
        bits[b] |= tail;
    }
}

uint64_t ForwardSieve::boundary_key() const
{
    uint64_t result = 0;
    int previous = 0;
    for (int row = height_ - 1; row >= 0; --row)
    {
        const int length = source_[row];
        if (!length) continue;
        const int extra = length - previous;
        result = ((result << extra) | ((UINT64_C(1) << extra) - 1)) << 1;
        previous = length;
    }
    return result;
}

void ForwardSieve::extend(int row, int end, int minimum, int maximum, uint64_t value)
{
    if (row == end)
    {
        bitmap_.get()[value / 64] |= UINT64_C(1) << (value % 64);
        return;
    }
    // A suffix of zero rows is unrestricted after the first raised row.
    // Its combinatorial ranks fill one interval (hockey-stick identity).
    // A positive plateau does not generally form a contiguous interval.
    if (end == height_ && source_[row] == 0)
    {
        mark_range(value + terms_[row][minimum], value + terms_[row][maximum + 1] - 1);
        return;
    }
    if (row == height_ - 1)
    {
        const uint64_t base = value - terms_[row][source_[row]];
        mark_range(base + minimum, base + maximum);
        return;
    }
    // Every predecessor differs only within one constant-length plateau of
    // the source. Its first changed row is strictly longer; subsequent rows
    // may retain the source length. Nonincreasing order bounds each choice.
    const uint64_t unchanged = value - terms_[row][source_[row]];
    for (int length = minimum; length <= maximum; ++length)
        extend(row + 1, end, source_[row], length, unchanged + terms_[row][length]);
}

void ForwardSieve::propagate(uint64_t value)
{
    for (int row = 0; row < height_; ++row)
    {
        const int ceiling = row == 0 ? width_ : source_[row - 1];
        if (source_[row] == ceiling) continue;
        int end = row + 1;
        while (end < height_ && source_[end] == source_[row]) ++end;
        if (end == row + 1)
        {
            const uint64_t base = value - terms_[row][source_[row]];
            for (int length = source_[row] + 1; length <= ceiling; ++length)
            {
                const uint64_t target = base + terms_[row][length];
                bitmap_.get()[target / 64] |= UINT64_C(1) << (target % 64);
            }
        }
        else extend(row, end, source_[row] + 1, ceiling, value);
    }
}

void ForwardSieve::run(std::ostream *catalog)
{
    if (complete_)
    {
        if (catalog) throw std::logic_error("Catalog export requires a fresh sieve");
        return;
    }
    const uint64_t words = (states_ + 63) / 64;
    for (uint64_t word = 0; word < words; ++word)
    {
        uint64_t eligible = ~UINT64_C(0);
        if (word == 0) eligible &= ~UINT64_C(1); // The empty board is not playable.
        if (word == words - 1 && states_ % 64)
            eligible &= (UINT64_C(1) << (states_ % 64)) - 1;
        while (uint64_t candidates = eligible & ~bitmap_.get()[word])
        {
            const unsigned bit = std::countr_zero(candidates);
            const uint64_t value = word * 64 + bit;
            decode(value);
            ++losing_;
            if (catalog)
            {
                const uint64_t key = boundary_key();
                char encoded[8];
                for (unsigned byte = 0; byte < 8; ++byte)
                    encoded[byte] = static_cast<char>((key >> (byte * 8)) & 255);
                catalog->write(encoded, sizeof(encoded));
                if (!*catalog) throw std::runtime_error("Cannot write P-position catalog");
            }
            // Every predecessor has strictly larger rank. Changes to the
            // current word must be observed before choosing the next P.
            propagate(value);
            if (bit == 63) break;
            eligible &= ~UINT64_C(0) << (bit + 1);
        }
    }
    uint64_t winning_count = 0;
    for (uint64_t word = 0; word < words; ++word)
        winning_count += std::popcount(bitmap_.get()[word]);
    if (winning_count + losing_ + 1 != states_)
        throw std::runtime_error("Forward sieve coverage check failed");
    complete_ = true;
}

uint64_t ForwardSieve::rank(const std::vector<int> &rows) const
{
    if (rows.empty() || rows.size() > static_cast<std::size_t>(height_) || rows[0] < 1)
        throw std::invalid_argument("Expected a nonempty Ferrers diagram within sieve bounds");
    uint64_t value = 0;
    int previous = width_;
    for (std::size_t row = 0; row < rows.size(); ++row)
    {
        if (rows[row] < 0 || rows[row] > previous)
            throw std::invalid_argument("Row lengths must be nonincreasing and within sieve bounds");
        previous = rows[row];
        value += terms_[row][rows[row]];
    }
    return value;
}

bool ForwardSieve::winning(const std::vector<int> &rows) const
{
    if (!complete_) throw std::logic_error("Run the sieve before querying positions");
    const uint64_t value = rank(rows);
    return (bitmap_.get()[value / 64] >> (value % 64)) & 1;
}

std::vector<std::pair<int,int>> ForwardSieve::opening_moves(int height, int width) const
{
    if (!complete_) throw std::logic_error("Run the sieve before querying positions");
    if (height < 1 || width < 1 || height > height_ || width > width_)
        throw std::invalid_argument("Rectangle exceeds sieve bounds");
    std::vector<std::pair<int,int>> moves;
    std::vector<int> rows(height, width);
    for (int row = 0; row < height; ++row)
        for (int column = width - 1; column >= 0; --column)
        {
            if (row == 0 && column == 0) continue;
            std::fill(rows.begin(), rows.end(), width);
            std::fill(rows.begin() + row, rows.end(), column);
            if (!winning(rows)) moves.emplace_back(row,column);
        }
    return moves;
}
