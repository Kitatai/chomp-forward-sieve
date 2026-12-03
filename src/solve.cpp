#include "solve.hpp"
#include "row_state.hpp"
#include "search.hpp"
#include <algorithm>
#include <stdexcept>

std::vector<std::pair<int, int>> solve(int n, int m)
{
    const bool transposed = n > m;
    const int height = std::min(n, m), width = std::max(n, m);
    if (height < 1 || height > N_GRID_SIZE || width > M_GRID_SIZE)
        throw std::invalid_argument("Board dimensions exceed the configured grid");
    if (height == 1 && width == 1) return {};
    if (height == 1) return transposed ? std::vector<std::pair<int,int>>{{1,0}} : std::vector<std::pair<int,int>>{{0,1}};
    RowState init{};
    for (int r = 0; r < height; ++r)
        init.rows[r] = static_cast<uint8_t>(width);
    for (int c = 0; c < width; ++c)
        init.cols[c] = static_cast<uint8_t>(height);
    init.height = height;
    init.width = width;

    std::vector<std::pair<int, int>> win;
    int column_limit = width;
    for (int i = 1; i < init.height; ++i)
    {
        for (int j = column_limit - 1; j >= 1; --j)
        {
            if (i == 0 && j == 0)
                continue;
            RowState T = init;
            apply_move_and_canonicalize(T, i, j);
            if (!can_win(T))
            {
                win.emplace_back(transposed ? j : i, transposed ? i : j);
                column_limit = j;
                break;
            }
        }
    }
    return win;
}
