"""Shared, reproducible memory and per-board time estimates for the atlas and queue."""
import json
import math
from pathlib import Path

BUDGET=40*1024**3
SECONDS=24*3600
CALIBRATION=Path(__file__).resolve().parents[1]/'results/research/runtime-calibration.json'


def checkpoint_plan(h,w,budget):
    for c in range(w-1,0,-1):
        arena=16*((math.comb(h-1+c,h-1)+63)//64)
        if arena+64*1024**2<=budget and math.comb(h-1+w-c,w-c)<=1000000:
            return {'height':h,'width':w,'checkpoint':c,'estimated_peak_bytes':arena+64*1024**2}
    return None


def forecast(h,w,budget=BUDGET):
    from run_chomp_campaign import peak_bytes
    samples=json.loads(CALIBRATION.read_text())['runs']
    rate=max(r['wall_seconds']/math.comb(r['height']+r['width'],r['height']) for r in samples)
    normal=peak_bytes(h,w)<=budget
    plan=None if normal else checkpoint_plan(h,w,budget)
    if not normal and plan is None:return None
    chunks=0
    if plan:
        c=plan['checkpoint'];capacity=math.comb(h-1+c,h-1)
        chunks=sum((math.comb(h-1+p,h-1)+capacity-1)//capacity for p in range(c+1,w+1))
    return {'height':h,'width':w,'checkpoint':plan['checkpoint'] if plan else None,
            'estimated_peak_bytes':peak_bytes(h,w) if normal else plan['estimated_peak_bytes'],
            'late_chunks':chunks,'estimated_seconds':rate*math.comb(h+w,h)*max(1,chunks/6)}


def candidates(known,size=60,budget=BUDGET,seconds=SECONDS):
    result=[]
    for h in range(4,size+1):
        for w in range(h+1,size+1):
            if (h,w) in known:continue
            plan=forecast(h,w,budget)
            if plan is None or plan['estimated_seconds']>seconds:continue
            if plan['checkpoint'] is None and math.comb(h+w,h)<=2**64-64:
                plan['engine']='forward'
            elif plan['checkpoint'] is not None and math.comb(h+w,h)<=2**64-64:
                plan['engine']='segmented'
            else:
                plan['engine']='recursive'
            if plan['engine']=='recursive':
                dense=(math.comb(h+w,h)+3)//4
                plan['cache_mib']=None if dense+64*1024**2<=budget else min(4096,(budget-64*1024**2)//1024**2)
                plan['estimated_peak_bytes']=dense+64*1024**2 if plan['cache_mib'] is None else plan['cache_mib']*1024**2+64*1024**2
                plan['checkpoint']=None
            result.append(plan)
    # Wide-key edge first, shallow heights first, largest width first.
    return sorted(result,key=lambda j:(j['height']+j['width']<=63,j['height'] if j['height']+j['width']>63 else 0,
                                      -j['width'] if j['height']+j['width']>63 else math.comb(j['height']+j['width'],j['height'])))


def wide_hour_candidates(known,budget=BUDGET):
    """Conservative first targets from measured wide-board screening.

    Each produces all smaller rectangular opening lists. Timeout is enforced
    by the runner; forecasts do not affect game classifications.
    """
    from run_chomp_campaign import peak_bytes
    targets=[(4,3000),(5,750),(6,300),(7,165),(8,109),(9,80),(10,63)]
    return [dict(height=h,width=w,checkpoint=None,engine='forward',
                 estimated_peak_bytes=peak_bytes(h,w),estimated_seconds=3600,
                 reason='wide-board one-hour first target')
            for h,w in targets if (h,w) not in known and peak_bytes(h,w)<=budget]
