#ifndef SEARCH_HPP
#define SEARCH_HPP

#include "row_state.hpp"
#include <utility>
#include <cstddef>
#include <cstdint>
#include <vector>

// Candidate move structure for search
struct Move
{
    uint16_t i, j, score;
};

// Early termination checks: {done, result}
std::pair<bool, bool> early_judgment(RowState &S);

// Optional exact Durfee oracle; zero disables it. Construction is synchronous.
void configure_durfee(int height, int width, int max_durfee);
std::size_t durfee_table_bytes();
uint64_t durfee_table_hits();

// Negamax + alpha-beta + memoized search
bool can_win(RowState &S);

#endif // SEARCH_HPP
