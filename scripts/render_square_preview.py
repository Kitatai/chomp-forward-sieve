#!/usr/bin/env python3
"""Draw square Porcelain figures with optional known-square supplementation."""
import argparse,json,os
from collections import Counter
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/chomp-matplotlib-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from render_design_previews import THEMES,accent_ink
from plot_chomp_campaign import normalize,annotate_priorities



def apply_square_theorem(cells):
    """Known uniqueness theorem: n>=2 has exactly opening (1,1).
    Keep proof-derived answers distinct from completed numerical records.
    """
    completed=[]
    for cell in cells:
        if cell['height']!=cell['width'] or cell['height']<2:continue
        if cell['moves'] is not None and cell['moves']!=[[1,1]]:
            raise ValueError(f"Recorded square contradicts the known theorem: {cell['height']}")
        if cell['moves'] is None:
            cell.update(moves=[[1,1]],move_count=1,category='one',theorem_derived=True,
                        source_job='known theorem: unique square opening (1,1)',
                        priority=None,priority_running=False)
        if cell.get('theorem_derived'):completed.append(cell['height'])
    return completed


def draw(cells,output,layout,size,show_priorities=True):
 t=THEMES['porcelain'];upper=layout=='triangle'
 with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','hatch.linewidth':.45}):
  fig=plt.figure(figsize=(14,15.2),facecolor=t['bg'])
  fig.text(.075,.957,'Number of Winning First Moves by Chomp Board Size',fontsize=17,color=t['ink'],weight='bold')
  row=[('one','1 winning move'),('multiple','2 winning moves'),('three','3 winning moves'),('loss','1×1: losing')]
  for x,(cat,label) in zip([.075,.30,.54,.78],row):
   fig.add_artist(Rectangle((x,.923),.013,.012,transform=fig.transFigure,facecolor=t[cat],edgecolor=t['muted'] if cat=='loss' else 'none',linewidth=.5))
   fig.text(x+.021,.924,label,fontsize=9.5,color=t['ink'])
  fig.add_artist(Rectangle((.075,.895),.013,.012,transform=fig.transFigure,facecolor=t['unknown'],edgecolor='none'))
  fig.text(.096,.896,'Unresolved',fontsize=9.5,color=t['ink'])
  if upper:fig.text(.54,.896,'Lower triangle omitted by symmetry',fontsize=9.5,color=t['muted'])
  ax=fig.add_axes([.075,.09,.85,.783],facecolor=t['bg']);ax.set_aspect('equal')
  ax.set_xlim(.5,size+.5);ax.set_ylim(size+.5,.5)
  for c in cells:
   h,w,cat=c['height'],c['width'],c['category']
   if upper and h>w:continue
   ax.add_patch(Rectangle((w-.47,h-.47),.94,.94,facecolor=t.get(cat,t['loss']),edgecolor='none'))
   if cat in ('multiple','three','many'):
    ax.text(w,h,str(c['move_count']),ha='center',va='center',fontsize=5.5,color=accent_ink(t[cat]),weight='bold')
   elif cat=='loss':ax.text(w,h,'×',ha='center',va='center',fontsize=6.5,color='#465557')
   if show_priorities and c.get('priority'):
    if c['priority_running']:ax.add_patch(Rectangle((w-.49,h-.49),.98,.98,facecolor='none',edgecolor=t['priority'],linewidth=1.25,zorder=4))
    ax.text(w,h,'P'+str(c['priority']),ha='center',va='center',fontsize=4.8,color=t['priority'],weight='bold')
  if upper:ax.plot([.5,size+.5],[.5,size+.5],color=t['muted'],linewidth=.6,alpha=.35)
  ticks=sorted({1,size,*range(5,size+1,5)})
  ax.set_xticks(ticks);ax.set_yticks(ticks);ax.tick_params(length=0,pad=7,labelsize=8,colors=t['muted'])
  ax.set_xlabel('Width',fontsize=10,color=t['muted'],labelpad=12)
  ax.set_ylabel('Height',fontsize=10,color=t['muted'],labelpad=12)
  for spine in ax.spines.values():spine.set_visible(False)
  if show_priorities:fig.text(.925,.025,'P1–P9: priority   ·   outlined: running',ha='right',fontsize=8,color=t['muted'])
  png=output/f'porcelain-{size}x{size}-{layout}.png';svg=png.with_suffix('.svg')
  fig.savefig(png,dpi=180,facecolor=t['bg']);fig.savefig(svg,facecolor=t['bg']);plt.close(fig)
  svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--snapshot-dir',required=True,type=Path)
 p.add_argument('--no-priorities',action='store_true');p.add_argument('--known-squares',action='store_true')
 p.add_argument('--size',type=int,default=60);p.add_argument('--layouts',nargs='+',choices=['full','triangle'],default=['full'])
 a=p.parse_args();out=a.snapshot_dir
 if not 1<=a.size<=62:p.error('Size must be 1..62')
 # Public report figures are always clean and include the established square theorem.
 public=(out/'report.json').exists()
 a.no_priorities=a.no_priorities or public
 a.known_squares=a.known_squares or public
 data=json.loads((out/'results.snapshot.json').read_text())
 status=json.loads((out/'status.snapshot.json').read_text());sequence=json.loads((out/'sequence.snapshot.json').read_text())
 cells=normalize(data,a.size,a.size)
 square_completions=apply_square_theorem(cells) if a.known_squares else []
 priorities=[] if a.no_priorities else annotate_priorities(cells,status,{'next_candidates':sequence.get('queue',[])})
 for layout in a.layouts:draw(cells,out,layout,a.size,show_priorities=not a.no_priorities)
 visible=[c for c in cells if c['height']<=c['width']]
 metadata={'grid':{'height':a.size,'width':a.size},'triangle_policy':'Show h<=w when requested; square-theorem supplementation is separately recorded.',
 'full_categories':dict(Counter(c['category'] for c in cells)),
 'triangle_categories':dict(Counter(c['category'] for c in visible)),
 'priorities':priorities if not a.no_priorities else [],'priority_overlay':not a.no_priorities,
 'known_square_theorem':a.known_squares,'theorem_completed_square_sizes':square_completions,
 'source_manifest':'manifest.json',
 'unknown_policy':'Missing nonsquare boards remain gray; optional proved-square supplementation is recorded separately.'}
 (out/f'square-{a.size}x{a.size}-manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
 print(json.dumps(metadata))

if __name__=='__main__':main()
