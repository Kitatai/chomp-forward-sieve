#include "ferrers_key.hpp"
#include <algorithm>
#include "memo_table.hpp"
#include "row_state.hpp"

static uint128_t binom[N_GRID_SIZE + M_GRID_SIZE + 1][M_GRID_SIZE + 1];

void init_binom()
{
    const int size1 = N_GRID_SIZE + M_GRID_SIZE + 1;
    for (int n = 0; n < size1; ++n)
    {
        binom[n][0] = 1;
        for (int k = 1; k <= std::min(n, int(M_GRID_SIZE)); ++k)
        {
            if (k == n)
                binom[n][k] = 1;
            else
                binom[n][k] = binom[n - 1][k - 1] + binom[n - 1][k];
        }
    }
}

uint128_t make_key_sub(const uint8_t *rows, uint8_t height)
{
    // Hockey-stick identity: collapse each run of horizontal steps into
    // one binomial term per row. This preserves the existing memo-file ranks.
    uint128_t rank = COMBINATION_COUNT - 1;
    for (int r = 0; r < height; ++r)
        rank -= binom[N_GRID_SIZE + rows[r] - r - 1][N_GRID_SIZE - r];

    return rank;
}

uint128_t make_key(const RowState &S)
{
    if (S.bufA.data()[0] > S.bufB.data()[0])
        return make_key_sub(S.bufA.data(), S.bufB.data()[0]);
    else
        return make_key_sub(S.bufB.data(), S.bufA.data()[0]);
}