#!/usr/bin/env python3
"""Render the adopted Chomp results atlas."""
import argparse,json,os,hashlib,math
from collections import Counter
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/chomp-matplotlib-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.collections import LineCollection
from plot_chomp_campaign import normalize,annotate_priorities



ATLAS_COLORS=dict(bg='#FAF8F3',ink='#263D40',muted='#687A79',one='#B7D6CF',
                  multiple='#D79963',three='#81639C',many='#A94E55',unknown='#E5E5E0',
                  loss='#FFFFFF',grid='#FAF8F3',priority='#334D50')


def accent_ink(hex_color):
    def luminance(value):
        rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)]
        linear=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]
        return sum(x*w for x,w in zip(linear,(.2126,.7152,.0722)))
    background=luminance(hex_color)
    def contrast(ink):
        foreground=luminance(ink)
        return (max(background,foreground)+.05)/(min(background,foreground)+.05)
    return max(('#172432','#FFFFFF'),key=contrast)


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



def resource_envelope(size,budget=40*1024**3):
    """Conservative per-board 24-hour forecast, additionally limited by memory."""
    from run_chomp_campaign import peak_bytes
    from run_chomp_sequence import checkpoint_plan
    calibration_path=Path(__file__).resolve().parents[1]/'results/atlas/report.json'
    calibration=json.loads(calibration_path.read_text())
    samples=[r for r in calibration['large_runs']
             if r['engine']=='checkpoint-segmented-20' and not r['pause_included']]
    seconds_per_state=max(r['wall_seconds']/math.comb(r['height']+r['width'],r['height']) for r in samples)
    canonical={}
    forecasts=[]
    for h in range(1,size+1):
        for w in range(h,size+1):
            normal=peak_bytes(h,w)<=budget
            plan=None if normal else checkpoint_plan(h,w,budget)
            chunks=0
            if plan:
                c=plan['checkpoint'];capacity=math.comb(h-1+c,h-1)
                chunks=sum((math.comb(h-1+p,h-1)+capacity-1)//capacity for p in range(c+1,w+1))
            # Linear replay penalty is deliberately conservative; not a fitted runtime law.
            seconds=seconds_per_state*math.comb(h+w,h)*max(1,chunks/6)
            canonical[h,w]=(normal or plan is not None) and seconds<=86400
            if normal or plan is not None:
                forecasts.append({'height':h,'width':w,'checkpoint':plan['checkpoint'] if plan else None,
                                  'late_chunks':chunks,'estimated_seconds':seconds})
    feasible={(h,w) for h in range(1,size+1) for w in range(1,size+1)
              if canonical[tuple(sorted((h,w))) ]}
    segments=[]
    # Internal cell edges only: the chart edge is not a resource limit.
    for h,w in sorted(feasible):
        for dh,dw,edge in [(0,1,[(w+.5,h-.5),(w+.5,h+.5)]),
                           (0,-1,[(w-.5,h-.5),(w-.5,h+.5)]),
                           (1,0,[(w-.5,h+.5),(w+.5,h+.5)]),
                           (-1,0,[(w-.5,h-.5),(w+.5,h-.5)])]:
            neighbor=(h+dh,w+dw)
            if 1<=neighbor[0]<=size and 1<=neighbor[1]<=size and neighbor not in feasible:
                segments.append(edge)
    return {'planning_budget_bytes':budget,'os_memory_limit_bytes':45000000000,
            'policy':'Estimated <=24 hours per board and within memory budget; conservative extrapolation, not a guarantee. Key-width restrictions excluded; some boards require wider-key support.',
            'per_board_time_limit_seconds':86400,
            'runtime_model':{'formula':'C(h+w,h) * seconds_per_state * max(1, late_chunks/6)',
                             'seconds_per_state':seconds_per_state,
                             'calibration_runs':samples,
                             'calibration_sha256':hashlib.sha256(calibration_path.read_bytes()).hexdigest(),
                             'limitation':'Heuristic extrapolation; linear chunk penalty is conservative, unvalidated for large chunk counts. Not a statistical confidence bound.'},
            'memory_feasible_board_forecasts':forecasts,
            'feasible_canonical_boards':[list(k) for k,v in sorted(canonical.items()) if v],
            'frontier_segments':segments,
            'planner_source_sha256':{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                     for name in ('run_chomp_campaign.py','run_chomp_sequence.py')}}


def draw(cells,output,layout,size,show_priorities=True,envelope=None):
 t=ATLAS_COLORS;upper=layout=='triangle'
 with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','hatch.linewidth':.45}):
  fig=plt.figure(figsize=(14,15.2),facecolor=t['bg'])
  fig.text(.075,.957,'Number of Winning First Moves by Chomp Board Size',fontsize=17,color=t['ink'],weight='bold')
  row=[('one','1 winning move'),('multiple','2 winning moves'),('three','3 winning moves'),('loss','1×1: losing')]
  for x,(cat,label) in zip([.075,.30,.54,.78],row):
   fig.add_artist(Rectangle((x,.923),.013,.012,transform=fig.transFigure,facecolor=t[cat],edgecolor=t['muted'] if cat=='loss' else 'none',linewidth=.5))
   fig.text(x+.021,.924,label,fontsize=9.5,color=t['ink'])
  fig.add_artist(Rectangle((.075,.895),.013,.012,transform=fig.transFigure,facecolor=t['unknown'],edgecolor='none'))
  fig.text(.096,.896,'Unresolved',fontsize=9.5,color=t['ink'])
  if envelope:
   fig.add_artist(plt.Line2D([.30,.33],[.901,.901],transform=fig.transFigure,color='#547480',linewidth=1.25,linestyle='--'))
   fig.text(.345,.896,'Estimated ≤24 h per board',fontsize=9.5,color=t['ink'])
  if upper:fig.text(.66,.896,'Transpose omitted',fontsize=9.5,color=t['muted'])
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
  if envelope:
   segments=envelope['frontier_segments']
   if upper:segments=[e for e in segments if all(y<=x for x,y in e)]
   ax.add_collection(LineCollection(segments,colors='#547480',linewidths=1.25,linestyles='--',zorder=5))
  if upper:ax.plot([.5,size+.5],[.5,size+.5],color=t['muted'],linewidth=.6,alpha=.35)
  ticks=sorted({1,size,*range(5,size+1,5)})
  ax.set_xticks(ticks);ax.set_yticks(ticks);ax.tick_params(length=0,pad=7,labelsize=8,colors=t['muted'])
  ax.set_xlabel('Width',fontsize=10,color=t['muted'],labelpad=12)
  ax.set_ylabel('Height',fontsize=10,color=t['muted'],labelpad=12)
  for spine in ax.spines.values():spine.set_visible(False)
  if envelope:fig.text(.075,.025,f"{envelope['planning_budget_bytes']/1024**3:g} GiB budget · 24 h per board estimate · not a guarantee",fontsize=8,color=t['muted'])
  if show_priorities:fig.text(.925,.025,'P1–P9: priority   ·   outlined: running',ha='right',fontsize=8,color=t['muted'])
  png=output/f'porcelain-{size}x{size}-{layout}.png';svg=png.with_suffix('.svg')
  fig.savefig(png,dpi=180,facecolor=t['bg']);fig.savefig(svg,facecolor=t['bg']);plt.close(fig)
  svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--snapshot-dir',required=True,type=Path)
 p.add_argument('--resource-envelope',action='store_true');p.add_argument('--memory-bytes',type=int,default=40*1024**3)
 p.add_argument('--no-priorities',action='store_true');p.add_argument('--known-squares',action='store_true')
 p.add_argument('--size',type=int,default=60);p.add_argument('--layouts',nargs='+',choices=['full','triangle'],default=['full'])
 a=p.parse_args();out=a.snapshot_dir
 if not 1<=a.size<=62:p.error('Size must be 1..62')
 # Public report figures are always clean and include the established square theorem.
 public=(out/'report.json').exists()
 a.no_priorities=a.no_priorities or public
 a.known_squares=a.known_squares or public
 a.resource_envelope=a.resource_envelope or public
 if a.memory_bytes<=64*1024**2:p.error('Memory budget is too small')
 data=json.loads((out/('results.json' if public else 'results.snapshot.json')).read_text())
 status={} if public else json.loads((out/'status.snapshot.json').read_text())
 sequence={} if public else json.loads((out/'sequence.snapshot.json').read_text())
 cells=normalize(data,a.size,a.size)
 square_completions=apply_square_theorem(cells) if a.known_squares else []
 priorities=[] if a.no_priorities else annotate_priorities(cells,status,{'next_candidates':sequence.get('queue',[])})
 envelope=resource_envelope(a.size,a.memory_bytes) if a.resource_envelope else None
 for layout in a.layouts:draw(cells,out,layout,a.size,show_priorities=not a.no_priorities,envelope=envelope)
 visible=[c for c in cells if c['height']<=c['width']]
 metadata={'grid':{'height':a.size,'width':a.size},'triangle_policy':'Show h<=w when requested; square-theorem supplementation is separately recorded.',
 'full_categories':dict(Counter(c['category'] for c in cells)),
 'triangle_categories':dict(Counter(c['category'] for c in visible)),
 'priorities':priorities if not a.no_priorities else [],'priority_overlay':not a.no_priorities,
 'known_square_theorem':a.known_squares,'theorem_completed_square_sizes':square_completions,
 'resource_envelope':envelope,
 'source_manifest':'manifest.json',
 'unknown_policy':'Missing nonsquare boards remain gray; optional proved-square supplementation is recorded separately.'}
 (out/f'square-{a.size}x{a.size}-manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
 print(json.dumps({'grid':metadata['grid'],'priority_overlay':metadata['priority_overlay'],'theorem_completed_square_count':len(square_completions),'resource_envelope':bool(envelope)}))

if __name__=='__main__':main()
