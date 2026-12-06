// Algorithm and predecessor/range-marking design reference: George Yancey's
// chomp-fast, Forward Sieve V1 at 5441d3ca283c250b4334b74b203be42690ac7892.
// See README.md: "What comes from chomp-fast" for specific source mappings.
#include "forward_sieve.hpp"
#include "memo_table.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <limits>
#include <ostream>
#include <stdexcept>
#ifdef __linux__
#include <sys/mman.h>
#include <unistd.h>
#endif

ForwardSieve::ForwardSieve(int height, int width, std::size_t bitmap_budget, ForwardSieveOptions options)
    : height_(height), width_(width), options_(options)
{
    if (height < 1 || width < 1 || height > 63 || width > 10000)
        throw std::invalid_argument("Forward sieve requires height in 1..63 and width in 1..10000");
    // Stop while intermediates are bounded: n_choose_k itself can exceed
    // uint128 on rejected very wide inputs.
    uint128_t full_count=1;
    const int k=std::min(height,width);
    for(int i=1;i<=k;++i){
        full_count=full_count*static_cast<unsigned>(height+width-k+i)/static_cast<unsigned>(i);
        if(full_count>std::numeric_limits<uint64_t>::max()-UINT64_C(63))
            throw std::invalid_argument("Forward rank count exceeds 64-bit arithmetic");
    }
    if(full_count>std::numeric_limits<uint64_t>::max()-UINT64_C(63))
        throw std::invalid_argument("Forward rank count exceeds 64-bit arithmetic");
    states_=static_cast<uint64_t>(full_count);
    if (options_.tail_rows > 4)
        throw std::invalid_argument("Decode tail rows must be between zero and four");
    const uint64_t completion_count = static_cast<uint64_t>(n_choose_k(height + width - 1,height - 1));
    if (options_.projected && width>255)
        throw std::invalid_argument("Projected byte completions require width <=255");
    if (options_.projected && completion_count > options_.completion_table_bytes)
        throw std::invalid_argument("Projected completion table exceeds its separate memory budget");
    if (options_.opening_height < 0 || options_.opening_width < 0 ||
        options_.opening_height > height || options_.opening_width > width ||
        bool(options_.opening_height) != bool(options_.opening_width))
        throw std::invalid_argument("Invalid opening capture bounds");
    if (options_.streaming && (!options_.absorption_mask || options_.projected))
        throw std::invalid_argument("Streaming requires absorption mode");
    if (options_.retain_checkpoint && !uses_deferred_absorption())
        throw std::invalid_argument("Checkpoint retention requires deferred streaming");
    const uint64_t working_states = options_.retain_checkpoint ? completion_count : options_.streaming
        ? (width > 1 ? static_cast<uint64_t>(n_choose_k(height+width-2,height-1)) : 0)
        : states_;
    const uint64_t words = (working_states + 63) / 64;
    if (words > std::numeric_limits<std::size_t>::max() / sizeof(uint64_t) ||
        words > bitmap_budget / sizeof(uint64_t))
        throw std::invalid_argument("Forward bitmap exceeds the requested memory budget");
    bytes_ = static_cast<std::size_t>(words) * sizeof(uint64_t);
    absorption_enabled_ = options_.absorption_mask && !options_.projected;
    uint64_t absorption_words = 0;
    if (absorption_enabled_)
    {
        absorption_words = (completion_count+63)/64+1;
        if (absorption_words > std::numeric_limits<std::size_t>::max()/sizeof(uint64_t))
            throw std::invalid_argument("Absorption bitmap exceeds the address space");
        absorption_bytes_=static_cast<std::size_t>(absorption_words)*sizeof(uint64_t);
    }
    if (uses_deferred_absorption())
    {
        const uint64_t arena_words=std::max(absorption_words,2*words);
        if(arena_words>std::numeric_limits<std::size_t>::max()/sizeof(uint64_t))
            throw std::invalid_argument("Shared bitmap arena exceeds the address space");
        arena_bytes_=static_cast<std::size_t>(arena_words)*sizeof(uint64_t);
        bitmap_.reset(static_cast<uint64_t*>(std::calloc(static_cast<std::size_t>(arena_words),sizeof(uint64_t))));
        if(!bitmap_)throw std::bad_alloc();
        completion_marks_=bitmap_.get();
        marks_=bitmap_.get()+words;
    }
    else
    {
        if(words){
            bitmap_.reset(static_cast<uint64_t*>(std::calloc(static_cast<std::size_t>(words),sizeof(uint64_t))));
            if(!bitmap_)throw std::bad_alloc();
        }
        marks_=bitmap_.get();
        if(absorption_words){
            completed_tails_.reset(static_cast<uint64_t*>(std::calloc(static_cast<std::size_t>(absorption_words),sizeof(uint64_t))));
            if(!completed_tails_)throw std::bad_alloc();
            completion_marks_=completed_tails_.get();
        }
    }
    if (options_.streaming) streamed_openings_.resize((height+1)*(width+1));
#ifdef __linux__
    // Advice only: the kernel may decline huge pages. Align inward so no
    // page outside the calloc allocation is affected; zero-page laziness stays.
    if (options_.huge_pages)
    {
        const long page = sysconf(_SC_PAGESIZE);
        auto advise = [page](uint64_t *memory,std::size_t bytes) {
            if (page <= 0 || bytes < 32*1024*1024) return false;
            const uintptr_t mask = static_cast<uintptr_t>(page)-1;
            const uintptr_t begin = (reinterpret_cast<uintptr_t>(memory)+mask)&~mask;
            const uintptr_t end = (reinterpret_cast<uintptr_t>(memory)+bytes)&~mask;
            return end > begin && madvise(reinterpret_cast<void*>(begin),end-begin,MADV_HUGEPAGE)==0;
        };
        huge_page_advice_ = advise(bitmap_.get(),arena_bytes_ ? arena_bytes_ : bytes_);
        if (options_.streaming && absorption_enabled_ && !uses_deferred_absorption())
            huge_page_advice_ = advise(completed_tails_.get(),absorption_bytes_) || huge_page_advice_;
    }
#endif
    source_.resize(height);
    terms_.assign(height, std::vector<uint64_t>(width + 2));
    for (int row = 0; row < height; ++row)
        for (int length = 0; length <= width + 1; ++length)
            terms_[row][length] = static_cast<uint64_t>(n_choose_k(height - row - 1 + length, height - row));
    if (options_.projected) completion_.resize(completion_count);
    tail_rows_ = (options_.projected || width_>255) ? 0 : std::min<unsigned>(height_,options_.tail_rows);
    while (tail_rows_ && n_choose_k(width_ + tail_rows_,tail_rows_) > options_.decode_table_bytes / sizeof(uint32_t))
        --tail_rows_;
    tail_start_ = height_ - tail_rows_;
    if (tail_rows_)
    {
        tail_decode_.resize(static_cast<std::size_t>(n_choose_k(width_ + tail_rows_,tail_rows_)));
        auto fill = [&](auto &&self, int row, int cap, uint64_t value, uint32_t packed) -> void
        {
            if (row == height_) { tail_decode_[value] = packed; return; }
            for (int length = 0; length <= cap; ++length)
                self(self,row + 1,length,value + terms_[row][length],packed | (uint32_t(length) << ((row - tail_start_) * 8)));
        };
        fill(fill,tail_start_,width_,0,0);
    }

}

void ForwardSieve::decode(uint64_t value)
{
    // With no table, retain the original binary decoder for ablation and
    // configurations whose lookup-table budget is zero.
    if (!tail_rows_)
    {
        int cap = width_;
        for (int row = 0; row < height_; ++row)
        {
            int low = 0, high = cap;
            while (low < high)
            {
                const int middle = low + (high - low + 1) / 2;
                if (terms_[row][middle] <= value) low = middle;
                else high = middle - 1;
            }
            cap = source_[row] = low;
            value -= terms_[row][low];
        }
        return;
    }
    // A fixed prefix occupies [base, base + C(cap + tail, tail)). The scan
    // is monotonic, so ranks below its limit can reuse that entire prefix.
    if (!options_.cache_prefix || value >= decode_limit_)
    {
        const uint64_t original = value;
        int cap = width_;
        for (int row = 0; row < tail_start_; ++row)
        {
            const auto &terms = terms_[row];
            const int previous = source_[row];
            if (options_.cache_prefix && previous <= cap && terms[previous] <= value && value < terms[previous + 1])
            {
                cap = previous;
                value -= terms[previous];
                continue;
            }
            int low = 0, high = cap;
            while (low < high)
            {
                const int middle = low + (high - low + 1) / 2;
                if (terms[middle] <= value) low = middle;
                else high = middle - 1;
            }
            cap = source_[row] = low;
            value -= terms[low];
        }
        decode_base_ = original - value;
        decode_limit_ = tail_start_ ? decode_base_ + terms_[tail_start_ - 1][cap + 1] - terms_[tail_start_ - 1][cap] : states_;
        value = original;
    }
    uint32_t packed = tail_decode_[value - decode_base_];
    for (int row = tail_start_; row < height_; ++row)
    {
        source_[row] = packed & 255;
        packed >>= 8;
    }
}

void ForwardSieve::mark_range(uint64_t first, uint64_t last)
{
    const uint64_t a = first / 64, b = last / 64;
    const uint64_t head = ~UINT64_C(0) << (first % 64);
    const uint64_t tail = ~UINT64_C(0) >> (63 - last % 64);
    auto *bits = marks_;
    if (a == b) bits[a] |= head & tail;
    else
    {
        bits[a] |= head;
        std::fill(bits + a + 1, bits + b, ~UINT64_C(0));
        bits[b] |= tail;
    }
}

uint64_t ForwardSieve::boundary_key() const
{
    if(height_+width_>63)throw std::logic_error("Wide shape cannot use a 64-bit boundary key");
    uint64_t result = 0;
    int previous = 0;
    for (int row = height_ - 1; row >= 0; --row)
    {
        const int length = source_[row];
        if (!length) continue;
        const int extra = length - previous;
        result = ((result << extra) | ((UINT64_C(1) << extra) - 1)) << 1;
        previous = length;
    }
    return result;
}

void ForwardSieve::extend(int row, int end, int minimum, int maximum, uint64_t value)
{
    if (row == end)
    {
        marks_[value / 64] |= UINT64_C(1) << (value % 64);
        return;
    }
    // A suffix of zero rows is unrestricted after the first raised row.
    // Its combinatorial ranks fill one interval (hockey-stick identity).
    // A positive plateau does not generally form a contiguous interval.
    if (end == height_ && source_[row] == 0)
    {
        mark_range(value + terms_[row][minimum], value + terms_[row][maximum + 1] - 1);
        return;
    }
    if (row == height_ - 1)
    {
        const uint64_t base = value - terms_[row][source_[row]];
        mark_range(base + minimum, base + maximum);
        return;
    }
    // Every predecessor differs only within one constant-length plateau of
    // the source. Its first changed row is strictly longer; subsequent rows
    // may retain the source length. Nonincreasing order bounds each choice.
    const uint64_t unchanged = value - terms_[row][source_[row]];
    for (int length = minimum; length <= maximum; ++length)
        extend(row + 1, end, source_[row], length, unchanged + terms_[row][length]);
}

void ForwardSieve::propagate(uint64_t value)
{
    // In completion-aware modes, the absorption theorem replaces every
    // first-row inverse extension. Only tail moves need explicit marking.
    for (int row = options_.projected || absorption_enabled_ ? 1 : 0; row < height_; ++row)
    {
        const int ceiling = row == 0 ? width_ : source_[row - 1];
        if (source_[row] == ceiling) continue;
        int end = row + 1;
        while (end < height_ && source_[end] == source_[row]) ++end;
        if (end == row + 1)
        {
            const uint64_t base = value - terms_[row][source_[row]];
            for (int length = source_[row] + 1; length <= ceiling; ++length)
            {
                const uint64_t target = base + terms_[row][length];
                marks_[target / 64] |= UINT64_C(1) << (target % 64);
            }
        }
        else extend(row, end, source_[row] + 1, ceiling, value);
    }
}

void ForwardSieve::run(std::ostream *catalog)
{
    if(catalog && height_+width_>63)
        throw std::invalid_argument("64-bit P catalog requires height + width <= 63");
    if (complete_)
    {
        if (catalog) throw std::logic_error("Catalog export requires a fresh sieve");
        return;
    }
    if (options_.projected)
    {
        run_projected(catalog);
        return;
    }
    if (options_.streaming)
    {
        run_streaming(catalog);
        return;
    }
    if (absorption_enabled_)
    {
        run_absorbing(catalog);
        return;
    }
    const uint64_t words = (states_ + 63) / 64;
    for (uint64_t word = 0; word < words; ++word)
    {
        uint64_t eligible = ~UINT64_C(0);
        if (word == 0) eligible &= ~UINT64_C(1); // The empty board is not playable.
        if (word == words - 1 && states_ % 64)
            eligible &= (UINT64_C(1) << (states_ % 64)) - 1;
        while (uint64_t candidates = eligible & ~marks_[word])
        {
            const unsigned bit = std::countr_zero(candidates);
            const uint64_t value = word * 64 + bit;
            decode(value);
            ++losing_;
            if (catalog)
            {
                const uint64_t key = boundary_key();
                char encoded[8];
                for (unsigned byte = 0; byte < 8; ++byte)
                    encoded[byte] = static_cast<char>((key >> (byte * 8)) & 255);
                catalog->write(encoded, sizeof(encoded));
                if (!*catalog) throw std::runtime_error("Cannot write P-position catalog");
            }
            // Every predecessor has strictly larger rank. Changes to the
            // current word must be observed before choosing the next P.
            propagate(value);
            if (bit == 63) break;
            eligible &= ~UINT64_C(0) << (bit + 1);
        }
    }
    uint64_t winning_count = 0;
    for (uint64_t word = 0; word < words; ++word)
        winning_count += std::popcount(marks_[word]);
    if (winning_count + losing_ + 1 != states_)
        throw std::runtime_error("Forward sieve coverage check failed");
    complete_ = true;
}

// One-bit consequence of the completion/absorption theorem. See
// docs/absorption-mask.md for the flag and sweep invariants.
void ForwardSieve::mark_completion_range(uint64_t first, uint64_t last)
{
    const uint64_t a = first / 64, b = last / 64;
    const uint64_t head = ~UINT64_C(0) << (first % 64);
    const uint64_t tail = ~UINT64_C(0) >> (63 - last % 64);
    if (a == b) completion_marks_[a] |= head & tail;
    else
    {
        completion_marks_[a] |= head;
        std::fill(completion_marks_ + a + 1,completion_marks_ + b,~UINT64_C(0));
        completion_marks_[b] |= tail;
    }
}

void ForwardSieve::extend_completion(int row, int end, int minimum, int maximum, uint64_t value)
{
    if (row == end)
    {
        completion_marks_[value / 64] |= UINT64_C(1) << (value % 64);
        return;
    }
    const uint64_t base = value - terms_[row][source_[row]];
    if (row == height_ - 1)
    {
        mark_completion_range(base + minimum,base + maximum);
        return;
    }
    for (int length = minimum; length <= maximum; ++length)
        extend_completion(row + 1,end,source_[row],length,base + terms_[row][length]);
}

void ForwardSieve::record_completion(uint64_t value)
{
    const int top = source_[0];
    const uint64_t tail_rank = value - terms_[0][top];
    int end = 1;
    while (end < height_ && source_[end] == top) ++end;
    if (end == 1)
        completion_marks_[tail_rank / 64] |= UINT64_C(1) << (tail_rank % 64);
    else extend_completion(1,end,top,width_,tail_rank);
}

uint64_t ForwardSieve::completion_word(uint64_t first_rank, uint64_t top_base) const
{
    if (first_rank < top_base)
        return completion_marks_[0] << (top_base - first_rank);
    const uint64_t offset = first_rank - top_base, word = offset / 64;
    const unsigned shift = offset % 64;
    uint64_t result = completion_marks_[word] >> shift;
    if (shift) result |= completion_marks_[word + 1] << (64 - shift);
    return result;
}

void ForwardSieve::run_absorbing(std::ostream *catalog)
{
    const uint64_t words = (states_ + 63) / 64;
    int top = 1;
    uint64_t base = terms_[0][top];
    uint64_t limit = top == width_ ? states_ : terms_[0][top + 1];
    uint64_t winning_count = 0;
    for (uint64_t word = 0; word < words; ++word)
    {
        const uint64_t first = word * 64, past = std::min(first + 64,states_);
        uint64_t p_bits = 0;
        while (limit <= first && top < width_)
        {
            ++top;
            base = limit;
            limit = top == width_ ? states_ : terms_[0][top + 1];
        }
        while (base < past)
        {
            const uint64_t begin = std::max(first,base), end = std::min(past,limit);
            uint64_t eligible = (~UINT64_C(0) << (begin - first)) & (~UINT64_C(0) >> (64 - (end - first)));
            while (eligible)
            {
                const uint64_t known = eligible & (marks_[word] | completion_word(first,base));
                winning_count += std::popcount(known);
                eligible &= ~known;
                if (!eligible) break;
                const unsigned bit = std::countr_zero(eligible);
                const uint64_t value = first + bit;
                eligible &= ~(UINT64_C(1) << bit);
                p_bits |= UINT64_C(1) << bit;
                decode(value);
                ++losing_;
                if (catalog)
                {
                    const uint64_t key = boundary_key();
                    char encoded[8];
                    for (unsigned byte = 0; byte < 8; ++byte) encoded[byte] = static_cast<char>((key >> (byte * 8)) & 255);
                    catalog->write(encoded,sizeof(encoded));
                    if (!*catalog) throw std::runtime_error("Cannot write catalog");
                }
                record_completion(value);
                propagate(value);
            }
            if (limit >= past) break;
            ++top;
            base = limit;
            limit = top == width_ ? states_ : terms_[0][top + 1];
        }
        // No later inverse move reaches this word: ranks strictly increase.
        // Retain its P bits in place instead of allocating another full bitmap.
        marks_[word] = p_bits;
    }
    if (winning_count + losing_ + 1 != states_) throw std::runtime_error("Coverage failed");
    uint64_t check = 0;
    for (uint64_t word = 0; word < words; ++word) check += std::popcount(marks_[word]);
    if (check != losing_) throw std::runtime_error("P bitmap count failed");
    // Numeric completion values are never stored. The flag bitmap is needed
    // only while sweeping; post-run queries use the finished P bitmap.
    completed_tails_.reset();
    completion_marks_=nullptr;
    complete_ = true;
}

// Tail inverse moves leave row zero unchanged. Thus all ordinary marks stay
// within the current top-length block. No completed P bitmap is needed for
// catalog output and rectangle opening queries; only their summaries survive.
void ForwardSieve::capture_opening()
{
    if (options_.opening_width && source_[0] != options_.opening_width) return;
    if (options_.opening_height &&
        (!source_[options_.opening_height-1] ||
         (options_.opening_height < height_ && source_[options_.opening_height]))) return;
    int split = 1;
    while (split < height_ && source_[split] == source_[0]) ++split;
    if (split == height_ || !source_[split]) return;
    const int column = source_[split];
    int h = split + 1;
    while (h < height_ && source_[h] == column) ++h;
    if (h < height_ && source_[h]) return;
    streamed_openings_[h*(width_+1)+source_[0]].emplace_back(split,column);
}

// Append disjoint copies of suffixes of the old mask. All source bits are
// below old_count, while targets are at or above it, even in a shared word.
void ForwardSieve::copy_completion_bits(uint64_t source, uint64_t target, uint64_t count)
{
    auto *bits=completion_marks_;
    while(count)
    {
        const unsigned out_shift=target%64, in_shift=source%64;
        const unsigned n=static_cast<unsigned>(std::min<uint64_t>(count,64-out_shift));
        uint64_t value=bits[source/64]>>in_shift;
        if(in_shift)value|=bits[source/64+1]<<(64-in_shift);
        const uint64_t low=n==64 ? ~UINT64_C(0) : (UINT64_C(1)<<n)-1;
        const uint64_t mask=low<<out_shift;
        bits[target/64]=(bits[target/64]&~mask)|((value&low)<<out_shift);
        source+=n;target+=n;count-=n;
    }
}

void ForwardSieve::grow_completion_mask(int top, uint64_t count)
{
    const uint64_t old_count=static_cast<uint64_t>(n_choose_k(height_+top-2,height_-1));
    uint64_t target=old_count;
    for(int plateau=1;plateau<height_;++plateau)
    {
        const int suffix=height_-1-plateau;
        const uint64_t length=static_cast<uint64_t>(n_choose_k(top-1+suffix,suffix));
        copy_completion_bits(old_count-length,target,length);
        target+=length;
    }
    if(target!=count)throw std::runtime_error("Deferred mask growth coverage failed");
}

void ForwardSieve::run_streaming(std::ostream *catalog)
{
    uint64_t winning_count = 0, previous_words = 0;
    std::array<char,64*1024> output;
    std::size_t output_used=0;
    catalog_buffer_bytes_=catalog ? output.size() : 0;
    auto flush_output = [&] {
        if (!output_used) return;
        catalog->write(output.data(),static_cast<std::streamsize>(output_used));
        if (!*catalog) throw std::runtime_error("Cannot write P-position catalog");
        output_used=0;
    };
    for (int top=1; top<=width_; ++top)
    {
        const uint64_t base = terms_[0][top];
        const uint64_t limit = top == width_ ? states_ : terms_[0][top+1];
        const uint64_t count = limit-base, words = (count+63)/64;
        const bool final = top == width_ && !options_.retain_checkpoint;
        if(uses_deferred_absorption())
        {
            // Expanding the mask may overwrite the dead previous work area.
            // Its source is confined to the old mask prefix, so this is safe.
            if(top>1)grow_completion_mask(top,count);
            marks_=final ? completion_marks_ : completion_marks_+words;
            if(!final)
            {
                // Place work immediately after the live mask. Only its overlap
                // with the old work can be dirty; the new suffix is calloc-zero.
                if(2*previous_words>words)
                    std::fill_n(marks_,2*previous_words-words,UINT64_C(0));
                previous_words=words;
            }
        }
        else if(final)
        {
            bitmap_.reset();
            marks_=completion_marks_;
        }
        else
        {
            std::fill_n(marks_,previous_words,UINT64_C(0));
            previous_words=words;
        }
        {
            for (uint64_t word=0; word<words; ++word)
            {
                const uint64_t first=word*64;
                uint64_t eligible = ~UINT64_C(0);
                if (count-first<64) eligible >>= 64-(count-first);
                // In this block newly completed valid tails are exactly the
                // consumed P itself. Future aliases lie beyond this block.
                const uint64_t absorbed = final ? 0 : completion_marks_[word];
                while (eligible)
                {
                    const uint64_t known=eligible&(marks_[word]|absorbed);
                    winning_count+=std::popcount(known);eligible&=~known;
                    if (!eligible) break;
                    const unsigned bit=std::countr_zero(eligible);
                    const uint64_t value=base+first+bit;
                    eligible &= ~(UINT64_C(1)<<bit);
                    decode(value);++losing_;
                    capture_opening();
                    if (catalog) {
                        const uint64_t key=boundary_key();
                        for(unsigned byte=0;byte<8;++byte) output[output_used+byte]=static_cast<char>((key>>(byte*8))&255);
                        output_used+=8;
                        if(output_used==output.size()) flush_output();
                    }
                    if (!final) {
                        if(uses_deferred_absorption()) completion_marks_[word]|=UINT64_C(1)<<bit;
                        else record_completion(value);
                    }
                    // Tail-only propagation accepts the block-local rank;
                    // its binomial terms are independent of the first row.
                    propagate(first+bit);
                }
            }
        }
        if(final) marks_ = nullptr;
        // A width slice is now fully classified. Diagnostic events are not
        // final job output and are never admitted by the campaign parser.
        if(options_.progress)for(int h=2;h<=height_;++h){
            auto moves=streamed_openings_[h*(width_+1)+top];
            if(moves.size()<2)continue;
            std::sort(moves.begin(),moves.end());
            *options_.progress << "Multiple-openings: {\"height\":" << h
                << ",\"width\":" << top << ",\"moves\":[";
            for(std::size_t i=0;i<moves.size();++i){
                if(i)*options_.progress << ',';
                *options_.progress << '[' << moves[i].first << ',' << moves[i].second << ']';
            }
            *options_.progress << "]}" << std::endl;
        }
        if(options_.progress)
            *options_.progress << "Progress: top=" << top << '/' << width_
                << " classified=" << limit-1 << '/' << states_-1
                << " P=" << losing_ << std::endl;
    }
    flush_output();
    if(winning_count+losing_+1!=states_) throw std::runtime_error("Streaming coverage failed");
    completed_tails_.reset();
    if(uses_deferred_absorption() && !options_.retain_checkpoint)bitmap_.reset();
    if(!options_.retain_checkpoint)completion_marks_=nullptr;
    complete_=true;
}

// Proof and recurrence: docs/completion-theorem.md. This changes processing
// order, not game rules. It intentionally retains the faster default engine.
void ForwardSieve::run_projected(std::ostream *catalog)
{
    std::vector<std::vector<uint64_t>> buckets(catalog ? width_ + 1 : 0);
    for (uint64_t index = 0; index < completion_.size(); ++index)
    {
        int minimum = 1;
        if (index)
        {
            // Lexicographic row profiles have consecutive combinatorial ranks.
            int row = height_ - 1;
            while (row > 1 && source_[row] == source_[row - 1]) --row;
            ++source_[row];
            std::fill(source_.begin() + row + 1,source_.end(),0);
            minimum = source_[1];
            uint64_t difference = 0;
            for (int r = 1; r < height_ && source_[r] == minimum; ++r)
                difference += terms_[r][minimum] - terms_[r][minimum - 1];
            const int prior = completion_[index - difference];
            if (prior < minimum)
            {
                completion_[index] = prior;
                ++absorbed_tails_;
                continue;
            }
        }
        int p = minimum;
        for (; p <= width_; ++p)
        {
            ++projected_probes_;
            const uint64_t position = terms_[0][p] + index;
            if (!((marks_[position / 64] >> (position % 64)) & 1)) break;
        }
        completion_[index] = static_cast<uint8_t>(p);
        if (p <= width_)
        {
            source_[0] = p;
            ++losing_;
            if (catalog) buckets[p].push_back(boundary_key());
            propagate(terms_[0][p] + index);
        }
    }
    // Within a first-row bucket, increasing tail rank is increasing full rank.
    // This restores the reference catalog order without sorting entries.
    if (catalog)
    {
        for (const auto &bucket : buckets)
        {
            catalog_buffer_bytes_ += bucket.capacity() * sizeof(uint64_t);
            if (bucket.empty()) continue;
            if constexpr (std::endian::native == std::endian::little)
                catalog->write(reinterpret_cast<const char *>(bucket.data()),bucket.size() * sizeof(uint64_t));
            else
                for (uint64_t key : bucket)
                {
                    char encoded[8];
                    for (unsigned byte = 0; byte < 8; ++byte)
                        encoded[byte] = static_cast<char>((key >> (byte * 8)) & 255);
                    catalog->write(encoded,sizeof(encoded));
                }
            if (!*catalog) throw std::runtime_error("Cannot write P-position catalog");
        }
    }
    complete_ = true;
}

unsigned ForwardSieve::completion_value(const std::vector<int> &tail) const
{
    if (!complete_ || !options_.projected)
        throw std::logic_error("Completion values require a completed projected sieve");
    if (tail.size() >= static_cast<std::size_t>(height_))
        throw std::invalid_argument("Tail exceeds configured height");
    uint64_t index = 0;
    int previous = width_;
    for (std::size_t row = 0; row < tail.size(); ++row)
    {
        if (tail[row] < 0 || tail[row] > previous)
            throw std::invalid_argument("Tail is not a bounded Ferrers profile");
        previous = tail[row];
        index += terms_[row + 1][tail[row]];
    }
    return completion_[index];
}

uint64_t ForwardSieve::rank(const std::vector<int> &rows) const
{
    if (rows.empty() || rows.size() > static_cast<std::size_t>(height_) || rows[0] < 1)
        throw std::invalid_argument("Expected a nonempty Ferrers diagram within sieve bounds");
    uint64_t value = 0;
    int previous = width_;
    for (std::size_t row = 0; row < rows.size(); ++row)
    {
        if (rows[row] < 0 || rows[row] > previous)
            throw std::invalid_argument("Row lengths must be nonincreasing and within sieve bounds");
        previous = rows[row];
        value += terms_[row][rows[row]];
    }
    return value;
}

bool ForwardSieve::winning(const std::vector<int> &rows) const
{
    if (!complete_) throw std::logic_error("Run the sieve before querying positions");
    if (options_.streaming) throw std::logic_error("Streaming mode retains opening answers, not arbitrary positions");
    const uint64_t value = rank(rows);
    if (options_.projected)
    {
        const uint64_t tail_rank = value - terms_[0][rows[0]];
        return completion_[tail_rank] != rows[0];
    }
    const bool bit = (marks_[value / 64] >> (value % 64)) & 1;
    return absorption_enabled_ ? !bit : bit;
}

std::vector<std::pair<int,int>> ForwardSieve::opening_moves(int height, int width) const
{
    if (!complete_) throw std::logic_error("Run the sieve before querying positions");
    if (height < 1 || width < 1 || height > height_ || width > width_)
        throw std::invalid_argument("Rectangle exceeds sieve bounds");
    if (options_.streaming && options_.opening_height &&
        (height != options_.opening_height || width != options_.opening_width))
        throw std::logic_error("Streaming retained only the requested opening");
    opening_probes_ = 0;
    if (height == 1 && width == 1) return {};
    if (height == 1) return {{0,1}};
    if (width == 1) return {{1,0}};
    if (options_.streaming) {
        auto moves = streamed_openings_[height*(width_+1)+width];
        std::sort(moves.begin(),moves.end());
        return moves;
    }
    std::vector<std::pair<int,int>> moves;
    std::vector<int> rows(height, width);
    int column_limit = width;
    // A boundary bite leaves a nontrivial rectangle, hence cannot win.
    // Winning bites form an antichain: after (row,column) wins, all later
    // winning rows must use a strictly smaller column.
    for (int row = 1; row < height; ++row)
        for (int column = column_limit - 1; column >= 1; --column)
        {
            if (row == 0 && column == 0) continue;
            std::fill(rows.begin(), rows.end(), width);
            std::fill(rows.begin() + row, rows.end(), column);
            ++opening_probes_;
            if (!winning(rows))
            {
                moves.emplace_back(row,column);
                column_limit = column;
                break;
            }
        }
    return moves;
}
