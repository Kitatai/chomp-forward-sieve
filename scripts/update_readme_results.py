#!/usr/bin/env python3
"""Update only the marked preliminary-results blocks from an immutable snapshot."""
import argparse,hashlib,json
from pathlib import Path

BEGIN='<!-- BEGIN CHOMP RESULTS -->'
END='<!-- END CHOMP RESULTS -->'


def canonical_boards(data,limit=60):
    answer={};seen=set()
    for b in data['boards']:
        h,w=b['height'],b['width']
        if type(h) is not int or type(w) is not int or min(h,w)<1:raise ValueError('Invalid board size')
        if (h,w) in seen:raise ValueError('Duplicate board record')
        seen.add((h,w));moves=[]
        for m in b['moves']:
            if len(m)!=2 or any(type(x) is not int for x in m):raise ValueError('Invalid move')
            r,c=m
            if not (0<=r<h and 0<=c<w) or (r,c)==(0,0):raise ValueError('Illegal opening')
            moves.append((r,c))
        if len(set(moves))!=len(moves):raise ValueError('Duplicate move')
        if bool(moves)==(h==w==1):raise ValueError('Invalid rectangular outcome')
        if max(h,w)>limit:continue
        key=tuple(sorted((h,w)));canonical=tuple(sorted(moves if h<=w else [(c,r) for r,c in moves]))
        if key in answer and answer[key]!=canonical:raise ValueError(f'Transpose disagreement at {key}')
        answer[key]=canonical
    return answer


def board(h,w):return f'{h}×{w}'
def moves_text(moves):return ', '.join(f'({r},{c})' for r,c in moves)
def hms(seconds):
    n=round(seconds);return f'{n//3600:02}:{n//60%60:02}:{n%60:02}'


def results_block(data,report,language,relative):
    boards=canonical_boards(data);ja=language=='ja'
    from verify_padhi_results import verify
    reference=json.loads((Path(__file__).resolve().parents[1]/'results/research/padhi-reference.json').read_text())
    agreement=verify(data,reference)
    count=agreement['compared_nontrivial_canonical_boards'];coordinates=agreement['table_coordinate_matches']
    known=sum(max(b['height'],b['width'])<=60 for b in data['boards'])
    stamp=(report['snapshot_updated_at'] or 'unspecified').replace('T',' ').split('.')[0].replace('+00:00','')+' UTC'
    largest=max(report['large_runs'],key=lambda r:r['height']*r['width'])
    size=f"{largest['height']}×{largest['width']}"
    peak=f"{largest['max_rss_kib']*1024/1e9:.2f}"
    if ja:
        lines=['## 探索成果の速報',f'確定結果の時点：**{stamp}**。60×60の表示範囲で**{known:,} / 3,600盤面**を記録しています（転置を含む）。図ではn≥2の正方形を既知の定理により勝ち初手1個として補完しています（1×1は負け）。その他の未解決マスは灰色です。',f'**{size}の探索が完了し、最大実測メモリは{peak} GBでした。**',f'![Chompの盤面サイズごとの勝ち初手の個数]({relative}/winning-openings.png)',
        '破線は、メモリ予算40 GiB（OS上限45 GB）の下で、1盤面あたり24時間以内と予測する範囲です。実測時間と分割数からの保守的な推定であり、完了保証ではありません。幅広の盤面では特に予測の不確実性があります。','### 大きい盤面の完了結果','|盤面（高さ×幅）|勝ち初手 `(行,列)`|実行時間 h:mm:ss|最大実測メモリ|','|---|---|---:|---:|']
    else:
        lines=['## Preliminary findings',f'Completed-result snapshot: **{stamp}**. **{known:,} of 3,600 board sizes** are recorded in the 60×60 view, including transposes. Square boards n×n with n≥2 are shown with one winning first move by the known theorem (1×1 is losing). Other unresolved cells remain gray.',f'**The {size} run completed with measured peak RSS of {peak} GB.**',f'![Number of winning first moves by Chomp board size]({relative}/winning-openings.png)',
        'The dashed line marks an estimated ≤24 hours per board within a 40 GiB memory budget (45 GB OS limit). This conservative extrapolation from measured runs and segment counts is not a completion guarantee. Runtime estimates are especially uncertain for wide boards.','### Completed large-board runs','|Board (height × width)|Winning first moves `(row,column)`|Wall time h:mm:ss|Measured peak memory|','|---|---|---:|---:|']
    note=(f"[Padhi (2026), arXiv:2608.11290v2](https://arxiv.org/abs/2608.11290v2) の集計と、双方で計算済みの{count}盤面で勝ち初手の個数が一致しています。座標が掲載された共通{coordinates}盤面では全勝ち初手も一致しました（10×42を含む）。[照合範囲・再現手順](docs/padhi-comparison.md)。" if ja else
          f"Our winning-opening counts agree with [Padhi (2026), arXiv:2608.11290v2](https://arxiv.org/abs/2608.11290v2) on {count} jointly covered boards. All opening coordinates also agree for the {coordinates} shared tabulated cases, including 10×42. [Scope and reproduction](docs/padhi-comparison.md).")
    lines.insert(lines.index('### 大きい盤面の完了結果' if ja else '### Completed large-board runs'),note)
    for r in report['large_runs']:
        key=(r['height'],r['width'])
        if tuple(map(tuple,r['winning_moves']))!=boards[key]:raise ValueError('Large run moves differ from the snapshot')
        lines.append(f"|{board(*key)}|`{moves_text(r['winning_moves'])}`|{hms(r['wall_seconds'])}{'*' if r['pause_included'] else ''}|{r['max_rss_kib']*1024/1e9:.2f} GB|")
    if ja:
        lines+=['各1回・1ワーカーで、枠内の全ての部分長方形の勝ち手を出力した実行です。メモリは最大RSSの実測値（GB = 10⁹ B）。*19×22の時間には計測作業のための一時停止を含みます。',f'[測定条件・検証範囲](docs/results.md) · [元データ]({relative}/results.json)。','以下の座標はすべて**0始まりの `(行,列)`**で、`(0,0)`が毒です。盤面サイズは高さ×幅。転置した盤面では座標も交換しています。これは現在記録されている例の一覧であり、全盤面の分類完了を意味しません。']
    else:
        lines+=['One run per board, one worker, all subrectangle opening lists output. Memory is measured peak RSS (GB = 10⁹ B). *The 19×22 wall time includes a pause for separate measurements.',f'[Conditions and validation scope](docs/results.md) · [Source records]({relative}/results.json).','All coordinates below are **zero-based `(row,column)`**; `(0,0)` is poison. Dimensions are height × width. Transposed moves exchange row and column. These are currently recorded examples, not an exhaustive classification of all board sizes.']
    for count in (2,3):
        selected=[(key,moves) for key,moves in sorted(boards.items()) if len(moves)==count]
        if ja:
            lines += [f'### 勝ち初手が{count}個のChomp盤面：{len(selected)}種類（転置をまとめた数）','|盤面|勝ち初手の全座標|転置した盤面|転置後の勝ち初手の全座標|','|---|---|---|---|']
        else:
            lines += [f'### Chomp boards with {count} winning first moves: {len(selected)} sizes up to transposition','|Board|All winning first moves|Transposed board|All transposed winning first moves|','|---|---|---|---|']
        for (h,w),moves in selected:
            transposed=sorted((c,r) for r,c in moves)
            lines.append(f'|{board(h,w)}|`{moves_text(moves)}`|{board(w,h)}|`{moves_text(transposed)}`|')
    lines += [f'[Full-resolution PNG]({relative}/winning-openings.png) · [SVG]({relative}/winning-openings.svg) · [JSON]({relative}/results.json).']
    return '\n\n'.join(x if not x.startswith('|') else x for x in lines).replace('|\n\n|','|\n|')+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report-dir',required=True,type=Path)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw=(a.report_dir/'results.json').read_bytes();data=json.loads(raw);report=json.loads((a.report_dir/'report.json').read_text())
    if hashlib.sha256(raw).hexdigest()!=report['source_results_sha256']:raise ValueError('Snapshot hash mismatch')
    relative=a.report_dir.resolve().relative_to(a.root.resolve()).as_posix()
    for name,lang in [('README.md','en'),('README.ja.md','ja')]:
        path=a.root/name;s=path.read_text()
        if s.count(BEGIN)!=1 or s.count(END)!=1:raise ValueError('Expected one results block')
        before,rest=s.split(BEGIN);_,after=rest.split(END)
        new=before+BEGIN+'\n\n'+results_block(data,report,lang,relative)+'\n'+END+after
        if a.check:
            if s!=new:raise ValueError(f'{name} results are not up to date')
        elif new!=s:path.write_text(new)
    print('README result blocks verified' if a.check else 'README result blocks updated')

if __name__=='__main__':main()
