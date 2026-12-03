#ifndef CHOMP_THEOREMS_HPP
#define CHOMP_THEOREMS_HPP
#include <algorithm>
#include <cstdint>

// Tail = 2^twos 1^ones. Reduction and attribution are in
// docs/completion-theorem.md: Huddleston--Shurman (2002), Eq. (9-1).
constexpr uint64_t two_column_tail_completion(unsigned twos, unsigned ones)
{
    const uint64_t a = twos, b = ones;
    if (!(b & 1)) return b + 3 * (a + 1) / 2;
    return b + 1 + std::min(a / 2,(b - 1) / 2);
}
#endif
