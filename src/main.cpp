#include "config.hpp"
#include "ferrers_key.hpp"
#include "memo_table.hpp"
#include "solve.hpp"
#include "search.hpp"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

int main(int argc, char **argv)
{
    try
    {
        bool yes = false, persist = true, single = false;
        int n_max = N_SEARCH_MAX, m_max = M_SEARCH_MAX, durfee_limit = 0;
        std::size_t budget = 0;
        auto positive = [](const char *arg) {
            std::size_t end = 0;
            int n = std::stoi(arg, &end);
            if (arg[end] != '\0' || n <= 0)
                throw std::invalid_argument("Expected a positive integer");
            return n;
        };
        for (int i = 1; i < argc; ++i)
        {
            const std::string arg = argv[i];
            if (arg == "--help")
            {
                std::cout << "Usage: chomp_enum [--yes] [--board N M | --max N M]\n"
                             "                  [--no-cache] [--cache-mib MiB] [--durfee D | --no-durfee]\n"
                             "--no-cache disables disk persistence. --cache-mib selects a bounded\n"
                             "in-memory cache (no disk persistence); the default uses the dense table.\n"
                             "--durfee builds an exact oracle before search (off by default).\n"
                             "--no-durfee explicitly disables it.\n";
                return 0;
            }
            else if (arg == "--no-durfee") durfee_limit = 0;
            else if (arg == "--durfee" && i + 1 < argc) durfee_limit = positive(argv[++i]);
            else if (arg == "--yes") yes = true;
            else if (arg == "--no-cache") persist = false;
            else if ((arg == "--board" || arg == "--max") && i + 2 < argc)
            {
                single = arg == "--board";
                n_max = positive(argv[++i]);
                m_max = positive(argv[++i]);
            }
            else if (arg == "--cache-mib" && i + 1 < argc)
            {
                const auto mib = static_cast<std::size_t>(positive(argv[++i]));
                if (mib > std::numeric_limits<std::size_t>::max() / (1024 * 1024))
                    throw std::invalid_argument("Cache budget is too large");
                budget = mib * 1024 * 1024;
            }
            else throw std::invalid_argument("Unknown or incomplete option: " + arg);
        }
        if (std::min(n_max, m_max) > N_GRID_SIZE || std::max(n_max, m_max) > M_GRID_SIZE)
            throw std::invalid_argument("Requested dimensions exceed the configured grid");
        if (budget) persist = false;
        std::cout << "Memo mode: " << (budget ? "bounded" : "dense") << '\n';
        if (!budget && MEMO_BYTES > std::numeric_limits<std::size_t>::max())
            throw std::invalid_argument("Dense table too large; use --cache-mib");
        std::cout << "Memo budget: " << (budget ? budget : static_cast<std::size_t>(MEMO_BYTES)) << " bytes\n";
        if (!yes)
        {
            std::cout << "Press Enter to continue..." << std::endl;
            std::cin.get();
        }
        const auto start = std::chrono::steady_clock::now();
        init_binom();
        init_memo(budget);
        std::cout << "Allocated memo: " << allocated_memo_bytes() << " bytes\n";
        if (persist) load_memo(memo_filename());
        if (durfee_limit) {
            const auto began = std::chrono::steady_clock::now();
            configure_durfee(std::min(n_max,m_max),std::max(n_max,m_max),durfee_limit);
            std::cout << "Durfee D: " << durfee_limit << '\n';
            std::cout << "Durfee table bytes: " << durfee_table_bytes() << '\n';
            std::cout << "Durfee build seconds: " << std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count() << '\n';
        }
        for (int n = single ? n_max : 1; n <= n_max; ++n)
            for (int m = single ? m_max : 1; m <= m_max; ++m)
            {
                auto ws = solve(n, m);
                std::cout << "n=" << n << ", m=" << m << ": ";
                for (auto &p : ws) std::cout << '(' << p.first << ", " << p.second << ") ";
                std::cout << std::endl;
            }
        if (durfee_limit) std::cout << "Durfee hits: " << durfee_table_hits() << '\n';
        if (persist) save_memo(memo_filename());
        const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
        std::cout << "Elapsed: " << seconds << " seconds\n";
        free_memo();
        return 0;
    }
    catch (const std::exception &error)
    {
        std::cerr << "Error: " << error.what() << '\n';
        free_memo();
        return 1;
    }
}
