#!/usr/bin/env python3
import argparse,hashlib,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('result',type=Path);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--reference-binary',type=Path,default=Path('/tmp/chomp-forward-reference-native'));p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1]/'experiments/four_row_rolling.cpp');args=p.parse_args()
x=json.loads(args.result.read_text());campaign=json.loads(args.campaign.read_text());by_n={b['n']:b for b in x['boards']}
for n,b in by_n.items():
 b['moves']=[[1,0]] if n==1 else sorted([[1,a] for a in b['A']]+[[2,a] for a in b['B']]+[[3,a] for a in b['C']])
cat={k[0] for k in struct.iter_unpack('<Q',args.catalog.read_bytes())}
def key(t):
 k=0;last=0
 for v in reversed(t):
  if not v:continue
  delta=v-last;k=((k<<delta)|((1<<delta)-1))<<1;last=v
 return k
for n in range(1,60):
 moves=[]
 for i in range(4):
  for j in range(n):
   if i==j==0:continue
   t=[n]*i+[j]*(4-i)
   if key(t) in cat:moves.append([i,j])
 if moves!=by_n[n]['moves']:raise RuntimeError(('chomp-fast',n,moves,by_n[n]['moves']))
bs={b['width']:b for b in campaign['boards'] if b['height']==4 and b['width']<=59}
if set(bs)!=set(range(1,60)):raise RuntimeError(sorted(bs))
for n,b in bs.items():
 if sorted(b['moves'])!=by_n[n]['moves']:raise RuntimeError(('campaign',n,b['moves'],by_n[n]['moves']))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
x['validation']={'simple_full_child_oracle':{'max_tail_width':x['simple_check_n'],'matched_nonempty_tails':x['simple_check_cells'],'empty_tail_checked':True,'matched':True},
'chomp_fast_complete_catalog':{'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892','reference_binary_sha256':digest(args.reference_binary),'catalog_path':str(args.catalog),'catalog_sha256':digest(args.catalog),'catalog_board':[4,59],'catalog_p_positions':len(cat),'opening_boards_checked':59,'width_min':1,'width_max':59,'all_matched':True},
'saved_campaign':{'path':str(args.campaign),'sha256':digest(args.campaign),'opening_boards_checked':59,'width_min':1,'width_max':59,'all_matched':True}}
x['interpretation']='Finite exact computation only; not a proof of uniqueness for unbounded n. A/B/C contain strict interior openings; n=1 has the separately recorded bar move (1,0).'
x['opening_summary']={'one_winning_move_boards':sum(len(b['moves'])==1 for b in x['boards']),'multiple_winning_move_boards':sum(len(b['moves'])>1 for b in x['boards']),'zero_winning_move_boards':sum(not b['moves'] for b in x['boards']), 'A_type':sum(bool(b['A']) for b in x['boards']),'B_type':sum(bool(b['B']) for b in x['boards']),'C_type':sum(bool(b['C']) for b in x['boards']),'bar_special_cases':1}
x['source_sha256']=digest(args.source)
args.result.write_text(json.dumps(x,indent=2)+'\n')
print(json.dumps({'result':str(args.result),'summary':x['opening_summary'],'array_mib':x['array_bytes']/2**20,'diagonal_max_failures':len(x['diagonal_max_failures']),'reference_and_campaign_opening_boards_matched':59}))
