#include <algorithm>
#include <bit>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Bits=std::vector<uint64_t>;
struct Oracle {
 int n,side,words; size_t plane;
 Bits top,diag,columns,global,row;
 std::vector<uint16_t> prev,cur,reference;
 std::vector<std::vector<int>> A,B,C;
 std::vector<std::vector<int>> holes;
 std::vector<std::vector<std::pair<int,int>>> matches;
 std::vector<int> diagonal,face_max,max_c,max_d;
 uint64_t checked=0,cells=1,absorbed=0;
 Oracle(int N):n(N),side(N+1),words((3*N+2+63)/64),plane(size_t(side)*side),
 top(plane*words),diag(size_t(side)*words),columns(size_t(side)*words),global(words),row(words),prev(plane),cur(plane),
 A(side),B(side),C(side),holes(side),matches(side),diagonal(side),face_max(side),max_c(side),max_d(side) {}
 size_t idx(int c,int d) const{return size_t(c)*side+d;}
 uint64_t *T(int c,int d){return &top[idx(c,d)*words];}
 uint64_t *D(int d){return &diag[size_t(d)*words];}
 uint64_t *K(int d){return &columns[size_t(d)*words];}
 static void add(uint64_t *p,unsigned v){p[v/64]|=uint64_t(1)<<(v%64);}
 void build_reference(int v){
  const int s=v+1;reference.assign(size_t(s)*s*s,0);
  auto at=[&](int b,int c,int d)->uint16_t&{return reference[(size_t(b)*s+c)*s+d];};
  at(0,0,0)=1;
  for(int b=1;b<=v;b++)for(int c=0;c<=b;c++)for(int d=0;d<=c;d++){
   const int prior=at(b-1,std::min(c,b-1),std::min(d,b-1));
   if(prior<b){at(b,c,d)=prior;continue;}
   std::vector<bool> seen(b+c+d+3,false);
   for(int x=0;x<b;x++)seen.at(at(x,std::min(c,x),std::min(d,x)))=true;
   for(int y=0;y<c;y++)seen.at(at(b,y,std::min(d,y)))=true;
   for(int z=0;z<d;z++)seen.at(at(b,c,z))=true;
   int m=1;while(seen.at(m))m++;at(b,c,d)=m;
  }
 }
 void run(){
  const int verify=std::min(20,n);build_reference(verify);
  prev[0]=1;add(T(0,0),1);add(D(0),1);add(global.data(),1);diagonal[0]=face_max[0]=1;
  const auto start=std::chrono::steady_clock::now();
  for(int b=1;b<=n;b++){
   // New clamped coordinates inherit the old diagonal before any current-b update.
   std::copy(global.begin(),global.end(),D(b));
   for(int d=0;d<=b;d++)std::copy(D(d),D(d)+words,T(b,d));
   std::fill(columns.begin(),columns.end(),0);Bits current_diag(words,0);
   for(int c=0;c<=b;c++){
    std::copy(current_diag.begin(),current_diag.end(),K(c));
    std::fill(row.begin(),row.end(),0);
    for(int d=0;d<=c;d++){
     const unsigned prior=prev[idx(std::min(c,b-1),std::min(d,b-1))];
     // Common-upper-move hole: inspect BEFORE adding current F to masks.
     // row is deliberately excluded: it represents earlier bottom cuts.
     if(c==b-1 && prior>=unsigned(b) &&
        ((T(c,d)[b/64]|K(d)[b/64]) & (uint64_t(1)<<(b%64)))==0)
        holes[b].push_back(d);
     unsigned value;
     if(prior<unsigned(b)){value=prior;absorbed++;}
     else {
      auto *t=T(c,d),*k=K(d);value=0;
      for(int w=b/64;w<words;w++){
       uint64_t available=~(t[w]|k[w]|row[w]);
       if(w==b/64)available&=~uint64_t(0)<<(b%64);
       if(available){value=unsigned(w*64+std::countr_zero(available));break;}
      }
      if(!value||value>unsigned(b+c+d+1))throw std::runtime_error("mex outside size bound");
     }
     if(b<=verify){const int s=verify+1;const auto expect=reference[(size_t(b)*s+c)*s+d];
      if(value!=expect)throw std::runtime_error("simple oracle mismatch at "+std::to_string(b)+","+std::to_string(c)+","+std::to_string(d));checked++;}
     cur[idx(c,d)]=value;cells++;
     add(T(c,d),value);add(K(d),value);add(row.data(),value);
     if(c==b)add(D(d),value);
     if(d==c)add(current_diag.data(),value);
     if(value>unsigned(face_max[b])){face_max[b]=value;max_c[b]=c;max_d[b]=d;}
     if(b==c&&c==d){diagonal[b]=value;if(value<=unsigned(n)&&value>unsigned(b))A[value].push_back(b);}
     if(value==unsigned(b))matches[b].emplace_back(c,d);
     if(c==d&&c>0&&c<b&&value==unsigned(b))B[b].push_back(c);
     if(c==b&&d>0&&d<b&&value==unsigned(b))C[b].push_back(d);
    }
   }
   add(global.data(),cur[idx(b,b)]);prev.swap(cur);
   if(b%50==0||b==n)std::cerr<<"b="<<b<<" cells="<<cells<<" seconds="<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"\n";
  }
 }
 void output(const std::string &path,double elapsed){
  std::ofstream f(path);if(!f)throw std::runtime_error("cannot open output");
  auto list=[&](const std::vector<int>&v){f<<'[';for(size_t i=0;i<v.size();i++){if(i)f<<',';f<<v[i];}f<<']';};
  f<<"{\n\"max_n\":"<<n<<",\"algorithm\":\"uncapped three-axis rolling positive-mex\",\"simple_check_n\":"<<std::min(n,20)<<",\"simple_check_cells\":"<<checked<<",\"computed_cells\":"<<cells<<",\"absorbed_cells\":"<<absorbed<<",\"elapsed_seconds\":"<<elapsed<<",\"array_bytes\":"<<(top.size()+diag.size()+columns.size()+global.size()+row.size())*8+(prev.size()+cur.size()+reference.size())*2<<",\n\"diagonal_max_failures\":[";
  bool comma=false;for(int b=1;b<=n;b++)if(face_max[b]>diagonal[b]){if(comma)f<<',';comma=true;f<<"{\"b\":"<<b<<",\"diagonal\":"<<diagonal[b]<<",\"max\":"<<face_max[b]<<",\"c\":"<<max_c[b]<<",\"d\":"<<max_d[b]<<'}';}
  f<<"],\n\"multiple_winning_openings\":[";comma=false;
  for(int b=1;b<=n;b++)if(A[b].size()+B[b].size()+C[b].size()>1){if(comma)f<<',';comma=true;f<<b;}f<<"],\n\"boards\":[\n";
  for(int b=1;b<=n;b++){if(b>1)f<<",\n";f<<"{\"n\":"<<b<<",\"A\":";list(A[b]);f<<",\"B\":";list(B[b]);f<<",\"C\":";list(C[b]);f<<",\"holes\":";list(holes[b]);f<<",\"diagonal\":"<<diagonal[b]<<",\"matching\":[";
   for(size_t k=0;k<matches[b].size();k++){if(k)f<<',';f<<'['<<matches[b][k].first<<','<<matches[b][k].second<<']';}f<<"]}";}
  f<<"\n]}\n";if(!f)throw std::runtime_error("output failure");
 }
};
int main(int argc,char**argv){try{
 if(argc!=3)throw std::invalid_argument("usage: chomp_four_rolling N OUTPUT.json");
 size_t end;const int n=std::stoi(argv[1],&end);if(argv[1][end]||n<1||n>1000)throw std::invalid_argument("N must be 1..1000 (RAM bound)");
 const auto begin=std::chrono::steady_clock::now();Oracle oracle(n);oracle.run();const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();oracle.output(argv[2],elapsed);
 size_t multi=0;for(int b=1;b<=n;b++)multi+=oracle.A[b].size()+oracle.B[b].size()+oracle.C[b].size()>1;
 std::cout<<"N="<<n<<" simple_checked="<<oracle.checked<<" multi_opening_boards="<<multi<<" elapsed="<<elapsed<<" output="<<argv[2]<<"\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
