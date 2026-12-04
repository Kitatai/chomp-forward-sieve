// Experimental checkpoint segmentation of the credited chomp-fast forward sieve.
// Correctness and memory bounds: docs/checkpoint-segmentation.ja.md.
#include "forward_sieve.hpp"
#include "memo_table.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <chrono>
#include <atomic>
#include <cerrno>
#include <exception>
#include <mutex>
#include <thread>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <unistd.h>

class ReplayFile {
    FILE *file_ = nullptr;
    uint64_t written_=0;
    static constexpr uint64_t scratch_limit_=32ULL*1024*1024*1024;
    std::array<char,64*1024> buffer_{};
public:
    explicit ReplayFile(const std::filesystem::path &directory) {
        std::string name=(directory/"chomp-replay-XXXXXX").string();
        const int fd=mkstemp(name.data());
        if(fd<0)throw std::runtime_error("Cannot create replay file");
        if(unlink(name.c_str())!=0){close(fd);throw std::runtime_error("Cannot unlink replay file");}
        file_=fdopen(fd,"w+b");
        if(!file_){close(fd);throw std::runtime_error("Cannot open replay stream");}
        if(setvbuf(file_,buffer_.data(),_IOFBF,buffer_.size())!=0)
            {fclose(file_);file_=nullptr;throw std::runtime_error("Cannot buffer replay stream");}
    }
    ~ReplayFile(){if(file_)fclose(file_);}
    void append(uint64_t key){
        if(written_>=scratch_limit_)throw std::runtime_error("Replay exceeds the 32 GiB scratch limit");
        if(fwrite(&key,sizeof(key),1,file_)!=1)throw std::runtime_error("Replay write failed");
        written_+=8;
    }
    template<class F> void replay(F visit){
        if(fflush(file_)!=0)throw std::runtime_error("Replay flush failed");
        const off_t end=ftello(file_);
        if(end<0 || static_cast<uint64_t>(end)!=written_ || end%8 || fseeko(file_,0,SEEK_SET)!=0)throw std::runtime_error("Invalid replay length/seek");
        for(off_t i=0;i<end;i+=8){
            uint64_t key;
            if(fread(&key,8,1,file_)!=1)throw std::runtime_error("Replay read failed/truncated");
            visit(key);
        }
        if(fseeko(file_,end,SEEK_SET)!=0)throw std::runtime_error("Replay append seek failed");
    }
    // Flush once, then pread immutable disjoint batches. Appending resumes
    // only after every worker joins; a worker failure cancels classification.
    template<class F> void replay_parallel(unsigned workers,unsigned batch_keys,F visit){
        if(fflush(file_)!=0)throw std::runtime_error("Replay flush failed");
        const off_t end=ftello(file_);
        if(end<0 || static_cast<uint64_t>(end)!=written_ || end%8)
            throw std::runtime_error("Invalid replay length");
        if(!end)return;
        const uint64_t batch_bytes=uint64_t(batch_keys)*8;
        std::atomic<uint64_t> next{0};std::atomic<bool> cancelled{false};
        std::mutex error_mutex;std::exception_ptr error;
        auto work=[&](unsigned worker){try{
            std::array<uint64_t,4096> keys;
            while(!cancelled.load(std::memory_order_relaxed)){
                const uint64_t offset=next.fetch_add(batch_bytes,std::memory_order_relaxed);
                if(offset>=static_cast<uint64_t>(end))break;
                const std::size_t count=std::min<uint64_t>(batch_bytes,end-offset);
                std::size_t got=0;
                while(got<count){
                    const ssize_t n=pread(fileno(file_),reinterpret_cast<char*>(keys.data())+got,count-got,offset+got);
                    if(n<0 && errno==EINTR)continue;
                    if(n<=0)throw std::runtime_error("Parallel replay read failed/truncated");
                    got+=static_cast<std::size_t>(n);
                }
                for(std::size_t i=0;i<count/8;++i){
                    if(cancelled.load(std::memory_order_relaxed))break;
                    visit(worker,keys[i]);
                }
            }
        }catch(...){
            {std::lock_guard<std::mutex> lock(error_mutex);if(!error)error=std::current_exception();}
            cancelled.store(true,std::memory_order_relaxed);
        }};
        std::vector<std::jthread> threads;threads.reserve(workers);
        try{for(unsigned i=0;i<workers;++i)threads.emplace_back(work,i);}
        catch(...){cancelled.store(true,std::memory_order_relaxed);throw;}
        for(auto &t:threads)t.join();
        if(error)std::rethrow_exception(error);
        if(fseeko(file_,end,SEEK_SET)!=0)throw std::runtime_error("Replay append seek failed");
    }
    uint64_t bytes(){if(fflush(file_)!=0)throw std::runtime_error("Replay flush failed");
        auto n=ftello(file_);if(n<0)throw std::runtime_error("Replay tell failed");return n;}
};

class SegmentedForwardSieve {
    struct Interval {uint64_t begin,end,source;};
    int h_,w_,c_,top_=0;
    unsigned workers_,batch_keys_;
    uint64_t checkpoint_count_,checkpoint_words_,chunk_bits_,begin_=0,end_=0;
    uint64_t *fixed_=nullptr,*work_=nullptr;
    std::unique_ptr<ForwardSieve> prefix_;
    std::vector<std::vector<uint64_t>> terms_;
    std::vector<int> source_;
    std::vector<Interval> intervals_;
    std::vector<std::vector<std::pair<int,int>>> openings_;
    uint64_t losing_=0,classified_=0,late_count_=0;
    uint64_t choose(int n,int k)const{return static_cast<uint64_t>(n_choose_k(n,k));}
    uint64_t tail_count(int p)const{return choose(h_-1+p,h_-1);}
    uint64_t contribution(int row,int value)const{return terms_[row][value];}
    uint64_t tail_rank(const std::vector<int> &source)const{uint64_t r=0;for(int i=1;i<h_;++i)r+=contribution(i,source[i]);return r;}
    void decode(uint64_t rank){
        int cap=top_;source_[0]=top_;
        for(int row=1;row<h_;++row){
            int lo=0,hi=cap;
            while(lo<hi){int mid=(lo+hi+1)/2;if(contribution(row,mid)<=rank)lo=mid;else hi=mid-1;}
            source_[row]=cap=lo;rank-=contribution(row,lo);
        }
        if(rank)throw std::runtime_error("Tail unranking failed");
    }
    uint64_t key()const{
        uint64_t k=0;int previous=0;
        for(int row=h_-1;row>=0;--row){int x=source_[row];if(!x)continue;
            int delta=x-previous;k=((k<<delta)|((UINT64_C(1)<<delta)-1))<<1;previous=x;}
        return k;
    }
    void decode_key(uint64_t key,std::vector<int> &source)const{
        if(!key || (key&1) || (key>>63))throw std::runtime_error("Invalid replay key");
        int cap=std::popcount(key),row=0;
        if(cap>w_)throw std::runtime_error("Replay width outside board");
        while(key){
            if(row==h_)throw std::runtime_error("Replay height outside board");
            source[row++]=cap;key>>=1;
            unsigned drop=std::countr_one(key);cap-=static_cast<int>(drop);key>>=drop;
            if(cap<0)throw std::runtime_error("Invalid replay boundary");
        }
        std::fill(source.begin()+row,source.end(),0);
        if(source[0]<=c_ || source[0]>top_)throw std::runtime_error("Invalid replay phase");
    }
    template<bool parallel> void mark_range(uint64_t first,uint64_t last){
        if(first>=end_ || last<begin_)return;
        first=std::max(first,begin_)-begin_;last=std::min(last,end_-1)-begin_;
        uint64_t a=first/64,b=last/64,head=~UINT64_C(0)<<(first%64),tail=~UINT64_C(0)>>(63-last%64);
        auto put=[&](uint64_t word,uint64_t mask){
            if constexpr(parallel)std::atomic_ref<uint64_t>(work_[word]).fetch_or(mask,std::memory_order_relaxed);
            else work_[word]|=mask;
        };
        if(a==b)put(a,head&tail);
        else {put(a,head);for(uint64_t i=a+1;i<b;++i)put(i,~UINT64_C(0));put(b,tail);}
    }
    // All modified rows form one plateau in the source. Bounds prune branches
    // whose entire rank interval lies outside this chunk; they never certify N.
    template<bool parallel> void extend(int row,int stop,int minimum,int maximum,uint64_t value,const std::vector<int> &source){
        if(value>=end_)return; // Raising rows only increases rank.
        uint64_t upper=value;
        for(int i=row;i<stop;++i)upper+=contribution(i,maximum)-contribution(i,source[i]);
        if(upper<begin_)return;
        if(row==stop){mark_range<parallel>(value,value);return;}
        const uint64_t base=value-contribution(row,source[row]);
        if(row==h_-1){mark_range<parallel>(base+minimum,base+maximum);return;}
        if(stop==h_ && source[row]==0){
            mark_range<parallel>(value+contribution(row,minimum),value+contribution(row,maximum+1)-1);return;
        }
        for(int x=minimum;x<=maximum;++x)
            extend<parallel>(row+1,stop,source[row],x,base+contribution(row,x),source);
    }
    template<bool parallel> void propagate(const std::vector<int> &source){
        const uint64_t rank=tail_rank(source);
        if(source[0]<top_){
            const int q=source[0];int stop=1;
            while(stop<h_ && source[stop]==q)++stop;
            // First row is fixed to top_; plateau tail rows may all stay q.
            extend<parallel>(1,stop,q,top_,rank,source);
        } else {
            for(int row=1;row<h_;++row){
                int ceiling=source[row-1];if(source[row]==ceiling)continue;
                int stop=row+1;while(stop<h_ && source[stop]==source[row])++stop;
                extend<parallel>(row,stop,source[row]+1,ceiling,rank,source);
            }
        }
    }
    void decode_key_serial(uint64_t key){
        if(!key || (key&1) || (key>>63))throw std::runtime_error("Invalid replay key");
        int cap=std::popcount(key),row=0;
        if(cap>w_)throw std::runtime_error("Replay width outside board");
        while(key){
            if(row==h_)throw std::runtime_error("Replay height outside board");
            source_[row++]=cap;key>>=1;
            unsigned drop=std::countr_one(key);cap-=static_cast<int>(drop);key>>=drop;
            if(cap<0)throw std::runtime_error("Invalid replay boundary");
        }
        std::fill(source_.begin()+row,source_.end(),0);
        if(source_[0]<=c_ || source_[0]>top_)throw std::runtime_error("Invalid replay phase");
    }
    void mark_range_serial(uint64_t first,uint64_t last){
        if(first>=end_ || last<begin_)return;
        first=std::max(first,begin_)-begin_;last=std::min(last,end_-1)-begin_;
        uint64_t a=first/64,b=last/64,head=~UINT64_C(0)<<(first%64),tail=~UINT64_C(0)>>(63-last%64);
        if(a==b)work_[a]|=head&tail;
        else {work_[a]|=head;std::fill(work_+a+1,work_+b,~UINT64_C(0));work_[b]|=tail;}
    }
    // All modified rows form one plateau in the source. Bounds prune branches
    // whose entire rank interval lies outside this chunk; they never certify N.
    void extend_serial(int row,int stop,int minimum,int maximum,uint64_t value){
        if(value>=end_)return; // Raising rows only increases rank.
        uint64_t upper=value;
        for(int i=row;i<stop;++i)upper+=contribution(i,maximum)-contribution(i,source_[i]);
        if(upper<begin_)return;
        if(row==stop){mark_range_serial(value,value);return;}
        const uint64_t base=value-contribution(row,source_[row]);
        if(row==h_-1){mark_range_serial(base+minimum,base+maximum);return;}
        if(stop==h_ && source_[row]==0){
            mark_range_serial(value+contribution(row,minimum),value+contribution(row,maximum+1)-1);return;
        }
        for(int x=minimum;x<=maximum;++x)
            extend_serial(row+1,stop,source_[row],x,base+contribution(row,x));
    }
    void propagate_serial(){
        uint64_t rank=0;for(int i=1;i<h_;++i)rank+=contribution(i,source_[i]);
        if(source_[0]<top_){
            const int q=source_[0];int stop=1;
            while(stop<h_ && source_[stop]==q)++stop;
            // First row is fixed to top_; plateau tail rows may all stay q.
            extend_serial(1,stop,q,top_,rank);
        } else {
            for(int row=1;row<h_;++row){
                int ceiling=source_[row-1];if(source_[row]==ceiling)continue;
                int stop=row+1;while(stop<h_ && source_[stop]==source_[row])++stop;
                extend_serial(row,stop,source_[row]+1,ceiling,rank);
            }
        }
    }
    void intervals(int row,int cap,uint64_t base){
        const int remaining=h_-row;
        const uint64_t length=choose(c_+remaining,remaining);
        intervals_.push_back({base,base+length,checkpoint_count_-length});
        if(row==h_)return;
        for(int x=c_+1;x<=cap;++x)intervals(row+1,x,base+contribution(row,x));
    }
    void seed(){
        const uint64_t words=(end_-begin_+63)/64;
        std::fill_n(work_,words,UINT64_C(0));
        for(const auto &i:intervals_){
            uint64_t first=std::max(begin_,i.begin),last=std::min(end_,i.end);
            if(first>=last)continue;
            uint64_t source=i.source+first-i.begin,target=first-begin_;
            while(first<last){
                unsigned shift=target%64,in=source%64;
                unsigned n=static_cast<unsigned>(std::min<uint64_t>(last-first,64-shift));
                uint64_t v=fixed_[source/64]>>in;
                if(in && source/64+1<checkpoint_words_)v|=fixed_[source/64+1]<<(64-in);
                uint64_t mask=n==64?~UINT64_C(0):(UINT64_C(1)<<n)-1;
                work_[target/64]|=(v&mask)<<shift;
                first+=n;source+=n;target+=n;
            }
        }
    }
    void capture(){
        int split=1;while(split<h_ && source_[split]==top_)++split;
        if(split==h_ || !source_[split])return;
        int column=source_[split],height=split+1;
        while(height<h_ && source_[height]==column)++height;
        if(height<h_ && source_[height])return;
        openings_[height*(w_+1)+top_].emplace_back(split,column);
    }
public:
    SegmentedForwardSieve(int h,int w,int c,uint64_t chunk_bits,uint64_t budget,unsigned workers,unsigned batch_keys):h_(h),w_(w),c_(c),workers_(workers),batch_keys_(batch_keys){
        if(batch_keys<1 || batch_keys>4096)throw std::invalid_argument("Replay batch keys must be 1..4096");
        if(workers<1 || workers>32)throw std::invalid_argument("Workers must be 1..32");
        if(h<1 || w<2 || h+w>63 || c<1 || c>=w)throw std::invalid_argument("Require H>=1, 1<=checkpoint<W, H+W<=63");
        checkpoint_count_=tail_count(c);checkpoint_words_=(checkpoint_count_+63)/64;
        const uint64_t arena=2*checkpoint_words_*8;
        if(budget<64*1024*1024 || arena>budget-64*1024*1024)
            throw std::invalid_argument("Checkpoint arena plus 64 MiB reserve exceeds memory budget");
        const uint64_t max_intervals=choose(h-1+w-c,w-c);
        if(max_intervals>1000000)throw std::invalid_argument("Too many checkpoint intervals for the bounded metadata reserve");
        intervals_.reserve(static_cast<std::size_t>(max_intervals));
        chunk_bits_=chunk_bits?chunk_bits:checkpoint_count_;
        if(chunk_bits_>checkpoint_words_*64)throw std::invalid_argument("Chunk exceeds checkpoint work capacity");
        ForwardSieveOptions options;options.streaming=true;options.retain_checkpoint=true;
        prefix_=std::make_unique<ForwardSieve>(h,c,checkpoint_words_*8,options);
        fixed_=prefix_->bitmap_.get();work_=fixed_+checkpoint_words_;
        terms_.assign(h,std::vector<uint64_t>(w+2));
        for(int row=0;row<h;++row)for(int x=0;x<=w+1;++x)terms_[row][x]=choose(h-row-1+x,h-row);
        source_.resize(h);openings_.resize((h+1)*(w+1));
        std::cout<<"Peak bitmap arena bytes: "<<arena<<"\nCheckpoint bits: "<<checkpoint_count_
                 <<"\nChunk bits: "<<chunk_bits_<<std::endl;
    }
    void run(std::ostream *catalog,const std::filesystem::path &scratch){
        using Clock=std::chrono::steady_clock;
        auto seconds=[](auto start){return std::chrono::duration<double>(Clock::now()-start).count();};
        auto phase=Clock::now();prefix_->run(catalog);const double prefix_seconds=seconds(phase);
        double seed_seconds=0,replay_seconds=0,discovery_seconds=0;
        losing_=prefix_->losing_count();classified_=choose(h_+c_,h_)-1;
        ReplayFile replay(scratch);
        for(top_=c_+1;top_<=w_;++top_){
            const uint64_t count=tail_count(top_);
            intervals_.clear();intervals(1,top_,0);
            std::sort(intervals_.begin(),intervals_.end(),[](auto a,auto b){return a.begin<b.begin;});
            uint64_t past=0;
            for(auto i:intervals_){if(i.begin!=past)throw std::runtime_error("Checkpoint intervals overlap/gap");past=i.end;}
            if(past!=count)throw std::runtime_error("Checkpoint interval coverage failed");
            for(begin_=0;begin_<count;begin_=end_){
                end_=begin_+std::min(chunk_bits_,count-begin_);
                phase=Clock::now();seed();seed_seconds+=seconds(phase);
                phase=Clock::now();
                if(workers_==1)replay.replay([&](uint64_t k){decode_key_serial(k);propagate_serial();});
                else{
                    std::vector<std::vector<int>> contexts(workers_,std::vector<int>(h_));
                    replay.replay_parallel(workers_,batch_keys_,[&](unsigned worker,uint64_t k){
                        auto &source=contexts[worker];decode_key(k,source);propagate<true>(source);
                    });
                }
                replay_seconds+=seconds(phase);phase=Clock::now();
                const uint64_t words=(end_-begin_+63)/64;
                for(uint64_t word=0;word<words;++word){
                    uint64_t eligible=~UINT64_C(0);
                    if(end_-begin_-word*64<64)eligible>>=64-(end_-begin_-word*64);
                    while(eligible){
                        uint64_t known=eligible&work_[word];classified_+=std::popcount(known);eligible&=~known;
                        if(!eligible)break;
                        unsigned bit=std::countr_zero(eligible);eligible&=~(UINT64_C(1)<<bit);
                        decode(begin_+word*64+bit);++losing_;++late_count_;++classified_;capture();
                        uint64_t k=key();replay.append(k);
                        if(catalog){char bytes[8];for(unsigned j=0;j<8;++j)bytes[j]=static_cast<char>(k>>(8*j));
                            catalog->write(bytes,8);if(!*catalog)throw std::runtime_error("Catalog write failed");}
                        propagate_serial();
                    }
                }
                discovery_seconds+=seconds(phase);
                std::cerr<<"Progress: top="<<top_<<'/'<<w_<<" tail="<<end_<<'/'<<count<<" P="<<losing_<<std::endl;
            }
        }
        if(classified_+1!=choose(h_+w_,h_))throw std::runtime_error("Segmented coverage failed");
        if(replay.bytes()!=late_count_*8)throw std::runtime_error("Replay count failed");
        std::cout<<"Timing: prefix="<<prefix_seconds<<" seed="<<seed_seconds<<" replay="<<replay_seconds<<" discovery="<<discovery_seconds<<" workers="<<workers_<<'\n';
        std::cout<<"P positions: "<<losing_<<"\nReplay bytes: "<<late_count_*8<<std::endl;
        if(catalog){catalog->flush();if(!*catalog)throw std::runtime_error("Catalog flush failed");}
    }
    void print_openings()const{
        for(int h=1;h<=h_;++h)for(int w=1;w<=w_;++w){
            std::vector<std::pair<int,int>> moves;
            if(w<=c_)moves=prefix_->opening_moves(h,w);
            else if(h==1){if(w>1)moves.emplace_back(0,1);}
            else if(w==1)moves.emplace_back(1,0);
            else moves=openings_[h*(w_+1)+w];
            std::cout<<"n="<<h<<", m="<<w<<": ";
            for(auto [i,j]:moves)std::cout<<'('<<i<<", "<<j<<") ";std::cout<<'\n';
        }
    }
};

int main(int argc,char **argv){try{
    const auto started=std::chrono::steady_clock::now();
    int h=0,w=0,c=0;unsigned workers=1,batch_keys=4096;uint64_t chunk=0,budget=45000000000ULL;
    std::filesystem::path scratch=std::filesystem::temp_directory_path(),catalog_path;
    auto number=[](const char *s){std::size_t end=0;std::string text=s;auto n=std::stoull(text,&end);
        if(text.empty() || text[0]=='-' || end!=text.size() || !n)throw std::invalid_argument("Expected positive integer");return n;};
    auto dimension=[&](const char *s){auto n=number(s);if(n>63)throw std::invalid_argument("Dimension exceeds 63");return int(n);};
    for(int i=1;i<argc;++i){std::string arg=argv[i];
        if(arg=="--max" && i+2<argc){h=dimension(argv[++i]);w=dimension(argv[++i]);}
        else if(arg=="--checkpoint" && i+1<argc)c=dimension(argv[++i]);
        else if(arg=="--replay-batch-keys" && i+1<argc){auto n=number(argv[++i]);if(n>4096)throw std::invalid_argument("Batch exceeds 4096 keys");batch_keys=static_cast<unsigned>(n);}
        else if(arg=="--workers" && i+1<argc){auto n=number(argv[++i]);if(n>32)throw std::invalid_argument("Workers must be 1..32");workers=static_cast<unsigned>(n);}
        else if(arg=="--chunk-bits" && i+1<argc)chunk=number(argv[++i]);
        else if(arg=="--memory-bytes" && i+1<argc)budget=number(argv[++i]);
        else if(arg=="--scratch-dir" && i+1<argc)scratch=argv[++i];
        else if(arg=="--catalog" && i+1<argc)catalog_path=argv[++i];
        else if(arg=="--progress"){} // Progress is always enabled for this experimental binary.
        else if(arg=="--help"){std::cout<<"Experimental: --max H W --checkpoint C [--workers 1..32] [--chunk-bits N] [--memory-bytes N] [--scratch-dir DIR] [--catalog NEW_FILE]\n";return 0;}
        else throw std::invalid_argument("Invalid/incomplete argument: "+arg);
    }
    SegmentedForwardSieve sieve(h,w,c,chunk,budget,workers,batch_keys);
    std::ofstream catalog;
    if(!catalog_path.empty()){
        if(std::filesystem::exists(catalog_path))throw std::invalid_argument("Catalog output already exists");
        catalog.open(catalog_path,std::ios::binary);if(!catalog)throw std::runtime_error("Cannot open catalog");
    }
    sieve.run(catalog.is_open()?&catalog:nullptr,scratch);
    if(catalog.is_open()){catalog.close();if(!catalog)throw std::runtime_error("Catalog close failed");}
    sieve.print_openings();
    std::cout<<"Elapsed: "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count()<<" seconds\n";
    return 0;
}catch(const std::exception &e){std::cerr<<"error: "<<e.what()<<'\n';return 1;}}
