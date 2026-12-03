#!/usr/bin/env python3
"""Regenerate the immutable small-core certificates verified by the C++ engine."""
import argparse
from pathlib import Path
from certify_core_period import certify

def render():
    out='// Generated from scripts/certify_core_period.py; runtime verifies exact joint state.\n'
    out+='static const std::vector<PeriodCertificate> &period_certificates() {\n static const std::vector<PeriodCertificate> data{\n'
    for core in [(4,4),(3,3,3)]:
        cert=certify(core,200)
        out+='{'+str(cert['height_onset'])+','+str(cert['period'])+', {\n'
        for entry in cert['core_offsets']:
            out+='{{'+','.join(map(str,entry['rows']))+'},{'+','.join(map(str,entry['offsets']))+'}},\n'
        out+='}},\n'
    return out+'}; return data; }\n'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args();data=render()
    if args.output:args.output.write_text(data)
    else:print(data,end='')
if __name__=='__main__':main()
