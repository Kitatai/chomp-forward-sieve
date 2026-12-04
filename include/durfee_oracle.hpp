#ifndef DURFEE_ORACLE_HPP
#define DURFEE_ORACLE_HPP
#include <algorithm>
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>
namespace chomp {
using Profile=std::array<int,64>;
// Exact closed subspace. Proof and state-count bound: docs/durfee-pruning.ja.md.
struct DurfeeOracle {
 int H,W,D;uint64_t C[64][64]{},offset[64]{},total=0,losing=0,probes=0;std::vector<uint64_t> bits;
 DurfeeOracle(int h,int w,int d):H(h),W(w),D(d){
  if(h<1||w<1||h>32||w>62||d<1||d>std::min(h,w))throw std::invalid_argument("bounds H<=32 W<=62 1<=D<=min(H,W)");
  for(int n=0;n<64;n++){C[n][0]=C[n][n]=1;for(int k=1;k<n;k++)C[n][k]=C[n-1][k-1]+C[n-1][k];}
  // Include empty as a reserved index, never as a legal Chomp position.
  total=1;
  for(int k=1;k<=D;k++){offset[k]=total;auto a=C[W][k],b=C[H][k];if(a>uint64_t(512)*1024*1024*8/b)throw std::invalid_argument("table exceeds 512 MiB");total+=a*b;if(total>uint64_t(512)*1024*1024*8)throw std::invalid_argument("table exceeds 512 MiB");}
  bits.resize((total+63)/64);
 }
 Profile unrank(uint64_t rank,int n,int d){Profile s{};int cap=n-1;for(int k=d;k>=1;k--){while(cap>=k&&C[cap][k]>rank)--cap;s[d-k]=cap;rank-=C[cap][k];--cap;}return s;}
 uint64_t rank(const Profile&r) const {
  int d=0;while(d<H&&r[d]>d)d++;
  if(!d||d>D)throw std::runtime_error("query outside nonempty Durfee class");
  uint64_t ar=0,br=0;
  for(int i=0;i<d;i++){int leg=0;while(leg<H&&r[leg]>i)leg++;ar+=C[r[i]-i-1][d-i];br+=C[leg-i-1][d-i];}
  return offset[d]+ar*C[H][d]+br;
 }
 bool P(const Profile&r) const {auto k=rank(r);return (bits[k/64]>>(k%64))&1;}
 Profile shape(const Profile&a,const Profile&b,int d){Profile r{};for(int i=0;i<d;i++)r[i]=a[i]+i+1;for(int i=d;i<=b[0];i++)for(int j=0;j<d;j++)r[i]+=b[j]+j>=i;return r;}
 void run(){
  for(int d=1;d<=D;d++)for(uint64_t ar=0;ar<C[W][d];ar++){
   auto a=unrank(ar,W,d);
   for(uint64_t br=0;br<C[H][d];br++){
    auto b=unrank(br,H,d);auto r=shape(a,b,d);uint64_t k=offset[d]+ar*C[H][d]+br;
    if(rank(r)!=k)throw std::runtime_error("rank/unrank mismatch");
    bool winning=false;
    for(int i=0;i<H&&r[i]&&!winning;i++)for(int j=0;j<r[i]&&!winning;j++){
     if(i==0&&j==0)continue;
     auto child=r;for(int t=i;t<H;t++)child[t]=std::min(child[t],j);
     auto ck=rank(child);if(ck>=k)throw std::runtime_error("child rank not earlier");++probes;
     winning=(bits[ck/64]>>(ck%64))&1;
    }
    if(!winning){bits[k/64]|=uint64_t(1)<<(k%64);++losing;}
   }
  }
 }
 bool query(const uint8_t* rows,const uint8_t* cols,int h,int w,bool& winning) const {
  if(h<1||w<1||h>H||w>W)return false;
  if(h>D && rows[D]>D)return false;
  int d=0;while(d<h && rows[d]>d)++d;
  uint64_t ar=0,br=0;
  for(int i=0;i<d;i++){ar+=C[rows[i]-i-1][d-i];br+=C[cols[i]-i-1][d-i];}
  const auto k=offset[d]+ar*C[H][d]+br;
  winning=!((bits[k/64]>>(k%64))&1);return true;
 }
};
}
#endif
