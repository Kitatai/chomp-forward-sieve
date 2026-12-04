"""Check planner capacities against actual small CLI allocations; never run 20x21."""
import argparse,json,re,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from run_chomp_campaign import bitmap_bytes,working_bitmap_bytes,peak_bytes
p=argparse.ArgumentParser();p.add_argument('--solver',required=True,type=Path);a=p.parse_args()
rows=[]
for h,w in [(1,1),(1,7),(7,1),(6,7),(7,8),(61,2)]:
 answers=None
 for mode in ['default','streaming','eager','retained']:
  cmd=[str(a.solver.resolve()),'--max',str(h),str(w),'--bitmap-mib','16']
  if mode=='streaming':cmd+=['--streaming']
  if mode=='retained':cmd+=['--retain-positions']
  if mode=='eager':cmd+=['--streaming','--eager-absorption']
  text=subprocess.check_output(cmd,text=True)
  main=int(re.search(r'bitmap bytes: (\d+)',text)[1]);aux=int(re.search(r'Absorption bitmap bytes: (\d+)',text)[1])
  streaming=mode!='retained'
  assert main==working_bitmap_bytes(h,w,streaming),(h,w,mode,main)
  arena=int(re.search(r'Peak bitmap arena bytes: (\d+)',text)[1])
  assert arena<=peak_bytes(h,w,streaming,mode!='eager'),(h,w,mode)
  opening=[x for x in text.splitlines() if x.startswith('n=')]
  assert len(opening)==h*w
  if answers is None:answers=opening
  assert opening==answers,(h,w,mode)
  rows.append({'height':h,'width':w,'mode':mode,'main_bytes':main,'mask_bytes':aux,'arena_bytes':arena,'all_openings_match':True})
# No solver process for the target board: only its allocation formula.
assert peak_bytes(20,21)<40*1024**3
assert peak_bytes(20,21,False)>45_000_000_000
assert peak_bytes(21,22)>45_000_000_000
print(json.dumps({'small_allocator_checks':rows,'20x21_estimate_only':{'streaming_peak_bytes':peak_bytes(20,21),'retained_peak_bytes':peak_bytes(20,21,False)},'20x21_was_not_run':True},indent=2))
