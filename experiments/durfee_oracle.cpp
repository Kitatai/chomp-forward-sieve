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
#include "durfee_oracle.hpp"
struct Oracle:chomp::DurfeeOracle {
 using chomp::DurfeeOracle::DurfeeOracle;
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
