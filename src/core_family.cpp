#include "core_family.hpp"
#include "memo_table.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <map>
#include <ostream>
#include <stdexcept>
#include <set>
#include <limits>

namespace {
struct PeriodEntry { std::vector<int> rows; std::vector<int> offsets; };
struct PeriodCertificate { int onset, period; std::vector<PeriodEntry> entries; };
#include "core_period_data.inc"

// Uncapped independent completion recurrence, used only to verify the small
// compiled certificates. Board-table saturation must never enter this proof.
int exact_completion(const std::vector<int> &tail,std::map<std::vector<int>,int> &memo)
{
    if (tail.empty()) return 1;
    if (auto it=memo.find(tail); it!=memo.end()) return it->second;
    auto clipped=tail;
    for (auto &x:clipped) x=std::min(x,tail[0]-1);
    while (!clipped.empty() && !clipped.back()) clipped.pop_back();
    int value=exact_completion(clipped,memo);
    if (value<tail[0]) return memo[tail]=value;
    std::set<int> options;
    for (unsigned i=0;i<tail.size();++i)
        for (int j=0;j<tail[i];++j) {
            auto child=tail;
            for (unsigned r=i;r<child.size();++r) child[r]=std::min(child[r],j);
            while (!child.empty() && !child.back()) child.pop_back();
            options.insert(exact_completion(child,memo));
        }
    value=1; while (options.count(value)) ++value;
    return memo[tail]=value;
}
void verify_certificates()
{
    static const bool verified=[] {
        std::map<std::vector<int>,int> memo;
        for (const auto &cert:period_certificates()) {
            std::set<std::vector<int>> closure;
            for (const auto &entry:cert.entries) closure.insert(entry.rows);
            for (const auto &entry:cert.entries) {
                const auto &a=entry.rows; int d=0;
                for (int x:a) { if (x<2) throw std::logic_error("Bad certificate core"); d+=x-1; }
                if (!std::is_sorted(a.begin(),a.end(),std::greater<int>()) ||
                    cert.period<=0 || int(entry.offsets.size())!=cert.period ||
                    cert.onset < int(a.size())+2*d+2)
                    throw std::logic_error("Bad certificate threshold");
                for (unsigned i=0;i<a.size();++i)
                    for (int j=1;j<a[i];++j) {
                        auto child=a;
                        for (unsigned r=i;r<child.size();++r) child[r]=std::min(child[r],j);
                        while (!child.empty() && child.back()==1) child.pop_back();
                        if (!closure.count(child)) throw std::logic_error("Certificate closure missing");
                    }
                auto history=[&](int h) {
                    std::set<int> result;
                    for (int j=a.size();j<h;++j) {
                        auto tail=a; tail.resize(j,1);
                        const int offset=exact_completion(tail,memo)-h;
                        if (offset>=1-d && offset<=d) result.insert(offset);
                    }
                    return result;
                };
                if (history(cert.onset)!=history(cert.onset+cert.period))
                    throw std::logic_error("Joint certificate state does not repeat");
                for (int k=0;k<cert.period;++k) {
                    auto tail=a; tail.resize(cert.onset+k,1);
                    if (exact_completion(tail,memo)-(cert.onset+k)!=entry.offsets[k])
                        throw std::logic_error("Certificate offset mismatch");
                }
            }
        }
        return true;
    }();
    (void)verified;
}
}
CoreFamilySolver::CoreFamilySolver(int height,int width,std::size_t budget,bool periods)
    :height_(height),width_(width),tail_rows_(0),periods_(periods)
{
    if (height<1 || width<1 || height>62 || width>62 || height+width>63)
        throw std::invalid_argument("Core families require positive dimensions with sum <=63");
    tail_rows_=height-1;
    const auto count=static_cast<uint64_t>(n_choose_k(height+width-1,height-1));
    if (count>budget || count>std::numeric_limits<std::size_t>::max())
        throw std::invalid_argument("Core completion table exceeds budget");
    states_=static_cast<uint64_t>(n_choose_k(height+width,height));
    values_.resize(count);
    terms_.assign(tail_rows_,std::vector<uint64_t>(width+1));
    for (int row=0;row<tail_rows_;++row)
        for (int x=0;x<=width;++x)
            terms_[row][x]=static_cast<uint64_t>(n_choose_k(tail_rows_-row-1+x,tail_rows_-row));
    core_.reserve(tail_rows_);
    child_scratch_.reserve(tail_rows_*width_);
    if (periods_) verify_certificates();
}
uint64_t CoreFamilySolver::tail_rank(const std::vector<int> &tail) const
{
    if (int(tail.size())>tail_rows_) throw std::invalid_argument("Too many tail rows");
    uint64_t rank=0;int cap=width_;
    for (unsigned i=0;i<tail.size();++i) {
        if (tail[i]<1 || tail[i]>cap) throw std::invalid_argument("Invalid Ferrers tail");
        cap=tail[i]; rank+=terms_[i][cap];
    }
    return rank;
}
void CoreFamilySolver::visit(uint64_t base)
{
    ++families_;
    const int r=core_.size();
    // All positive-length core bites have lexicographically smaller cores.
    // Precompute each child's base once; appending ones adds exactly one/rank.
    auto &children=child_scratch_;
    children.clear();
    uint64_t fixed=0,prefix=0;
    Child clipped{};
    if (r) {
        for (int i=0;i<r;++i) {
            const unsigned v=values_[prefix];
            if (v && v<=unsigned(width_)) fixed|=uint64_t(1)<<(v-1);
            for (int j=1;j<core_[i];++j) {
                uint64_t child_base=prefix; int child_rows=i;
                if (j>=2) for (int k=i;k<r;++k) {
                    child_base+=terms_[k][std::min(core_[k],j)]; ++child_rows;
                }
                children.push_back({child_base,child_rows});
                if (i==0 && j==core_[0]-1) clipped={child_base,child_rows};
            }
            prefix+=terms_[i][core_[i]];
        }

    }
    const PeriodCertificate *certificate=nullptr; const PeriodEntry *entry=nullptr;
    if (periods_ && r<=3 && (!r || core_[0]<=4))
        for (const auto &c:period_certificates()) for (const auto &e:c.entries)
            if (e.rows==core_) { certificate=&c; entry=&e; break; }
    uint64_t prior_mask=0;
    for (int h=r;h<=tail_rows_;++h) {
        int value;
        if (!r) value=std::min(h+1,width_+1);
        else if (entry && h>=certificate->onset) {
            value=std::min(h+entry->offsets[(h-certificate->onset)%certificate->period],width_+1);
            ++periodic_values_;
        } else {
            const int absorption=values_[clipped.base+h-clipped.rows];
            if (absorption<core_[0]) value=absorption;
            else {
                uint64_t forbidden=fixed|prior_mask;
                for (const auto &child:children) {
                    const unsigned v=values_[child.base+h-child.rows];
                    if (v && v<=unsigned(width_)) forbidden|=uint64_t(1)<<(v-1);
                }
                child_probes_+=children.size();
                value=std::min<int>(std::countr_one(forbidden)+1,width_+1);
            }
        }
        values_[base+h-r]=static_cast<uint8_t>(value);
        if (value<=width_) {
            prior_mask|=uint64_t(1)<<(value-1);
            if (!r || value>=core_[0]) ++losing_;
        }
    }
    if (r==tail_rows_) return;
    const int cap=r?core_.back():width_;
    for (int x=2;x<=cap;++x) {
        core_.push_back(x);visit(base+terms_[r][x]);core_.pop_back();
    }
}
uint64_t CoreFamilySolver::boundary_key(uint64_t index,int top) const
{
    std::array<int,63> rows{};rows[0]=top;int cap=top;
    for (int i=0;i<tail_rows_;++i) {
        int lo=0,hi=cap;
        while (lo<hi) {const int mid=lo+(hi-lo+1)/2;if(terms_[i][mid]<=index)lo=mid;else hi=mid-1;}
        rows[i+1]=cap=lo;index-=terms_[i][lo];
    }
    uint64_t key=0;int last=0;
    for (int i=tail_rows_;i>=0;--i) if (rows[i]) {
        const int delta=rows[i]-last;
        key=((key<<delta)|((uint64_t(1)<<delta)-1))<<1;last=rows[i];
    }
    return key;
}
void CoreFamilySolver::run(std::ostream *catalog)
{
    if (complete_) throw std::logic_error("Core solver already ran");
    visit(0);
    if (catalog) for (int p=1;p<=width_;++p) {
        const auto end=static_cast<uint64_t>(n_choose_k(p+tail_rows_,tail_rows_));
        for (uint64_t i=0;i<end;++i) if (values_[i]==p) {
            const uint64_t key=boundary_key(i,p);char bytes[8];
            for (int b=0;b<8;++b) bytes[b]=static_cast<char>(key>>(8*b));
            catalog->write(bytes,8);
        }
        if (!*catalog) throw std::runtime_error("Cannot write catalog");
    }
    complete_=true;
}
unsigned CoreFamilySolver::completion_value(const std::vector<int> &tail) const
{
    if (!complete_) throw std::logic_error("Run solver before querying");
    return values_[tail_rank(tail)];
}
bool CoreFamilySolver::winning(const std::vector<int> &rows) const
{
    if (rows.empty() || int(rows.size())>height_ || rows[0]<1 || rows[0]>width_)
        throw std::invalid_argument("Position exceeds core solver bounds");
    if (!std::is_sorted(rows.begin(),rows.end(),std::greater<int>())) throw std::invalid_argument("Invalid Ferrers profile");
    return completion_value(std::vector<int>(rows.begin()+1,rows.end()))!=unsigned(rows[0]);
}
std::vector<std::pair<int,int>> CoreFamilySolver::opening_moves(int h,int w) const
{
    if (!complete_) throw std::logic_error("Run solver before querying");
    if (h<1 || w<1 || h>height_ || w>width_) throw std::invalid_argument("Invalid rectangle");
    if (h==1 && w==1) return {};
    if (h==1) return {{0,1}};
    if (w==1) return {{1,0}};
    std::vector<std::pair<int,int>> result;std::vector<int> rows(h,w);int cap=w;
    for (int i=1;i<h;++i) for (int j=cap-1;j>=1;--j) {
        std::fill(rows.begin(),rows.end(),w);std::fill(rows.begin()+i,rows.end(),j);
        if (!winning(rows)) {result.emplace_back(i,j);cap=j;break;}
    }
    return result;
}
