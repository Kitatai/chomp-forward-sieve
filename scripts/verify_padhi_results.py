#!/usr/bin/env python3
"""Compare recorded openings with Padhi v2 census counts and Table 1 coordinates."""
import argparse
import hashlib
import json
from pathlib import Path


def verify(records, reference):
    table={}
    for row in reference['multiple_opening_boards']:
        key=(row['height'],row['width'])
        if key in table:
            raise ValueError(f'Duplicate reference board: {key}')
        table[key]=sorted([i-1,j-1] for i,j in row['moves'])
    checked=[]
    seen=set()
    for row in records['boards']:
        h,w=row['height'],row['width']
        if h>w or (h,w)==(1,1):
            continue
        if not any(lo<=h<=hi and w<=limit for lo,hi,limit in reference['census_ranges']):
            continue
        key=(h,w)
        if key in seen:
            raise ValueError(f'Duplicate source board: {key}')
        seen.add(key)
        moves=sorted(row['moves'])
        expected=table.get(key)
        if len(moves)!=(len(expected) if expected is not None else 1):
            raise ValueError(f'Opening-count mismatch: {key}')
        if expected is not None and moves!=expected:
            raise ValueError(f'Opening-coordinate mismatch: {key}')
        checked.append({'height':h,'width':w,'move_count':len(moves),
                        'coordinates_checked':expected is not None})
    return {'compared_nontrivial_canonical_boards':len(checked),
            'table_coordinate_matches':sum(r['coordinates_checked'] for r in checked),
            'missing_table_boards':[list(key) for key in sorted(table) if key not in seen],
            'mismatches':0,'checked_boards':sorted(checked,key=lambda r:(r['height'],r['width']))}


def main():
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results',type=Path,default=root/'results/atlas/results.json')
    p.add_argument('--reference',type=Path,default=root/'results/research/padhi-reference.json')
    p.add_argument('--output',type=Path)
    p.add_argument('--document',action='store_true')
    a=p.parse_args()
    raw=a.results.read_bytes();refraw=a.reference.read_bytes()
    result=verify(json.loads(raw),json.loads(refraw))
    result.update(results_sha256=hashlib.sha256(raw).hexdigest(),
                  reference_sha256=hashlib.sha256(refraw).hexdigest(),
                  reference='https://arxiv.org/html/2608.11290v2',
                  scope='Counts on the recorded overlap of Section 4.5; coordinates only for recorded Table 1 entries. Does not validate the entire paper or compare runtimes.')
    if a.output:
        a.output.write_text(json.dumps(result,indent=2)+'\n')
    if a.document:
        path=root/'docs/padhi-comparison.md';text=path.read_text()
        start=text.index('The [published snapshot]');end=text.index('\n\nFor other overlapping boards',start)
        missing=', '.join(f'{h}×{w}' for h,w in result['missing_table_boards']) or 'none'
        paragraph=(f"The [published snapshot](../results/atlas/results.json) matches the reported winning-opening counts on **{result['compared_nontrivial_canonical_boards']}** nontrivial board sizes, counting transposes once. All coordinates match for **{result['table_coordinate_matches']}** shared Table 1 entries. The paper uses one-based coordinates; ours subtract one from each component. Its 10×42 triple becomes `(4,35), (6,29), (7,25)` here. Table 1 boards absent from this snapshot: {missing}; these are not counted as verified.")
        path.write_text(text[:start]+paragraph+text[end:])
    print(json.dumps({k:v for k,v in result.items() if k!='checked_boards'}))


if __name__=='__main__':
    main()
