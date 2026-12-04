#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Profile=std::array<int,64>;
struct Oracle{
 int H,W,D;uint64_t C[64][64]{},offset[64]{},total=0,losing=0,probes=0;std::vector<uint64_t> bits;
 Oracle(int h,int w,int d):H(h),W(w),D(d){
  if(h<1||w<1||h>32||w>62||d<1||d>std::min(h,w))throw std::invalid_argument("bounds H<=32 W<=62 1<=D<=min(H,W)");
  for(int n=0;n<64;n++){C[n][0]=C[n][n]=1;for(int k=1;k<n;k++)C[n][k]=C[n-1][k-1]+C[n-1][k];}
  // Include empty as a reserved index, never as a legal Chomp position.
  total=1;
  for(int k=1;k<=D;k++){offset[k]=total;auto a=C[W][k],b=C[H][k];if(a>uint64_t(512)*1024*1024*8/b)throw std::invalid_argument("table exceeds 512 MiB");total+=a*b;if(total>uint64_t(512)*1024*1024*8)throw std::invalid_argument("table exceeds 512 MiB");}
  bits.resize((total+63)/64);
 }
 Profile unrank(uint64_t rank,int n,int d){Profile s{};int cap=n-1;for(int k=d;k>=1;k--){while(cap>=k&&C[cap][k]>rank)--cap;s[d-k]=cap;rank-=C[cap][k];--cap;}return s;}
 uint64_t rank(const Profile&r){
  int d=0;while(d<H&&r[d]>d)d++;
  if(!d||d>D)throw std::runtime_error("query outside nonempty Durfee class");
  uint64_t ar=0,br=0;
  for(int i=0;i<d;i++){int leg=0;while(leg<H&&r[leg]>i)leg++;ar+=C[r[i]-i-1][d-i];br+=C[leg-i-1][d-i];}
  return offset[d]+ar*C[H][d]+br;
 }
 bool P(const Profile&r){auto k=rank(r);return (bits[k/64]>>(k%64))&1;}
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
 void output(const char*path){std::ofstream f(path);if(!f)throw std::runtime_error("output failed");
  f<<"{\"height\":"<<H<<",\"width\":"<<W<<",\"max_durfee\":"<<D<<",\"nonempty_states\":"<<total-1<<",\"table_bytes\":"<<bits.size()*8<<",\"P_positions\":"<<losing<<",\"child_probes\":"<<probes<<",\"tested_openings\":[";
  bool comma=false;
  for(int i=1;i<H;i++)for(int j=1;j<W;j++)if(std::min(H,std::max(i,j))<=D){
   Profile r{};for(int t=0;t<H;t++)r[t]=t<i?W:j;
   if(comma)f<<',';comma=true;f<<"{\"move\":["<<i<<','<<j<<"],\"P_child\":"<<(P(r)?"true":"false")<<'}';
  }
  f<<"],\"uncovered_openings_are_unknown\":true}\n";if(!f)throw std::runtime_error("report output failure");
 }
};
int main(int argc,char**argv){try{if(argc!=5&&argc!=6)throw std::invalid_argument("usage: durfee H W D OUTPUT.json [BITMAP.bin]");auto number=[](const char*s){size_t end=0;int v=std::stoi(s,&end);if(s[end])throw std::invalid_argument("expected integer");return v;};Oracle o(number(argv[1]),number(argv[2]),number(argv[3]));o.run();o.output(argv[4]);if(argc==6){std::ofstream f(argv[5],std::ios::binary);f.write(reinterpret_cast<const char*>(o.bits.data()),o.bits.size()*8);if(!f)throw std::runtime_error("bitmap output failure");}std::cout<<"computed "<<o.total-1<<" states, P="<<o.losing<<"\n";}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
