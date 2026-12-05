#include "forward_sieve.hpp"
#include <chrono>
#include <iostream>
#include <fstream>
#include <filesystem>
#include <limits>
#include <stdexcept>
#include <string>

int main(int argc, char **argv)
{
    try
    {
        int height = 0, width = 0;
        bool single = false, explicit_mode = false;
        ForwardSieveOptions options;
        std::string catalog_path;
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
                std::cout << "Usage: chomp_forward (--max H W | --board H W) [--bitmap-mib MiB] [--catalog NEW_FILE]\n"
                             "                     [--decode-tail 0..4] [--no-prefix-cache] [--no-huge-pages] [--no-absorption-mask]\n"
                             "                     [--streaming | --retain-positions | --projected] [--completion-mib MiB]\n"
                             "                     [--deferred-absorption | --eager-absorption] [--progress]\n"
                             "Single-thread forward sieve; streaming by default; optional raw P catalog; no resume.\n"
                             "Rank-only solving accepts wide boards when the rank fits 64 bits; catalog export requires H+W<=63.\n"
                             "The work-bitmap budget is 256 MiB; absorption storage is additional.\n"
                             "Use --retain-positions for the full bitmap, --no-absorption-mask for legacy. Coordinates are zero-based.\n";
                return 0;
            }
            else if ((arg == "--max" || arg == "--board") && i + 2 < argc)
            {
                single = arg == "--board";
                height = positive(argv[++i]); width = positive(argv[++i]);
            }
            else if (arg == "--progress") options.progress=&std::cerr;
            else if (arg == "--eager-absorption") options.deferred_absorption=false;
            else if (arg == "--deferred-absorption") options.deferred_absorption=true;
            else if (arg == "--streaming") {options.streaming = true;explicit_mode=true;}
            else if (arg == "--retain-positions") {options.streaming = false;explicit_mode=true;}
            else if (arg == "--no-absorption-mask") options.absorption_mask = false;
            else if (arg == "--projected") options.projected = true;
            else if (arg == "--completion-mib" && i + 1 < argc)
            {
                const auto mib = static_cast<std::size_t>(positive(argv[++i]));
                if (mib > std::numeric_limits<std::size_t>::max() / (1024 * 1024))
                    throw std::invalid_argument("Completion budget is too large");
                options.completion_table_bytes = mib * 1024 * 1024;
            }
            else if (arg == "--decode-tail" && i + 1 < argc)
            {
                std::size_t end = 0;
                const std::string text = argv[++i];
                const int count = std::stoi(text,&end);
                if (end != text.size() || count < 0 || count > 4)
                    throw std::invalid_argument("Decode tail rows must be between zero and four");
                options.tail_rows = static_cast<unsigned>(count);
            }
            else if (arg == "--no-prefix-cache") options.cache_prefix = false;
            else if (arg == "--no-huge-pages") options.huge_pages = false;
            else if (arg == "--catalog" && i + 1 < argc)
                catalog_path = argv[++i];
            else if (arg == "--bitmap-mib" && i + 1 < argc)
            {
                const auto mib = static_cast<std::size_t>(positive(argv[++i]));
                if (mib > std::numeric_limits<std::size_t>::max() / (1024 * 1024))
                    throw std::invalid_argument("Bitmap budget is too large");
                budget = mib * 1024 * 1024;
            }
            else throw std::invalid_argument("Unknown or incomplete option: " + arg);
        }
        if (!explicit_mode) options.streaming=options.absorption_mask && !options.projected;
        if (options.streaming && single) {
            options.opening_height=height; options.opening_width=width;
        }
        if(!catalog_path.empty() && int64_t(height)+width>63)
            throw std::invalid_argument("64-bit P catalog requires height + width <= 63; omit --catalog for wider rank-only solving");
        const auto start = std::chrono::steady_clock::now();
        ForwardSieve sieve(height,width,budget,options);
        std::cout << "States: " << sieve.state_count() << ", bitmap bytes: " << sieve.bitmap_bytes() << std::endl;
        std::cout << "Decode tail rows: " << sieve.decode_tail_rows()
                  << ", decode table bytes: " << sieve.decode_table_bytes()
                  << ", huge-page advice: " << (sieve.huge_page_advice() ? "accepted" : "inactive") << std::endl;
        std::cout << "Absorption bitmap bytes: " << sieve.absorption_mask_bytes() << std::endl;
        std::cout << "Peak bitmap arena bytes: " << sieve.peak_bitmap_bytes() << std::endl;
        if (options.projected)
            std::cout << "Completion table bytes: " << sieve.completion_table_bytes() << std::endl;
        std::ofstream catalog;
        if (!catalog_path.empty())
        {
            if (std::filesystem::exists(catalog_path))
                throw std::invalid_argument("Catalog output already exists; use a new filename");
            catalog.open(catalog_path, std::ios::binary);
            if (!catalog) throw std::runtime_error("Cannot create catalog output");
        }
        sieve.run(catalog_path.empty() ? nullptr : &catalog);
        if (!catalog_path.empty())
        {
            catalog.close();
            if (!catalog) throw std::runtime_error("Cannot finish catalog output");
        }
        uint64_t opening_probes = 0;
        for (int h = single ? height : 1; h <= height; ++h)
            for (int w = single ? width : 1; w <= width; ++w)
            {
                std::cout << "n=" << h << ", m=" << w << ": ";
                for (auto p : sieve.opening_moves(h,w))
                    std::cout << '(' << p.first << ", " << p.second << ") ";
                opening_probes += sieve.last_opening_probes();
                std::cout << std::endl;
            }
        std::cout << "Opening candidate probes: " << opening_probes << '\n';
        if (options.projected)
            std::cout << "Absorbed tails: " << sieve.absorbed_tails()
                      << ", projected candidate probes: " << sieve.projected_candidate_probes()
                      << ", catalog buffer bytes: " << sieve.catalog_buffer_bytes() << '\n';
        std::cout << "P positions: " << sieve.losing_count() << '\n';
        std::cout << "Elapsed: " << std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count() << " seconds\n";
    }
    catch (const std::exception &e) { std::cerr << "Error: " << e.what() << '\n'; return 1; }
}
