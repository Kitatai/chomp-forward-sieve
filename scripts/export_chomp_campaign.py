#!/usr/bin/env python3
"""Copy an initial and final consistent survey snapshot to repository artifacts."""
import argparse,json,hashlib,shutil,time,os,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--wait',action='store_true');p.add_argument('--follow',action='store_true',help='Publish each new completed-result generation until the survey ends');args=p.parse_args()
args.destination.mkdir(parents=True,exist_ok=True);args.image.parent.mkdir(parents=True,exist_ok=True)
def copy(source,target):
 fd,name=tempfile.mkstemp(prefix=target.name+'.',suffix='.export-tmp',dir=target.parent);os.close(fd);tmp=Path(name)
 try:shutil.copyfile(source,tmp);tmp.replace(target)
 finally:tmp.unlink(missing_ok=True)
def export():
 for name in ['quick-probes.json','control.json','results.json','status.json','manifest.json','plan.json','benchmark.json','10x42-reference-validation.json','metadata.json','chomp_winning_moves.csv','chomp_winning_moves.html','chomp_winning_moves_detail.svg','chomp_winning_moves_detail.pdf','chomp_winning_moves_overview.png','porcelain-60x60-full.png','porcelain-60x60-full.svg']:
  source=args.campaign/name
  if source.exists():copy(source,args.destination/name)
 source=args.campaign/'chomp_winning_moves_overview.png'
 if source.exists():copy(source,args.image)
 source=args.campaign/'porcelain-60x60-full.png'
 if source.exists():copy(source,args.image.parent/'chomp_winning_moves_60x60.png')
export()
if args.follow:
 last=None
 while True:
  status=json.loads((args.campaign/'status.json').read_text())
  if status['state']!='running':
   time.sleep(15);export();print('Final survey artifacts synchronized',flush=True);break
  digest=hashlib.sha256((args.campaign/'results.json').read_bytes()).hexdigest()
  metadata=json.loads((args.campaign/'metadata.json').read_text())
  generation=digest+json.dumps(metadata.get('priorities',[]),sort_keys=True)
  if generation!=last and metadata['results_sha256']==digest:
   export();last=generation;print('Synchronized',status['confirmed_boards'],'board sizes',flush=True)
  time.sleep(10)
elif args.wait:
 deadline=time.monotonic()+3700
 while time.monotonic()<deadline:
  status=json.loads((args.campaign/'status.json').read_text())
  if status['state']!='running':
   # Renderer writes artifacts after publishing the final status.
   time.sleep(15);export();print('Final survey artifacts exported',flush=True);break
  time.sleep(10)
