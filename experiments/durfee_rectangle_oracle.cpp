#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Profile=std::array<int,64>;
// Research generalization: d_R(lambda)=#{i:lambda[i]>i+R}.
// Fixed R imaginary full rows embed lambda into ordinary Frobenius coordinates.
struct RectangleOracle {
 int H,W,D,R;uint64_t C[64][64]{},offset[64]{},total=0,losing=0,probes=0;
 std::vector<uint64_t> bits;
 RectangleOracle(int h,int w,int d,int r):H(h),W(w),D(d),R(r){
  if(h<1||w<1||h>62||w>62||r<0||r>w||h+r>63||d<0||d>std::min(h,w-r))throw std::invalid_argument("invalid H,W,D,R bounds");
  for(int n=0;n<64;n++){C[n][0]=C[n][n]=1;for(int k=1;k<n;k++)C[n][k]=C[n-1][k-1]+C[n-1][k];}
  constexpr uint64_t cap=uint64_t(512)*1024*1024*8;
  for(int k=0;k<=D;k++){
   offset[k]=total;auto a=C[W-R][k],b=C[H+R][k+R];
   if(a>cap/b||a*b>cap-total)throw std::invalid_argument("table exceeds 512 MiB");
   total+=a*b;
  }
  bits.resize((total+63)/64);
 }
 Profile unrank(uint64_t rank,int n,int k) const {
  Profile s{};int cap=n-1;
  for(int j=k;j>=1;j--){while(cap>=j&&C[cap][j]>rank)--cap;s[k-j]=cap;rank-=C[cap][j];--cap;}
  return s;
 }
 uint64_t rank(const Profile&r) const {
  int d=0;while(d<H&&r[d]>d+R)++d;
  if(d>D)throw std::runtime_error("outside closed subspace");
  uint64_t ar=0,br=0;
  for(int i=0;i<d;i++)ar+=C[r[i]-i-R-1][d-i];
  for(int i=0;i<d+R;i++){int col=0;while(col<H&&r[col]>i)++col;br+=C[R+col-i-1][d+R-i];}
  return offset[d]+ar*C[H+R][d+R]+br;
 }
 Profile shape(const Profile&a,const Profile&b,int d) const {
  Profile r{};
  for(int i=0;i<d;i++)r[i]=a[i]+i+R+1;
  for(int i=d;i<H;i++)for(int j=0;j<d+R;j++)r[i]+=b[j]+j>=R+i;
  return r;
 }
 void run(){
  for(int d=0;d<=D;d++)for(uint64_t ar=0;ar<C[W-R][d];ar++){
   auto a=unrank(ar,W-R,d);
   for(uint64_t br=0;br<C[H+R][d+R];br++){
    uint64_t k=offset[d]+ar*C[H+R][d+R]+br;
    if(k==0)continue; // Empty lambda is not a Chomp position.
    auto b=unrank(br,H+R,d+R);auto r=shape(a,b,d);
    if(rank(r)!=k)throw std::runtime_error("rank/unrank mismatch");
    bool winning=false;
    for(int i=0;i<H&&r[i]&&!winning;i++)for(int j=0;j<r[i]&&!winning;j++){
     if(i==0&&j==0)continue;
     auto child=r;for(int t=i;t<H;t++)child[t]=std::min(child[t],j);
     auto ck=rank(child);if(!ck||ck>=k)throw std::runtime_error("child rank not earlier nonempty");
     ++probes;winning=(bits[ck/64]>>(ck%64))&1;
    }
    if(!winning){bits[k/64]|=uint64_t(1)<<(k%64);++losing;}
   }
  }
 }
 void output(const char*path) const {
  std::ofstream f(path);f<<"{\"height\":"<<H<<",\"width\":"<<W<<",\"D\":"<<D<<",\"R\":"<<R<<",\"nonempty_states\":"<<total-1<<",\"P_positions\":"<<losing<<",\"child_probes\":"<<probes<<",\"table_bytes\":"<<bits.size()*8<<"}\n";
  if(!f)throw std::runtime_error("output failure");
 }
};
int main(int argc,char**argv){try{
 if(argc!=6&&argc!=7)throw std::invalid_argument("usage: rectangle_oracle H W D R OUTPUT.json [BITMAP.bin]");
 auto number=[](const char*s){size_t end=0;int v=std::stoi(s,&end);if(s[end])throw std::invalid_argument("expected integer");return v;};
 RectangleOracle o(number(argv[1]),number(argv[2]),number(argv[3]),number(argv[4]));o.run();o.output(argv[5]);
 if(argc==7){std::ofstream f(argv[6],std::ios::binary);f.write(reinterpret_cast<const char*>(o.bits.data()),o.bits.size()*8);if(!f)throw std::runtime_error("bitmap output failure");}
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
