#!/usr/bin/env python3
"""Isolated presentation studies. Does not modify the production plotter or atlas."""
import argparse,hashlib,json,os,sys
from collections import Counter
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/chomp-matplotlib-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plot_chomp_campaign import normalize,annotate_priorities

THEMES={
 'porcelain':dict(name='A / PORCELAIN',description='Muted teal, amber and plum. A quieter view of the search landscape.',bg='#FAF8F3',ink='#263D40',muted='#687A79',one='#B7D6CF',multiple='#D79963',three='#81639C',many='#A94E55',unknown='#E5E5E0',loss='#FFFFFF',grid='#FAF8F3',on_accent='#FFFFFF',priority='#334D50'),
 'blueprint':dict(name='B / BLUEPRINT',description='A blue palette with clear accents for multiple winning openings.',bg='#F7FAFD',ink='#20374E',muted='#6C7E90',one='#C8DEEF',multiple='#3574AF',three='#9B617C',many='#B74E4B',unknown='#E8EDF1',loss='#FFFFFF',grid='#F7FAFD',on_accent='#FFFFFF',priority='#29445E'),
 'midnight':dict(name='C / MIDNIGHT',description='Gold and lavender on a dark canvas. Designed for viewing on screen.',bg='#111C29',ink='#E8EFF4',muted='#94A6B6',one='#355B6C',multiple='#E0B16B',three='#B1A0E4',many='#DF857F',unknown='#26323F',loss='#F0F1ED',grid='#111C29',on_accent='#172432',priority='#D7E5F0')}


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


def render(cells,theme,png,svg):
 t=dict(theme,zero=theme['loss'])
 with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','axes.unicode_minus':False}):
  fig=plt.figure(figsize=(14,9),facecolor=t['bg'])
  fig.text(.065,.957,'CHOMP   /   VISUAL STUDY',fontsize=8,color=t['muted'],weight='medium')
  fig.text(.065,.905,'Winning openings in Chomp',fontsize=23,color=t['ink'],weight='bold')
  fig.text(.935,.917,t['name'],ha='right',fontsize=12,color=t['ink'],weight='bold')
  fig.text(.065,.862,t['description'],fontsize=10,color=t['muted'])
  counts=Counter(c['category'] for c in cells)
  legend=[('one','1 winning move'),('multiple','2 winning moves'),('three','3 winning moves'),('unknown','Unresolved'),('loss','1×1: losing')]
  if counts['many']:legend.insert(3,('many','4+ winning moves'))
  for i,(cat,label) in enumerate(legend):
   x=.065+i*.18
   fig.add_artist(Rectangle((x,.803),.013,.014,transform=fig.transFigure,facecolor=t[cat],edgecolor=t['muted'] if cat=='loss' else 'none',linewidth=.5))
   fig.text(x+.02,.804,label,fontsize=10,color=t['ink'])
   fig.text(x+.02,.781,f"{counts[cat]:,} {'board' if counts[cat]==1 else 'boards'}",fontsize=7.5,color=t['muted'])
  ax=fig.add_axes([.065,.178,.87,.555],facecolor=t['bg'])
  ax.set_xlim(.5,62.5);ax.set_ylim(32.5,.5);ax.set_aspect('equal')
  for c in cells:
   h,w=c['height'],c['width'];cat=c['category']
   ax.add_patch(Rectangle((w-.47,h-.47),.94,.94,facecolor=t[cat],edgecolor='none'))
   if cat in ('multiple','three','many'):
    ax.text(w,h,str(c['move_count']),ha='center',va='center',fontsize=6.0,color=accent_ink(t[cat]),weight='bold')
   elif cat=='loss':ax.text(w,h,'×',ha='center',va='center',fontsize=6.5,color='#465557')
   if c.get('priority'):
    if c['priority_running']:
     ax.add_patch(Rectangle((w-.49,h-.49),.98,.98,facecolor='none',edgecolor=t['priority'],linewidth=1.3,zorder=4))
    ax.text(w,h,'P'+str(c['priority']),ha='center',va='center',fontsize=5.0,color=t['priority'],weight='bold')
  ticks=[1,5,10,15,20,25,30,35,40,45,50,55,60,62]
  ax.set_xticks(ticks);ax.set_yticks([1,5,10,15,20,25,30,32])
  ax.tick_params(axis='both',length=0,pad=7,labelsize=8,colors=t['muted'])
  ax.set_xlabel('Width  w',color=t['muted'],fontsize=9,labelpad=10)
  ax.set_ylabel('Height  h',color=t['muted'],fontsize=9,labelpad=10)
  for spine in ax.spines.values():spine.set_visible(False)
  fig.add_artist(plt.Line2D([.065,.935],[.125,.125],transform=fig.transFigure,color=t['unknown'],linewidth=1))
  fig.text(.065,.091,'Numbers = winning moves. Single-move labels and transpose marks omitted.',fontsize=8,color=t['muted'])
  fig.text(.065,.064,'P1–P9 = priority; outlined = running; gray = unresolved.',fontsize=8,color=t['muted'])
  fig.text(.935,.091,'DESIGN PREVIEW',ha='right',fontsize=8,color=t['muted'],weight='bold')
  fig.text(.935,.064,'Fixed snapshot / separate from the live experiment',ha='right',fontsize=8,color=t['muted'])
  fig.savefig(png,dpi=180,facecolor=t['bg']);fig.savefig(svg,facecolor=t['bg']);plt.close(fig)
  svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--results',required=True,type=Path);p.add_argument('--status',required=True,type=Path)
 p.add_argument('--sequence',required=True,type=Path);p.add_argument('--output-dir',required=True,type=Path)
 a=p.parse_args();out=a.output_dir;out.mkdir(parents=True,exist_ok=True)
 production=Path(__file__).resolve().parents[1]/'results/rectangles-20261203'
 if out.resolve()==production or production in out.resolve().parents:raise ValueError('Preview output must be separate from production results')
 payload={name:path.read_bytes() for name,path in [('results',a.results),('status',a.status),('sequence',a.sequence)]}
 for name,data in payload.items():(out/(name+'.snapshot.json')).write_bytes(data)
 data=json.loads(payload['results']);status=json.loads(payload['status']);sequence=json.loads(payload['sequence'])
 cells=normalize(data,32,62)
 priorities=annotate_priorities(cells,status,{'next_candidates':sequence.get('queue',[])})
 manifest={'purpose':'presentation study only; production files unchanged','grid':{'height':32,'width':62},'source_sha256':hashlib.sha256(payload['results']).hexdigest(),'source_updated_at':data.get('updated_at'),'categories':dict(Counter(c['category'] for c in cells)),'priorities':priorities,'themes':THEMES,'semantic_policy':'Recorded results only, plus poisoned singleton. No inferred square results. Missing cells stay unknown. Omitted one-count and transpose text change presentation only.'}
 (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 paths=[]
 for name,t in THEMES.items():
  path=out/(name+'.png');render(cells,t,path,out/(name+'.svg'));paths.append(path)
 # Comparison sheet uses the exact rendered figures, rather than recoloring data.
 from PIL import Image
 thumbs=[]
 for path in paths:
  im=Image.open(path).convert('RGB');im.thumbnail((1500,965));thumbs.append(im)
 sheet=Image.new('RGB',(1500,sum(im.height for im in thumbs)+32),'#E6E8E9')
 y=8
 for im in thumbs:sheet.paste(im,((1500-im.width)//2,y));y+=im.height+8
 sheet.save(out/'comparison.png')
 print(json.dumps({'output_dir':str(out),'categories':manifest['categories'],'priorities':priorities},ensure_ascii=False))

if __name__=='__main__':main()
