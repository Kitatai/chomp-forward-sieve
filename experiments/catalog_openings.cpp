#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include <cstdint>
int main(int argc,char **argv) {
 if(argc!=4)return 2;int h=std::stoi(argv[1]),w=std::stoi(argv[2]);
 std::map<uint64_t,std::pair<int,int>> candidates;
 for(int i=0;i<h;++i)for(int j=0;j<w;++j)if(i||j){
  std::vector<int> rows(h,w);for(int r=i;r<h;++r)rows[r]=j;while(!rows.empty()&&!rows.back())rows.pop_back();
  uint64_t key=0;int prev=0;for(auto it=rows.rbegin();it!=rows.rend();++it){int d=*it-prev;key=((key<<d)|((uint64_t(1)<<d)-1))<<1;prev=*it;}
  candidates[key]={i,j};
 }
 std::ifstream f(argv[3],std::ios::binary);if(!f)return 2;uint64_t key,count=0;std::vector<std::pair<int,int>> moves;
 while(f.read(reinterpret_cast<char*>(&key),8)){++count;auto p=candidates.find(key);if(p!=candidates.end())moves.push_back(p->second);}
 if(!f.eof())return 2;std::sort(moves.begin(),moves.end());
 std::cout<<"{\"p_positions\":"<<count<<",\"moves\":[";
 for(unsigned k=0;k<moves.size();++k){if(k)std::cout<<',';std::cout<<'['<<moves[k].first<<','<<moves[k].second<<']';}std::cout<<"]}\n";
}
