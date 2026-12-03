#include "core_family.hpp"
#include <chrono>
#include <fstream>
#include <filesystem>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
int main(int argc,char **argv) {
 try {
    int h=0,w=0;std::size_t budget=256*1024*1024;bool periods=true;std::string path;
    auto positive=[](const char *s) { std::size_t n;const int v=std::stoi(s,&n);if (s[n] || v<=0)throw std::invalid_argument("Expected positive integer");return v; };
    for (int i=1;i<argc;++i) {
        std::string arg=argv[i];
        if (arg=="--help") {std::cout<<"Usage: chomp_core --board H W [--completion-mib MiB] [--no-periods] [--catalog NEW_FILE]\nExperimental grouped-core completion engine; one worker; no disk cache.\n";return 0;}
        else if (arg=="--board" && i+2<argc) {h=positive(argv[++i]);w=positive(argv[++i]);}
        else if (arg=="--completion-mib" && i+1<argc) {
            const std::size_t mib=positive(argv[++i]);
            if (mib>std::numeric_limits<std::size_t>::max()/(1024*1024))throw std::invalid_argument("Budget overflow");
            budget=mib*1024*1024;
        }
        else if (arg=="--catalog" && i+1<argc)path=argv[++i];
        else if (arg=="--no-periods")periods=false;
        else throw std::invalid_argument("Unknown or incomplete argument: "+arg);
    }
    if (!path.empty() && std::filesystem::exists(path))throw std::invalid_argument("Catalog output already exists");
    auto start=std::chrono::steady_clock::now();
    CoreFamilySolver solver(h,w,budget,periods);std::ofstream catalog;
    if (!path.empty()) {catalog.open(path,std::ios::binary);if(!catalog)throw std::runtime_error("Cannot open catalog");}
    solver.run(path.empty()?nullptr:&catalog);
    if (!path.empty()) {catalog.close();if(!catalog)throw std::runtime_error("Cannot finish catalog");}
    std::cout<<"States: "<<solver.state_count()<<", completion bytes: "<<solver.completion_bytes()<<'\n';
    std::cout<<"n="<<h<<", m="<<w<<": ";for(auto move:solver.opening_moves(h,w))std::cout<<'('<<move.first<<", "<<move.second<<") ";std::cout<<'\n';
    std::cout<<"Core families: "<<solver.families()<<", periodic values: "<<solver.periodic_values()<<", child probes: "<<solver.child_probes()<<'\n';
    std::cout<<"P positions: "<<solver.losing_count()<<"\nElapsed: "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<" seconds\n";
 } catch (const std::exception &e) {std::cerr<<"Error: "<<e.what()<<'\n';return 1;}
}
