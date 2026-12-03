#!/usr/bin/env python3
"""Compare chomp-fast, default sieve and completion-based research mode."""
import argparse
import hashlib
import json
import math
import platform
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from compare_forward import REFERENCE_COMMIT, REFERENCE_SOURCE_SHA256, equal_catalogs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', required=True, type=Path)
    p.add_argument('--reference-source', required=True, type=Path)
    p.add_argument('--solver', required=True, type=Path)
    p.add_argument('--board', action='append', required=True)
    p.add_argument('--repeats', type=int, default=3)
    p.add_argument('--report', required=True, type=Path)
    p.add_argument('--build-description', required=True)
    p.add_argument('--compare-legacy', action='store_true', help='Compare reference/default/legacy absorption-disabled modes instead of projected mode')
    a = p.parse_args()
    if a.repeats < 1: p.error('repeats must be positive')
    if hashlib.sha256(a.reference_source.read_bytes()).hexdigest() != REFERENCE_SOURCE_SHA256:
        p.error('Reference source does not match pinned version')
    third = 'legacy' if a.compare_legacy else 'projected'
    extra = ['--no-absorption-mask'] if a.compare_legacy else ['--projected','--completion-mib','1024']
    report = {'reference_commit': REFERENCE_COMMIT,
              'reference_source_sha256': REFERENCE_SOURCE_SHA256,
              'reference_binary_sha256': hashlib.sha256(a.reference.read_bytes()).hexdigest(),
              'solver_binary_sha256': hashlib.sha256(a.solver.read_bytes()).hexdigest(),
              'build_description': a.build_description, 'platform': platform.platform(),
              'workers': 1, 'scope': 'process launch through exit including canonical raw P catalog output; full equality checks excluded',
              'extra_mode': third, 'extra_arguments': extra, 'boards': []}
    with tempfile.TemporaryDirectory(prefix='chomp-theorem-compare-') as directory:
        tmp = Path(directory)
        for board in a.board:
            h,w = map(int,board.lower().split('x'))
            if h < 1 or w < 1 or h+w > 63: p.error('invalid board')
            count = math.comb(h+w,h)
            bits = 8*((count+63)//64)
            entry = {'height':h,'width':w,'full_states':count,
                     'completion_states':math.comb(h+w-1,h-1),'samples':[]}
            roles = ['reference','default',third]
            for repeat in range(a.repeats):
                paths = {name:tmp/f'{board}-{repeat}-{name}.bin' for name in roles}
                ours = [str(a.solver.resolve()),'--board',str(h),str(w),'--bitmap-mib',str(max(1,(bits+1048575)//1048576))]
                commands = {'reference':[str(a.reference.resolve()),str(w),str(h),'1',str(bits),str(paths['reference'])],
                            'default':[*ours,'--catalog',str(paths['default'])],
                            third:[*ours,*extra,'--catalog',str(paths[third])]}
                sample = {}
                order = roles[repeat%3:]+roles[:repeat%3]
                for name in order:
                    metric = tmp/'rss.txt'
                    start = time.perf_counter()
                    result = subprocess.run(['/usr/bin/time','-f','%M','-o',str(metric),*commands[name]],capture_output=True,text=True,check=True)
                    sample[name] = {'seconds':time.perf_counter()-start,'max_rss_kib':int(metric.read_text()),'stdout':result.stdout}
                sample['catalog_sha256'] = equal_catalogs(paths['reference'],paths['default'])
                assert equal_catalogs(paths['reference'],paths[third]) == sample['catalog_sha256']
                sample['p_positions'] = paths['reference'].stat().st_size//8
                for path in paths.values(): path.unlink()
                entry['samples'].append(sample)
                print(board,repeat+1,' '.join(f'{name}={sample[name]["seconds"]:.4f}s' for name in roles),'all catalogs identical',flush=True)
            entry['medians'] = {name:{'seconds':statistics.median(x[name]['seconds'] for x in entry['samples']),
                                      'max_rss_kib':statistics.median(x[name]['max_rss_kib'] for x in entry['samples'])} for name in roles}
            report['boards'].append(entry)
    a.report.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__': main()
