#include "search.hpp"
#include "chomp_theorems.hpp"
#include "memo_table.hpp"
#include <vector>
#include <algorithm>
#include <array>
#include <memory>
#include "durfee_oracle.hpp"

namespace {
std::unique_ptr<chomp::DurfeeOracle> durfee;
uint64_t durfee_hits = 0;
}
void configure_durfee(int height, int width, int max_durfee)
{
    durfee.reset(); durfee_hits = 0;
    if (!max_durfee) return;
    auto table = std::make_unique<chomp::DurfeeOracle>(height,width,max_durfee);
    table->run();
    durfee = std::move(table);
}
std::size_t durfee_table_bytes() { return durfee ? durfee->bits.size()*8 : 0; }
uint64_t durfee_table_hits() { return durfee_hits; }


std::pair<bool, bool> early_judgment(RowState &S)
{
    if (S.height == 1 && S.width == 1)
        return {true, false};

    if (S.height == 1 || S.width == 1)
        return {true, true};

    if (S.height == S.width)
        return {true, S.rows[1] > 1};

    if (S.rows[0] - S.rows[1] == 1)
        return {true, S.cols[0] > 2};
    if (S.cols[0] - S.cols[1] == 1)
        return {true, S.rows[0] > 2};

    if (S.rows[S.height - 1] == S.width || S.cols[S.rows[S.height - 1]] == 0)
        return {true, true};

    bool oracle_result;
    if (durfee && durfee->query(S.rows,S.cols,S.height,S.width,oracle_result))
    {
        ++durfee_hits;
        return {true, oracle_result};
    }

    if (S.rows[1] <= 2)
    {
        unsigned twos = 0, ones = 0;
        for (int row = 1; row < S.height; ++row)
            if (S.rows[row] == 2) ++twos;
            else ++ones;
        return {true, S.width != two_column_tail_completion(twos,ones)};
    }

    if (S.height >= 3 && S.rows[1] == 3 && S.rows[2] == 3)
    {
        bool unit_suffix = true;
        for (int row = 3; row < S.height; ++row)
            unit_suffix &= S.rows[row] == 1;
        if (unit_suffix)
            return {true, S.width != double_three_tail_completion(S.height - 3)};
    }

    // A bite at (1,2) clips every lower row to at most two cells.
    // If that known two-column completion is P, the current state is N.
    // Column lengths give the counts without constructing or searching a child.
    // Apply the same certificate after transposition; see docs/near-square-pruning.ja.md.
    if (S.rows[1] > 2 &&
        S.width == two_column_tail_completion(S.cols[1] - 1, S.height - S.cols[1]))
        return {true, true};
    if (S.cols[1] > 2 &&
        S.height == two_column_tail_completion(S.rows[1] - 1, S.width - S.rows[1]))
        return {true, true};

    // Completion theorem: P requires width <= 1 + area below row zero.
    // Stop once strictly above the boundary; equality needs the complete sum.
    int below = 0;
    for (int row = 1; row < S.height && below <= S.width - 1; ++row)
        below += S.rows[row];
    if (below < S.width - 1)
        return {true, true};

    // Equality classification: the only equality tails are a row, a column,
    // or (2,1^even). The latter two were already handled above.
    if (below == S.width - 1)
        return {true, S.height != 2};

    return {false, true};
}

bool can_win(RowState &S)
{
    std::pair<bool, bool> judgment_result = early_judgment(S);
    if (judgment_result.first)
        return judgment_result.second;

    uint128_t k = S.key();
    // 自局面メモ参照
    uint8_t st = get_state(k);
    if (st != 0)
        return (st == 1);

    // 候補手列挙
    std::vector<Move> cand;
    cand.reserve(S.height * S.width);

    // A rolling column of the removed-area DP avoids one allocation per row.
    std::array<uint16_t, M_GRID_SIZE + 1> removed{};

    for (int i = S.height - 1; i >= 0; --i)
    {
        uint16_t ri = S.rows[i];
        uint16_t diagonal = 0;
        for (int j = ri - 1; j >= 0; --j)
        {
            const uint16_t below = removed[j];
            removed[j] = 1 + below + removed[j + 1] - diagonal;
            diagonal = below;
            if (i == 0 && j == 0)
                continue;

            // 子ノードのメモ参照で “1手で証明済み勝ち” を優先
            RowState child = S;
            apply_move_and_canonicalize(child, i, j);
            auto child_judgment = early_judgment(child);
            if (child_judgment.first)
            {
                if (child_judgment.second)
                    continue;
                set_state(k, 1);
                return true;
            }
            uint128_t kc = child.key();
            uint8_t st = get_state(kc);
            if (st == 2)
            {
                set_state(k, 1);
                return true;
            }

            if (st == 1)
                continue;
            cand.push_back({static_cast<uint16_t>(i), static_cast<uint16_t>(j), removed[j]});
        }
    }

    // 切り取ったマスが多い順にソート
    std::sort(cand.begin(), cand.end(),
              [](const Move &a, const Move &b)
              { return a.score > b.score; });

    // 論理的に勝てる手を探索
    for (auto &mv : cand)
    {
        RowState child = S;
        apply_move_and_canonicalize(child, mv.i, mv.j);
        if (!can_win(child))
        {
            set_state(k, 1);
            return true;
        }
    }
    set_state(k, 2);
    return false;
}
