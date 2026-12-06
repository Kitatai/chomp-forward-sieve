#!/usr/bin/env python3
"""Validate completed records and atomically refresh the public atlas and README."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from render_atlas import render_report
from update_readme_results import canonical_boards
from verify_padhi_results import verify

ROOT=Path(__file__).resolve().parents[1]


def publish(campaign,destination):
    raw=(campaign/'results.json').read_bytes();data=json.loads(raw)
    canonical_boards(data,limit=max((max(b["height"],b["width"]) for b in data["boards"]),default=60))
    ref=json.loads((ROOT/'results/research/padhi-reference.json').read_text());verify(data,ref)
    files=['render_atlas.py','survey_plan.py','export_chomp_campaign.py','update_readme_results.py']
    signature=hashlib.sha256(raw+b''.join(Path(__file__).with_name(n).read_bytes() for n in files)).hexdigest()
    report=json.loads((destination/'report.json').read_text())
    if report.get('publication_signature')==signature and (destination/'winning-openings.png').exists():return
    previous=json.loads((destination/'results.json').read_text())
    old={(b['height'],b['width']):b['moves'] for b in previous['boards']}
    new={(b['height'],b['width']):b['moves'] for b in data['boards']}
    if any(k not in new or new[k]!=moves for k,moves in old.items()):raise ValueError('Publication would lose or change a confirmed result')
    report.update(source_results_sha256=hashlib.sha256(raw).hexdigest(),snapshot_updated_at=data.get('updated_at'),
                  publication_signature=signature,scope='Completed results, automatically published after validation; Git preserves earlier versions.')
    measured={(r['height'],r['width']):r for r in report.get('additional_runs',[])}
    status=json.loads((campaign/'status.json').read_text()) if (campaign/'status.json').exists() else {}
    manifest=json.loads((campaign/'manifest.json').read_text()) if (campaign/'manifest.json').exists() else {}
    for job in status.get('jobs',[]):
        key=(job['height'],job['width'])
        if job['state']=='done' and key in new and 'max_rss_kib' in job:
            measured[key]={'height':key[0],'width':key[1],'wall_seconds':job['elapsed_seconds'],
                           'max_rss_kib':job['max_rss_kib'],'winning_moves':new[key],
                           'solver_sha256':manifest.get('solver_sha256'),'engine':job.get('forward_mode'),
                           'pause_included':False,'time_scope':'solver process elapsed wall clock'}
    report['additional_runs']=[measured[k] for k in sorted(measured)]
    with tempfile.TemporaryDirectory(prefix='.publish-',dir=campaign) as temporary:
        stage=Path(temporary)
        (stage/'results.json').write_bytes(raw)
        (stage/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        (stage/'manifest.json').write_text(json.dumps({'source_results_sha256':report['source_results_sha256'],
            'source_updated_at':data.get('updated_at'),'results_file':'results.json','measurement_file':'report.json',
            'display_height':60,'display_width':60,'status':'automatically updated, completed records only'},indent=2)+'\n')
        render_report(data,stage)
        # Publish generated artifacts only after validation and successful rendering.
        for artifact in stage.iterdir():os.replace(artifact,destination/artifact.name)
    subprocess.run(['python3',str(ROOT/'scripts/verify_padhi_results.py'),'--output',str(ROOT/'results/research/padhi-agreement.json'),'--document'],check=True)
    subprocess.run(['python3',str(ROOT/'scripts/update_readme_results.py'),'--report-dir',str(destination)],check=True)
    print('Published',len(data['boards']),'confirmed boards',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--campaign',type=Path,required=True);p.add_argument('--destination',type=Path,required=True)
    a=p.parse_args();a.destination.mkdir(parents=True,exist_ok=True)
    publish(a.campaign.resolve(),a.destination.resolve())


if __name__=='__main__':main()
