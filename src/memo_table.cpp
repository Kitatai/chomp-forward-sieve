#include "memo_table.hpp"
#include <iostream>
#include <fstream>
#include <filesystem>
#include <cstring>
#include <stdexcept>
#include <cstdlib>
#include <vector>
#include <limits>

uint8_t *memo = nullptr;
namespace {
struct Entry { uint128_t key; uint8_t state; };
std::vector<Entry> cache;
std::size_t cache_mask = 0;
std::size_t cache_slot(uint128_t key)
{
    uint64_t x = static_cast<uint64_t>(key) ^ static_cast<uint64_t>(key >> 64);
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return (x ^ (x >> 31)) & cache_mask;
}
}

void free_memo()
{
    std::free(memo);
    memo = nullptr;
    std::vector<Entry>().swap(cache);
    cache_mask = 0;
}

void init_memo(std::size_t budget_bytes)
{
    free_memo();
    if (budget_bytes)
    {
        if (budget_bytes < sizeof(Entry))
            throw std::invalid_argument("Memo budget is too small");
        std::size_t count = 1;
        while (count <= budget_bytes / sizeof(Entry) / 2)
            count *= 2;
        cache.resize(count);
        cache_mask = count - 1;
    }
    else
    {
        if (MEMO_BYTES > std::numeric_limits<std::size_t>::max())
            throw std::runtime_error("Dense memo table exceeds the address space");
        // calloc lets the OS provide untouched zero pages on demand.
        memo = static_cast<uint8_t *>(std::calloc(static_cast<std::size_t>(MEMO_BYTES), 1));
        if (!memo)
            throw std::bad_alloc();
    }
}

std::size_t allocated_memo_bytes()
{
    return cache.empty() ? static_cast<std::size_t>(MEMO_BYTES) : cache.size() * sizeof(Entry);
}

uint8_t get_state(uint128_t key)
{
    if (!cache.empty())
    {
        const auto &entry = cache[cache_slot(key)];
        return entry.key == key ? entry.state : 0;
    }
    uint128_t bit = key * STATE_BITS;
    uint128_t idx = bit >> 3; // ÷8 → バイト位置
    uint8_t off = bit & 7;    // %8 → ビットオフセット
    return (memo[idx] >> off) & 0x3;
}

void set_state(uint128_t key, uint8_t v)
{
    if (!cache.empty())
    {
        cache[cache_slot(key)] = {key, v};
        return;
    }
    uint128_t bit = key * STATE_BITS;
    uint128_t idx = bit >> 3;
    uint8_t off = bit & 7;
    // 2 ビットだけクリアして新しい値をセット
    memo[idx] &= ~(0x3u << off);
    memo[idx] |= ((v & 0x3u) << off);
}

void load_memo(const std::string &path)
{
    if (!cache.empty())
        throw std::logic_error("Bounded caches do not support memo files");
    if (!std::filesystem::exists(path))
        return;
    if (std::filesystem::file_size(path) != MEMO_BYTES)
        throw std::runtime_error("Memo file has an unexpected size: " + path);
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs)
    {
        throw std::runtime_error("Cannot open memo file: " + path);
    }
    ifs.read(reinterpret_cast<char *>(memo), MEMO_BYTES);
    if (!ifs)
        throw std::runtime_error("Cannot read memo file: " + path);
}

void save_memo(const std::string &path)
{
    if (!cache.empty())
        throw std::logic_error("Bounded caches do not support memo files");
    const std::string temporary = path + ".tmp";
    std::ofstream ofs(temporary, std::ios::binary | std::ios::trunc);
    if (!ofs)
    {
        throw std::runtime_error("Cannot create memo file: " + temporary);
    }
    ofs.write(reinterpret_cast<const char *>(memo), MEMO_BYTES);
    ofs.flush();
    if (!ofs)
        throw std::runtime_error("Cannot write memo file: " + temporary);
    ofs.close();
    if (!ofs)
        throw std::runtime_error("Cannot close memo file: " + temporary);
    std::filesystem::rename(temporary, path);
}

std::string memo_filename()
{
    return std::string{"memo_"} + std::to_string(N_GRID_SIZE) + "x" + std::to_string(M_GRID_SIZE) + ".bin";
}
