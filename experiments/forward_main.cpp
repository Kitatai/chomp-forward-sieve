#include "forward_sieve.hpp"
#include <chrono>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

int main(int argc, char **argv)
{
    try
    {
        int height = 0, width = 0;
        bool single = false;
        std::size_t budget = 256 * 1024 * 1024;
        auto positive = [](const char *s) {
            std::size_t end = 0;
            int value = std::stoi(s, &end);
            if (value <= 0 || s[end]) throw std::invalid_argument("Expected a positive integer");
            return value;
        };
        for (int i = 1; i < argc; ++i)
        {
            const std::string arg = argv[i];
            if (arg == "--help")
            {
                std::cout << "Usage: chomp_forward (--max H W | --board H W) [--bitmap-mib MiB]\n"
                             "Experimental single-thread forward sieve; no disk cache or resume.\n"
                             "The default bitmap budget is 256 MiB. Coordinates are zero-based.\n";
                return 0;
            }
            else if ((arg == "--max" || arg == "--board") && i + 2 < argc)
            {
                single = arg == "--board";
                height = positive(argv[++i]); width = positive(argv[++i]);
            }
            else if (arg == "--bitmap-mib" && i + 1 < argc)
            {
                const auto mib = static_cast<std::size_t>(positive(argv[++i]));
                if (mib > std::numeric_limits<std::size_t>::max() / (1024 * 1024))
                    throw std::invalid_argument("Bitmap budget is too large");
                budget = mib * 1024 * 1024;
            }
            else throw std::invalid_argument("Unknown or incomplete option: " + arg);
        }
        const auto start = std::chrono::steady_clock::now();
        ForwardSieve sieve(height,width,budget);
        std::cout << "States: " << sieve.state_count() << ", bitmap bytes: " << sieve.bitmap_bytes() << std::endl;
        sieve.run();
        for (int h = single ? height : 1; h <= height; ++h)
            for (int w = single ? width : 1; w <= width; ++w)
            {
                std::cout << "n=" << h << ", m=" << w << ": ";
                for (auto p : sieve.opening_moves(h,w))
                    std::cout << '(' << p.first << ", " << p.second << ") ";
                std::cout << std::endl;
            }
        std::cout << "P positions: " << sieve.losing_count() << '\n';
        std::cout << "Elapsed: " << std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count() << " seconds\n";
    }
    catch (const std::exception &e) { std::cerr << "Error: " << e.what() << '\n'; return 1; }
}
