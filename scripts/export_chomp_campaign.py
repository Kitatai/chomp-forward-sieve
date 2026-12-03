#!/usr/bin/env python3
"""Copy an initial and final consistent survey snapshot to repository artifacts."""
import argparse,json,hashlib,shutil,time,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--wait',action='store_true');args=p.parse_args()
args.destination.mkdir(parents=True,exist_ok=True);args.image.parent.mkdir(parents=True,exist_ok=True)
def copy(source,target):
 tmp=target.with_suffix(target.suffix+'.export-tmp');shutil.copyfile(source,tmp);tmp.replace(target)
def export():
 for name in ['quick-probes.json','control.json','results.json','status.json','manifest.json','plan.json','benchmark.json','10x42-reference-validation.json','metadata.json','chomp_winning_moves.csv','chomp_winning_moves.html','chomp_winning_moves_detail.svg','chomp_winning_moves_detail.pdf','chomp_winning_moves_overview.png']:
  source=args.campaign/name
  if source.exists():copy(source,args.destination/name)
 source=args.campaign/'chomp_winning_moves_overview.png'
 if source.exists():copy(source,args.image)
export()
if args.wait:
 deadline=time.monotonic()+3700
 while time.monotonic()<deadline:
  status=json.loads((args.campaign/'status.json').read_text())
  if status['state']!='running':
   # Renderer writes artifacts after publishing the final status.
   time.sleep(15);export();print('Final survey artifacts exported',flush=True);break
  time.sleep(10)
