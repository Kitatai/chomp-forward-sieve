"""Bounded-bitmap correctness prototype, deliberately not a performance solver.
Disk records use H bytes here; production can use existing 8-byte boundary keys.
No list of positions/P positions is held by segmented(); the oracle may hold one.
"""
import argparse
import json
import math
import tempfile
from functools import lru_cache
from pathlib import Path


def shapes(h, cap):
    if not h:
        yield ()
    else:
        for first in range(cap + 1):
            for rest in shapes(h - 1, first):
                yield (first,) + rest


def rank(rows):
    h = len(rows)
    return sum(math.comb(h-i-1+x, h-i) for i, x in enumerate(rows) if x)


def inverse(source, row, ceiling):
    """All predecessors differing at this move row, with their first change strict."""
    low = source[row]
    if low >= ceiling:
        return
    end = row + 1
    while end < len(source) and source[end] == low:
        end += 1
    def extend(prefix, n, cap):
        if not n:
            yield tuple(prefix) + source[end:]
            return
        minimum = low + 1 if len(prefix) == row else low
        for x in range(minimum, cap + 1):
            yield from extend(prefix + [x], n-1, x)
    yield from extend(list(source[:row]), end-row, ceiling)


def records(f, h, stop=None):
    f.flush()
    end = f.tell() if stop is None else stop
    f.seek(0)
    while f.tell() < end:
        data = f.read(h)
        if len(data) != h:
            raise RuntimeError('Truncated replay record')
        yield tuple(data)
    f.seek(end)


def boundary_bytes(source):
    key = previous = 0
    for length in reversed(source):
        if not length: continue
        extra = length - previous
        key = ((key << extra) | ((1 << extra)-1)) << 1
        previous = length
    return key.to_bytes(8, 'little')


def segmented(h, w, checkpoint, chunk_bits):
    if not 1 <= checkpoint < w or chunk_bits < 1:
        raise ValueError('Require 1 <= checkpoint < width and positive chunk')
    n = math.comb(h-1+checkpoint, h-1)
    # Prefix phase and later phase do not coexist. This prototype rebuilds the
    # checkpoint from disk; production should retain it from the prefix sieve.
    fixed = bytearray((n+7)//8)
    peak_bits = 0
    def setbit(bits, i): bits[i//8] |= 1 << (i%8)
    def getbit(bits, i): return (bits[i//8] >> (i%8)) & 1
    with tempfile.TemporaryFile() as prefix, tempfile.TemporaryFile() as late:
        for top in range(1, w+1):
            count = math.comb(h-1+top, h-1)
            size = count if top <= checkpoint else chunk_bits
            for begin in range(0, count, size):
                end = min(begin+size, count)
                marks = bytearray((end-begin+7)//8)
                peak_bits = max(peak_bits, len(fixed)*8+len(marks)*8)
                def mark(source):
                    # Earlier tops affect this block only through first-row moves.
                    if source[0] < top:
                        targets = inverse(source, 0, top)
                        for target in targets:
                            if target[0] == top:
                                i = rank(target[1:])
                                if begin <= i < end: setbit(marks, i-begin)
                    elif source[0] == top:
                        for row in range(1, h):
                            for target in inverse(source, row, source[row-1]):
                                i = rank(target[1:])
                                if begin <= i < end: setbit(marks, i-begin)
                if top <= checkpoint:
                    for source in records(prefix, h): mark(source)
                else:
                    for source in records(late, h): mark(source)
                # Enumeration is deliberately simple; production uses rank unranking.
                for tail in shapes(h-1, top):
                    i = rank(tail)
                    if not begin <= i < end: continue
                    if top > checkpoint:
                        clipped = tuple(min(x, checkpoint) for x in tail)
                        if getbit(fixed, rank(clipped)): continue
                    if getbit(marks, i-begin): continue
                    source = (top,) + tail
                    out = prefix if top <= checkpoint else late
                    out.seek(0, 2); out.write(bytes(source))
                    mark(source)
                del marks
            if top == checkpoint:
                for source in records(prefix, h):
                    if source[0] == checkpoint:
                        setbit(fixed, rank(source[1:]))
                    else:
                        for target in inverse(source, 0, checkpoint):
                            if target[0] == checkpoint:
                                setbit(fixed, rank(target[1:]))
        prefix.seek(0, 2); late.seek(0, 2)
        # Return streams as a digest and count, not an in-memory catalog.
        import hashlib
        digest = hashlib.sha256(); raw_digest = hashlib.sha256(); total = 0
        for f in (prefix, late):
            for source in records(f, h):
                digest.update(bytes(source)); raw_digest.update(boundary_bytes(source)); total += 1
        return {'sha256': digest.hexdigest(), 'raw_catalog_sha256': raw_digest.hexdigest(), 'P_count': total,
                'bitmap_peak_bytes': peak_bits//8,
                'scratch_bytes': total*h}


def oracle(h, w):
    @lru_cache(None)
    def winning(s):
        for row, length in enumerate(s):
            for col in range(length):
                if row == col == 0: continue
                t = s[:row] + tuple(min(x, col) for x in s[row:])
                if not winning(t): return True
        return False
    import hashlib
    digest = hashlib.sha256(); count = 0
    for source in shapes(h, w):
        if source[0] and not winning(source):
            digest.update(bytes(source)); count += 1
    return digest.hexdigest(), count


def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path)
    p.add_argument('--reference', type=Path); a = p.parse_args()
    checks = []; reference_checks = []
    for h,w in [(1,5),(2,6),(3,6),(4,5),(5,5),(6,4)]:
        expected, count = oracle(h,w)
        reference_hash = None
        if a.reference:
            import hashlib, subprocess
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp)/'reference.bin'
                subprocess.run([str(a.reference.resolve()), str(w), str(h), '1', '1048576', str(output)],
                               check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                reference_hash = hashlib.sha256(output.read_bytes()).hexdigest()
                reference_checks.append(dict(height=h,width=w,catalog_sha256=reference_hash,
                                             catalog_bytes=output.stat().st_size))
        for checkpoint in range(1,w):
            for chunk in [1,7,64]:
                got = segmented(h,w,checkpoint,chunk)
                if reference_hash: assert got['raw_catalog_sha256'] == reference_hash, (h,w,checkpoint,chunk)
                assert (got['sha256'],got['P_count']) == (expected,count), (h,w,checkpoint,chunk,got)
                checks.append(dict(height=h,width=w,checkpoint=checkpoint,chunk_bits=chunk,**got))
    n=math.comb(40,20); q=(n+63)//64*8
    result={'purpose':'correctness only, not a speed benchmark', 'checks':checks, 'chomp_fast_catalog_checks':reference_checks,
            'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892' if a.reference else None,
            '21x22_design':{'checkpoint_width':20,'checkpoint_bits':n,
            'checkpoint_bytes':q,'chunk_bytes':q,'major_arrays_bytes':2*q,
            'specification_prototype_only':True,'required_scratch_capacity_known':False}}
    text=json.dumps(result,indent=2)+'\n'
    if a.output: a.output.write_text(text)
    else: print(text,end='')

if __name__ == '__main__': main()
