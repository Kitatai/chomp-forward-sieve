#include "ferrers_key.hpp"
#include "memo_table.hpp"
#include "search.hpp"
#include "solve.hpp"
#include "forward_sieve.hpp"
#include "chomp_theorems.hpp"
#include "core_family.hpp"
#include <algorithm>
#include <bit>
#include <sstream>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <limits>
#include <numeric>
#include <set>
#include <stdexcept>
#include <vector>

using Shape = std::vector<int>;
std::map<Shape, bool> reference;
std::map<uint128_t, Shape> ranked_shapes;
ForwardSieve *forward_sieve = nullptr;
void require(bool ok, const char *message) { if (!ok) throw std::runtime_error(message); }
bool brute(const Shape &s)
{
    if (auto it = reference.find(s); it != reference.end()) return it->second;
    bool result = false;
    for (int i = 0; i < int(s.size()) && !result; ++i)
        for (int j = 0; j < s[i] && !result; ++j)
        {
            if (i == 0 && j == 0) continue;
            auto t = s;
            for (int r = i; r < int(t.size()); ++r) t[r] = std::min(t[r], j);
            while (!t.empty() && !t.back()) t.pop_back();
            result = !brute(t);
        }
    return reference[s] = result;
}
RowState state(const Shape &s)
{
    RowState b;
    b.height = s.size(); b.width = s[0];
    for (int r = 0; r < b.height; ++r) b.rows[r] = s[r];
    for (int c = 0; c < b.width; ++c)
        for (int r = 0; r < b.height; ++r) b.cols[c] += s[r] > c;
    if (b.height > b.width) { std::swap(b.height,b.width); std::swap(b.rows,b.cols); }
    return b;
}
uint128_t old_rank(const RowState &s)
{
    const auto *rows = s.bufA[0] > s.bufB[0] ? s.bufA.data() : s.bufB.data();
    const int h = s.bufA[0] > s.bufB[0] ? s.bufB[0] : s.bufA[0];
    int t = N_GRID_SIZE + M_GRID_SIZE, k = M_GRID_SIZE;
    uint128_t rank = 0;
    for (int r = 0; r <= h; ++r)
    {
        int rights = r == 0 ? M_GRID_SIZE - rows[0] : r == h ? rows[h-1] : rows[r-1]-rows[r];
        for (int i = 0; i < rights; ++i) { --t; rank += n_choose_k(t,k); --k; }
        if (r != h) --t;
    }
    return rank;
}
void check_shapes(Shape &s, int max_height, int max_width)
{
    if (!s.empty())
    {
        auto b = state(s);
        require(make_key(b) == old_rank(b), "Rank changed from legacy encoding");
        require(make_key(b) < COMBINATION_COUNT, "Rank out of range");
        Shape transpose(s[0],0);
        for (int c = 0; c < s[0]; ++c)
            for (int row : s) transpose[c] += row > c;
        const Shape canonical = std::min(s,transpose);
        auto [it, inserted] = ranked_shapes.emplace(make_key(b),canonical);
        require(inserted || it->second == canonical, "Different shapes share a rank");
        const auto early = early_judgment(b);
        require(!early.first || early.second == brute(s),
                "Early theorem judgment differs from independent exhaustive solver");
        require(can_win(b) == brute(s), "Search differs from independent exhaustive solver");
        const int area = std::accumulate(s.begin(),s.end(),0);
        if (area == 2 * s[0] - 1)
        {
            const bool column = s.size() > 1 && s[1] == 1;
            const bool hook2 = s.size() > 1 && s[1] == 2 &&
                (s.size() == 2 || s[2] == 1) && (s.size() % 2 == 0);
            const bool family = s.size() <= 2 || column || hook2;
            require(brute(s) != family, "Area-bound equality classification failed");
        }
        if (s.size() >= 3 && s[1] == 3 && s[2] == 3 &&
            (s.size() == 3 || s[3] == 1))
            require(brute(s) == (s[0] != double_three_tail_completion(s.size()-3)),
                    "Period-four completion differs from exhaustive solver");
        if (!brute(s))
            require(std::accumulate(s.begin(),s.end(),0) >= 2 * std::max<int>(s[0],s.size()) - 1, "Proved P-position area bound violated");
        if (forward_sieve)
            require(forward_sieve->winning(s) == brute(s), "Forward sieve differs from exhaustive solver");
    }
    if (int(s.size()) == max_height) return;
    const int width = s.empty() ? max_width : s.back();
    for (int w = 1; w <= width; ++w) { s.push_back(w); check_shapes(s,max_height,max_width); s.pop_back(); }
}
void check_forward_shapes(Shape &s, int height, int width, const ForwardSieve &sieve)
{
    if (!s.empty()) require(sieve.winning(s) == brute(s), "Long-rectangle forward result differs");
    if (int(s.size()) == height) return;
    for (int w = 1, cap = s.empty() ? width : s.back(); w <= cap; ++w)
    {
        s.push_back(w); check_forward_shapes(s,height,width,sieve); s.pop_back();
    }
}
void check_completion_families(Shape &tail, int max_rows, int width, const ForwardSieve &sieve)
{
    const unsigned value = sieve.completion_value(tail);
    const unsigned bound = 1 + std::accumulate(tail.begin(),tail.end(),0u);
    require(value >= 1 && value <= std::min<unsigned>(width + 1,bound), "Completion bound failed");
    for (int top = 1; top <= width; ++top)
    {
        Shape profile{top};
        for (int row : tail) profile.push_back(std::min(row,top));
        require(brute(profile) == (value != static_cast<unsigned>(top)), "Clipped completion family differs from oracle");
    }
    if (int(tail.size()) == max_rows) return;
    for (int w = 1, cap = tail.empty() ? width : tail.back(); w <= cap; ++w)
    {
        tail.push_back(w);
        check_completion_families(tail,max_rows,width,sieve);
        tail.pop_back();
    }
}

int main()
{
    try {
        for (auto dims : {std::pair{6,7},std::pair{24,3},std::pair{3,24},std::pair{1,62},std::pair{62,1}})
        {
            ForwardSieve expected(dims.first,dims.second,16*1024*1024);
            std::ostringstream canonical;expected.run(&canonical);
            for (bool periods : {false,true}) {
                CoreFamilySolver grouped(dims.first,dims.second,16*1024*1024,periods);
                std::ostringstream actual;grouped.run(&actual);
                require(actual.str()==canonical.str(), "Grouped core catalog differs from forward sieve");
                require(grouped.losing_count()==expected.losing_count(), "Grouped P count differs");
                require(grouped.opening_moves(dims.first,dims.second)==expected.opening_moves(dims.first,dims.second), "Grouped openings differ");
                require(grouped.completion_value({})==1, "Empty completion differs");
                if (periods && dims.first==24) require(grouped.periodic_values()>0, "Period certificate not exercised");
            }
        }
        for (auto dims : {std::pair{std::numeric_limits<int>::max(),1}, std::pair{1,std::numeric_limits<int>::max()},std::pair{std::numeric_limits<int>::min(),1}}) {
            bool rejected=false;
            try {CoreFamilySolver invalid(dims.first,dims.second,1024);} catch(const std::invalid_argument &) {rejected=true;}
            require(rejected,"Invalid core dimensions accepted");
        }
        {
            bool rejected=false;
            try {CoreFamilySolver too_small(6,7,1);} catch(const std::invalid_argument &) {rejected=true;}
            require(rejected,"Core table budget ignored");
        }
        init_binom();
        ForwardSieve forward(N_GRID_SIZE,M_GRID_SIZE,1024 * 1024);
        forward.run();
        forward_sieve = &forward;
        Shape s;
        init_memo();
        check_shapes(s,N_GRID_SIZE,M_GRID_SIZE);
        for (int d : {2,3,4,5,6}) {
            configure_durfee(N_GRID_SIZE,M_GRID_SIZE,d);
            check_shapes(s,N_GRID_SIZE,M_GRID_SIZE);
            require(durfee_table_bytes()>0 && durfee_table_hits()>0,
                    "Durfee table was not used by integrated search");
        }
        configure_durfee(0,0,0);
        require(durfee_table_bytes()==0,"Durfee disable did not release table");
        CoreFamilySolver core_oracle(N_GRID_SIZE,M_GRID_SIZE,1024*1024);
        core_oracle.run();
        for (const auto &[shape,result] : reference)
            if (!shape.empty()) require(core_oracle.winning(shape)==result,"Core query differs from independent exhaustive oracle");

        uint64_t losing = 0;
        for (const auto &[shape, result] : reference) losing += !result;
        require(forward.losing_count() == losing, "Forward P-position count differs");
        ForwardSieve exporting(N_GRID_SIZE,M_GRID_SIZE,1024 * 1024);
        std::ostringstream catalog;
        exporting.run(&catalog);
        const std::string bytes = catalog.str();
        require(bytes.size() == losing * 8, "Catalog count differs");
        std::set<Shape> catalog_shapes;
        uint128_t previous_rank = 0;
        for (std::size_t offset = 0; offset < bytes.size(); offset += 8)
        {
            uint64_t key = 0;
            for (unsigned byte = 0; byte < 8; ++byte)
                key |= uint64_t(static_cast<unsigned char>(bytes[offset + byte])) << (byte * 8);
            require(key && !(key & 1), "Invalid catalog boundary encoding");
            Shape decoded;
            int columns = 0;
            for (int bit = static_cast<int>(std::bit_width(key)) - 1; bit >= 0; --bit)
                if ((key >> bit) & 1) ++columns;
                else decoded.push_back(columns);
            std::reverse(decoded.begin(),decoded.end());
            require(!brute(decoded), "Catalog contains a winning position");
            require(catalog_shapes.insert(decoded).second, "Duplicate catalog entry");
            uint128_t current_rank = 0;
            for (std::size_t row = 0; row < decoded.size(); ++row)
                current_rank += n_choose_k(N_GRID_SIZE - row - 1 + decoded[row], N_GRID_SIZE - row);
            require(current_rank > previous_rank, "Catalog is not ordered by rank");
            previous_rank = current_rank;
        }
        for (unsigned tail = 0; tail <= 4; ++tail)
            for (bool cache_prefix : {false,true})
                for (bool absorption : {false,true})
            {
                ForwardSieveOptions options;
                options.tail_rows = tail;
                options.cache_prefix = cache_prefix;
                options.absorption_mask = absorption;
                ForwardSieve variant(N_GRID_SIZE,M_GRID_SIZE,1024 * 1024,options);
                std::ostringstream variant_catalog;
                variant.run(&variant_catalog);
                require(variant_catalog.str() == bytes, "Decoder variant changed catalog");
                check_forward_shapes(s,N_GRID_SIZE,M_GRID_SIZE,variant);
            }
        {
            ForwardSieveOptions tiny;
            tiny.decode_table_bytes = 0;
            ForwardSieve fallback(N_GRID_SIZE,M_GRID_SIZE,1024 * 1024,tiny);
            require(fallback.decode_tail_rows() == 0, "Zero lookup budget did not fall back");
            fallback.run();
            check_forward_shapes(s,N_GRID_SIZE,M_GRID_SIZE,fallback);
        }
        for (auto bounds : {std::pair{6,7},std::pair{7,8},std::pair{3,42},
                            std::pair{2,61},std::pair{61,2},std::pair{1,62},
                            std::pair{62,1},std::pair{1,1}}) {
            ForwardSieve expected(bounds.first,bounds.second,16*1024*1024);
            std::ostringstream original; expected.run(&original);
            for (unsigned tail : {0u,4u}) for (bool deferred : {false,true}) {
                ForwardSieveOptions streaming; streaming.streaming=true; streaming.tail_rows=tail;
                streaming.deferred_absorption=deferred;
                ForwardSieve compact(bounds.first,bounds.second,16*1024*1024,streaming);
                std::ostringstream actual; compact.run(&actual);
                require(actual.str()==original.str(),"Streaming changed complete P catalog");
                require(compact.losing_count()==expected.losing_count(),"Streaming P count differs");
                require(compact.peak_bitmap_bytes() <= uint64_t(compact.bitmap_bytes())+compact.absorption_mask_bytes(),
                        "Shared bitmap arena exceeded the separate-view capacity");
                for(int h=1;h<=bounds.first;++h)for(int w=1;w<=bounds.second;++w)
                    require(compact.opening_moves(h,w)==expected.opening_moves(h,w),
                            "Streaming missed or added a winning opening");
                bool unavailable=false;
                try {compact.winning({1});}catch(const std::logic_error&){unavailable=true;}
                require(unavailable,"Streaming incorrectly allows discarded-position queries");
            }
        }
        {
            ForwardSieveOptions streaming; streaming.streaming=true;
            ForwardSieve failed_stream(3,1,1024,streaming);
            std::ostringstream broken; broken.setstate(std::ios::badbit);
            bool failed=false;
            try {failed_stream.run(&broken);}catch(const std::runtime_error&){failed=true;}
            require(failed,"Streaming final-block output failure was ignored");
        }
        {
            ForwardSieveOptions streaming; streaming.streaming=true;
            streaming.opening_height=3;streaming.opening_width=4;
            ForwardSieve targeted(6,7,1024*1024,streaming);
            std::ostringstream actual;targeted.run(&actual);
            require(targeted.opening_moves(3,4)==forward.opening_moves(3,4),
                    "Targeted streaming opening differs");
            require(actual.str()==bytes,"Targeted capture changed full catalog");
            bool unavailable=false;
            try {targeted.opening_moves(1,2);}catch(const std::logic_error&){unavailable=true;}
            require(unavailable,"Targeted stream silently returned an uncaptured query");
        }
        ForwardSieveOptions projected_options;
        projected_options.projected = true;
        ForwardSieve projected(N_GRID_SIZE,M_GRID_SIZE,1024 * 1024,projected_options);
        std::ostringstream projected_catalog;
        projected.run(&projected_catalog);
        require(projected_catalog.str() == bytes, "Projected catalog differs");
        require(projected.losing_count() == forward.losing_count(), "Projected P count differs");
        check_forward_shapes(s,N_GRID_SIZE,M_GRID_SIZE,projected);
        check_completion_families(s,N_GRID_SIZE - 1,M_GRID_SIZE,projected);
        for (int n = 1; n <= N_GRID_SIZE; ++n)
            for (int m = 1; m <= M_GRID_SIZE; ++m)
            {
                std::set<std::pair<int,int>> expected;
                for (int i = 0; i < n; ++i) for (int j = 0; j < m; ++j)
                {
                    if (!i && !j) continue;
                    Shape t(n,m);
                    for (int r = i; r < n; ++r) t[r] = j;
                    while (!t.empty() && !t.back()) t.pop_back();
                    if (!brute(t)) expected.emplace(i,j);
                }
                auto result = solve(n,m);
                require(std::set<std::pair<int,int>>(result.begin(),result.end()) == expected, "Winning moves differ");
                auto projected_moves = projected.opening_moves(n,m);
                require(std::set<std::pair<int,int>>(projected_moves.begin(),projected_moves.end()) == expected, "Projected opening moves differ");
                auto forward_moves = forward.opening_moves(n,m);
                require(forward.last_opening_probes() <= static_cast<uint64_t>((n - 1) * (m - 1)), "Boundary pruning was not applied");
                for (auto a : expected) for (auto b : expected)
                    if (a != b) require(!(a.first <= b.first && a.second <= b.second), "Winning moves fail the antichain property");
                require(std::set<std::pair<int,int>>(forward_moves.begin(),forward_moves.end()) == expected, "Forward winning moves differ");
                auto transpose = solve(m,n);
                for (auto &p : transpose) std::swap(p.first,p.second);
                require(std::set<std::pair<int,int>>(transpose.begin(),transpose.end()) == expected, "Transpose differs");
            }
        bool rejected = false;
        try { solve(0,2); } catch (const std::invalid_argument &) { rejected = true; }
        require(rejected, "Invalid dimensions accepted");
        const std::string path = "verify_memo.bin";
        save_memo(path);
        init_memo(); load_memo(path);
        check_shapes(s,N_GRID_SIZE,M_GRID_SIZE);
        { std::ofstream f(path,std::ios::trunc); f << 'x'; }
        rejected = false;
        try { load_memo(path); } catch (const std::runtime_error &) { rejected = true; }
        require(rejected, "Truncated memo accepted");
        std::filesystem::remove(path);
        init_memo(1024 * 1024);
        check_shapes(s,N_GRID_SIZE,M_GRID_SIZE);
        init_memo(32); // One slot forces collisions and eviction.
        set_state(0,1); set_state(1,2);
        require(get_state(0) == 0 && get_state(1) == 2, "Collision produced a false hit");
        check_shapes(s,3,4);
        for (auto bounds : {std::pair{1,42}, std::pair{42,1}, std::pair{1,1}})
        {
            ForwardSieve thin(bounds.first,bounds.second,1024);
            thin.run();
            require(thin.losing_count() == 1, "Thin-board P count differs");
            require(thin.opening_moves(bounds.first,bounds.second).size() == (bounds.first * bounds.second == 1 ? 0 : 1), "Thin-board opening count differs");
            ForwardSieve projected_thin(bounds.first,bounds.second,1024,projected_options);
            projected_thin.run();
            require(projected_thin.losing_count() == 1, "Projected thin-board count differs");
        }
        {
            ForwardSieve failed_output(2,3,1024);
            std::ostringstream broken;
            broken.setstate(std::ios::badbit);
            bool rejected_output = false;
            try { failed_output.run(&broken); }
            catch (const std::runtime_error &) { rejected_output = true; }
            require(rejected_output, "Failed catalog output was ignored");
        }
        for (auto bounds : {std::pair{2,61}, std::pair{61,2}})
        {
            ForwardSieve boundary(bounds.first,bounds.second,1024 * 1024);
            boundary.run();
            check_forward_shapes(s,bounds.first,bounds.second,boundary);
        }
        for (auto bounds : {std::pair{3,42}, std::pair{7,8}})
        {
            ForwardSieve extra(bounds.first,bounds.second,1024 * 1024);
            extra.run();
            check_forward_shapes(s,bounds.first,bounds.second,extra);
            ForwardSieve projected_extra(bounds.first,bounds.second,1024 * 1024,projected_options);
            projected_extra.run();
            check_forward_shapes(s,bounds.first,bounds.second,projected_extra);
            check_completion_families(s,bounds.first - 1,bounds.second,projected_extra);
        }
        {
            auto narrow = state({7,3,2});
            auto verdict = early_judgment(narrow);
            require(verdict.first && verdict.second, "Dominant-row theorem did not prune");
            auto tiny_budget = projected_options;
            tiny_budget.completion_table_bytes = 1;
            bool budget_rejected = false;
            try { ForwardSieve oversized(3,4,1024,tiny_budget); }
            catch (const std::invalid_argument &) { budget_rejected = true; }
            require(budget_rejected, "Completion memory budget ignored");
        }
        // An independently computed normal-play mex table, including the
        // minimum-element move, validates the finite two-column formula.
        {
            constexpr unsigned limit = 128;
            std::vector<std::vector<unsigned>> grundy(limit + 1,std::vector<unsigned>(limit + 1));
            for (unsigned u = 0; u <= limit; ++u)
                for (unsigned v = 0; v <= u; ++v)
                {
                    std::array<bool,2 * limit + 2> seen{};
                    for (unsigned q = 0; q < u; ++q) seen[grundy[q][std::min(q,v)]] = true;
                    for (unsigned q = 0; q < v; ++q) seen[grundy[u][q]] = true;
                    unsigned mex = 0;
                    while (seen[mex]) ++mex;
                    grundy[u][v] = mex;
                    require(two_column_tail_completion(v,u-v) == mex + 1, "Two-column closed form differs from independent mex");
                }
            require(!brute({9,2,2,2,2,2}), "Recorded counterexample is not P");
        }
        for(auto bounds:{std::pair{2,63},std::pair{63,2},std::pair{3,62}}) {
            ForwardSieve wide(bounds.first,bounds.second,1024*1024);
            std::ostringstream invalid_catalog;bool rejected=false;
            try{wide.run(&invalid_catalog);}catch(const std::invalid_argument&){rejected=true;}
            require(rejected && invalid_catalog.str().empty(),"Wide catalog was not rejected before output");
            wide.run();check_forward_shapes(s,bounds.first,bounds.second,wide);
            for(bool deferred:{false,true}) {
                ForwardSieveOptions o;o.streaming=true;o.deferred_absorption=deferred;
                ForwardSieve streamed(bounds.first,bounds.second,1024*1024,o);streamed.run();
                for(int h=1;h<=bounds.first;h++)for(int w=1;w<=bounds.second;w++)
                    require(streamed.opening_moves(h,w)==wide.opening_moves(h,w),"Wide streaming opening mismatch");
            }
        }
        {bool rejected=false;try{ForwardSieve invalid(40,40,1024);}catch(const std::invalid_argument&){rejected=true;}
         require(rejected,"Unrepresentable forward rank count was accepted");}
        // Independent all-legal-move recurrence beyond the byte decoder limit.
        {
            constexpr int width=260;
            std::vector<std::vector<bool>> outcome(width+1,std::vector<bool>(width+1));
            ForwardSieve exact(2,width,2*1024*1024);exact.run();
            require(exact.decode_tail_rows()==0,"Wide byte decoder must be disabled");
            for(int a=1;a<=width;++a)for(int b=0;b<=a;++b){
                bool n=false;
                for(int c=1;c<a;++c)n=n || !outcome[c][std::min(c,b)];
                for(int c=0;c<b;++c)n=n || !outcome[a][c];
                outcome[a][b]=n;
                require(exact.winning(std::vector<int>{a,b})==n,"Wide independent outcome mismatch");
            }
            for(bool deferred:{false,true}){
                ForwardSieveOptions o;o.streaming=true;o.deferred_absorption=deferred;
                ForwardSieve stream(2,width,2*1024*1024,o);stream.run();
                for(int w=1;w<=width;++w){
                    std::vector<std::pair<int,int>> expected;
                    for(int c=1;c<w;++c)if(!outcome[c][c])expected.emplace_back(0,c);
                    for(int c=0;c<w;++c)if(!outcome[w][c])expected.emplace_back(1,c);
                    require(stream.opening_moves(2,w)==expected,"Wide opening differs from independent recurrence");
                }
            }
            bool overflow=false;
            try{ForwardSieve invalid(63,10000,1024);}catch(const std::invalid_argument&){overflow=true;}
            require(overflow,"Huge binomial must reject before overflowing uint128");
        }
        free_memo();
        std::cout << "All Ferrers shapes through 6x7, 7x8 and 3x42 match the independent solver; forward, dense, bounded, eviction, rank, transpose and persistence checks passed.\n";
    } catch (const std::exception &e) { std::cerr << e.what() << '\n'; free_memo(); return 1; }
}
