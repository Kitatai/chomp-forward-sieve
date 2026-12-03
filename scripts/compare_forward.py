#!/usr/bin/env python3
"""Compare equal-thread forward solvers and every byte of their P catalogs."""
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

REFERENCE_COMMIT = '5441d3ca283c250b4334b74b203be42690ac7892'
REFERENCE_SOURCE_SHA256 = 'bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6'


def equal_catalogs(a, b):
    digest = hashlib.sha256()
    with a.open('rb') as left, b.open('rb') as right:
        while True:
            x, y = left.read(1024 * 1024), right.read(1024 * 1024)
            if x != y:
                raise RuntimeError('P catalogs differ')
            if not x:
                return digest.hexdigest()
            digest.update(x)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--reference-source', required=True, type=Path)
    parser.add_argument('--solver', required=True, type=Path)
    parser.add_argument('--board', action='append', required=True, help='HEIGHTxWIDTH')
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--solver-arg', action='append', default=[], help='Extra solver argument; use --solver-arg=--flag for switches')
    parser.add_argument('--reference-build-description', default='unspecified')
    parser.add_argument('--solver-build-description', default='unspecified')
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    if hashlib.sha256(args.reference_source.read_bytes()).hexdigest() != REFERENCE_SOURCE_SHA256:
        parser.error('Reference source differs from the pinned Forward V1 source')
    cpu = platform.processor()
    if Path('/proc/cpuinfo').exists():
        cpu = next((x.split(':', 1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')), cpu)
    report = {'reference_commit': REFERENCE_COMMIT,
              'reference_source_sha256': REFERENCE_SOURCE_SHA256,
              'reference_binary_sha256': hashlib.sha256(args.reference.read_bytes()).hexdigest(),
              'solver_binary_sha256': hashlib.sha256(args.solver.read_bytes()).hexdigest(),
              'platform': platform.platform(), 'cpu': cpu, 'workers': 1,
              'solver_arguments': args.solver_arg,
              'build_description': {'reference': args.reference_build_description, 'ours': args.solver_build_description},
              'scope': 'process launch through exit, including identical raw P catalog output; validation excluded',
              'boards': []}
    with tempfile.TemporaryDirectory(prefix='chomp-compare-') as temp:
        root = Path(temp)
        for board in args.board:
            height, width = map(int, board.lower().split('x'))
            if height < 1 or width < 1 or height + width > 63:
                parser.error('Board dimensions must be positive and sum to at most 63')
            states = math.comb(height + width, height)
            bitmap_bytes = 8 * ((states + 63) // 64)
            entry = {'height': height, 'width': width, 'states': states,
                     'bitmap_bytes': bitmap_bytes, 'samples': []}
            for repeat in range(args.repeats):
                paths = {name: root / f'{board}-{repeat}-{name}.bin' for name in ('reference', 'ours')}
                commands = {
                    'reference': [str(args.reference.resolve()), str(width), str(height), '1', str(bitmap_bytes), str(paths['reference'])],
                    'ours': [str(args.solver.resolve()), *args.solver_arg, '--board', str(height), str(width), '--bitmap-mib', str(max(1, (bitmap_bytes + 1048575) // 1048576)), '--catalog', str(paths['ours'])]}
                sample = {}
                order = ('reference', 'ours') if repeat % 2 == 0 else ('ours', 'reference')
                for name in order:
                    metrics = root / 'metrics.txt'
                    start = time.perf_counter()
                    run = subprocess.run(['/usr/bin/time', '-f', '%M', '-o', str(metrics), *commands[name]], capture_output=True, text=True, check=True)
                    sample[name] = {'seconds': time.perf_counter() - start,
                                    'max_rss_kib': int(metrics.read_text()), 'stdout': run.stdout}
                sample['catalog_sha256'] = equal_catalogs(paths['reference'], paths['ours'])
                sample['catalog_bytes'] = paths['ours'].stat().st_size
                sample['p_positions'] = sample['catalog_bytes'] // 8
                for path in paths.values():
                    path.unlink()
                entry['samples'].append(sample)
                print(f'{board} repeat {repeat + 1}: reference={sample["reference"]["seconds"]:.4f}s ours={sample["ours"]["seconds"]:.4f}s; catalogs identical', flush=True)
            entry['reference_median_seconds'] = statistics.median(x['reference']['seconds'] for x in entry['samples'])
            entry['ours_median_seconds'] = statistics.median(x['ours']['seconds'] for x in entry['samples'])
            entry['speedup'] = entry['reference_median_seconds'] / entry['ours_median_seconds']
            report['boards'].append(entry)
    args.report.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
