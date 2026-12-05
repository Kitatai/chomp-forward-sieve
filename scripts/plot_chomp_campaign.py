#!/usr/bin/env python3
"""Render only recorded Chomp campaign results; never infer missing moves.

Input: {"boards": [{"height": 3, "width": 5, "moves": [[1, 2]],
                     "source_job": "job-1", "derived_transpose": false}]}
Move coordinates are zero based. Missing boards remain gray, including timeouts.
The poisoned singleton 1x1 is the sole built-in known result.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import sys
import tempfile
import textwrap

os.environ.setdefault("MPLCONFIGDIR", "/tmp/chomp-matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.backends.backend_pdf import PdfPages

COLORS = {"one": "#4ed7f1", "multiple": "#f4631e", "three": "#9b6de3", "many": "#e24a4a", "unknown": "#d9d9d9",
          "loss": "#ffffff", "zero": "#ffffff"}
LABELS = {"one": "1 winning move", "multiple": "2 winning moves", "three": "3 winning moves", "many": "4+ winning moves",
          "unknown": "Unsearched / unavailable / timeout", "loss": "1x1: L (no legal move)",
          "zero": "Recorded 0 winning moves"}


def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def source_text(source):
    return source if isinstance(source, str) else json.dumps(source, ensure_ascii=False, sort_keys=True)


def require_int(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}: {value!r}")
    return value


def normalize(data, height, width, crop_stats=None):
    if not isinstance(data, dict) or not isinstance(data.get("boards"), list):
        raise ValueError('Results must be an object containing a "boards" list')
    recorded = {}
    seen = set()
    excluded = 0
    for number, board in enumerate(data["boards"]):
        if not isinstance(board, dict):
            raise ValueError(f"boards[{number}] must be an object")
        h = require_int(board.get("height"), "height", 1)
        w = require_int(board.get("width"), "width", 1)
        raw_moves = board.get("moves")
        if not isinstance(raw_moves, list):
            raise ValueError(f"Board {h}x{w} must have a completed moves list")
        moves = []
        for move in raw_moves:
            if not isinstance(move, (list, tuple)) or len(move) != 2:
                raise ValueError(f"Invalid move in {h}x{w}: {move!r}")
            r = require_int(move[0], "move row")
            c = require_int(move[1], "move column")
            if r >= h or c >= w or (r == 0 and c == 0):
                raise ValueError(f"Move {(r,c)} outside {h}x{w}, or poisoned cell")
            moves.append([r, c])
        if len({tuple(m) for m in moves}) != len(moves):
            raise ValueError(f"Duplicate winning move in {h}x{w}")
        moves.sort()
        derived = board.get("derived_transpose", False)
        if type(derived) is not bool:
            raise ValueError(f"derived_transpose for {h}x{w} must be boolean")
        if (h, w) in seen:
            raise ValueError(f"Duplicate board {h}x{w}; resolve provenance before plotting")
        if h == w == 1 and moves:
            raise ValueError("1x1 cannot have a legal move")
        seen.add((h,w))
        # Validate the ORIGINAL board and all its moves before cropping.
        # An out-of-grid transpose is valid input, not an unknown plotted cell.
        if h > height or w > width:
            excluded += 1
            continue
        recorded[h, w] = dict(height=h, width=w, moves=moves,
                              source_job=source_text(board.get("source_job", "unspecified")),
                              derived_transpose=derived, recorded=True)
    if crop_stats is not None:
        crop_stats.update(height_min=1,height_max=height,width_min=1,width_max=width,
                          input_records=len(data["boards"]),included_records=len(recorded),
                          excluded_records=excluded,
                          policy="Validate all records and moves, then exclude boards outside the display grid")
    cells = []
    for h in range(1, height + 1):
        for w in range(1, width + 1):
            item = recorded.get((h, w), dict(height=h, width=w, moves=None, source_job="", derived_transpose=False, recorded=False)).copy()
            if h == w == 1:
                item["moves"] = []
                item["source_job"] = item["source_job"] or "known poisoned singleton"
                item["category"] = "loss"
            elif item["moves"] is None:
                item["category"] = "unknown"
            else:
                count = len(item["moves"])
                item["category"] = "one" if count == 1 else "multiple" if count == 2 else "three" if count == 3 else "many" if count >= 4 else "zero"
            item["move_count"] = None if item["moves"] is None else len(item["moves"])
            cells.append(item)
    codes={}
    for cell in cells:
        source=cell["source_job"]
        if source and source not in codes: codes[source]=f"J{len(codes)+1}"
        cell["source_code"]=codes.get(source,"")
    return cells


def annotate_priorities(cells,status,autopilot=None,sequence=None):
    """Overlay actual scheduled targets; never turn a priority into a result."""
    by_board={(c['height'],c['width']):c for c in cells}
    for c in cells:c.update(priority=None,priority_running=False)
    candidates=[]
    if isinstance(status,dict):
        if status.get('state')=='running':
            candidates.extend((j,True) for j in status.get('active',[]))
            candidates.extend((j,False) for j in status.get('jobs',[]) if j.get('state')=='pending')
    if isinstance(sequence,dict) and sequence.get('state')=='running':
        candidates.extend((j,False) for j in sequence.get('queue',[]))
    elif isinstance(autopilot,dict):
        candidates.extend((j,False) for j in autopilot.get('next_candidates',[]))
    selected=[];seen=set()
    for candidate,running in candidates:
        key=(candidate.get('height'),candidate.get('width'))
        cell=by_board.get(key)
        if key in seen or not cell or cell['category']!='unknown':continue
        seen.add(key);rank=len(selected)+1
        cell.update(priority=rank,priority_running=running)
        selected.append({'rank':rank,'height':key[0],'width':key[1],'running':running})
        if rank==9:break
    return selected



def load_sequence_status(explicit, campaign, status):
    """Resolve the frozen solver's owning sequence, rejecting unrelated queues."""
    if explicit:
        path=Path(explicit)
    else:
        manifest=campaign/'manifest.json'
        if not manifest.exists():return None,None
        metadata=load_json(manifest)
        solver=metadata.get('solver')
        if not isinstance(solver,str):return None,None
        path=Path(solver).parent.parent/'status.json'
    if not path.exists():
        if explicit:raise ValueError(f'Sequence status not found: {path}')
        return None,None
    sequence=load_json(path)
    if not isinstance(sequence,dict) or not isinstance(sequence.get('queue'),list):
        if explicit:raise ValueError('Sequence status must contain a queue list')
        return None,None
    if sequence.get('state')!='running':return None,None
    scope={(j.get('height'),j.get('width')) for j in (status or {}).get('active',[])+(status or {}).get('jobs',[])}
    if not explicit and tuple(sequence.get('active_board') or ()) not in scope:return None,None
    return sequence,path


def priority_text(cell):
    return ('P'+str(cell['priority'])+(' RUN' if cell['priority_running'] else ' planned')) if cell.get('priority') else ''


def move_text(cell):
    if cell["category"] == "unknown":
        return "Not recorded (unsearched, unavailable, or timeout)"
    if cell["category"] == "loss":
        return "L: no legal moves"
    return ", ".join(f"({r},{c})" for r, c in cell["moves"]) or "0 winning moves recorded"


def tooltip(cell):
    origin = "transpose-derived" if cell["derived_transpose"] else "direct" if cell["recorded"] else "known singleton" if cell["category"] == "loss" else "unrecorded"
    return (f"{cell['height']}x{cell['width']} | {move_text(cell)} | "
            f"source: {cell['source_job'] or 'none'} | {origin} | {priority_text(cell)}")


def decorate(ax, width, height, cells, detailed=False):
    ax.set_xlim(.5, width + .5)
    ax.set_xticks(range(1, width + 1))
    ax.tick_params(axis="both", labelsize=7 if detailed else 8, length=2)
    ax.set_xlabel("Board width (columns)", fontsize=10)
    ax.set_ylabel("Board height (rows)", fontsize=10)
    ax.set_title("Chomp winning openings — recorded results only\n"
                 "Moves are zero based; superscript T = transpose-derived; missing / timed out = gray", fontsize=12, pad=12)
    handles = [Patch(facecolor=COLORS[k], edgecolor="#555555", label=LABELS[k] + f" ({sum(c['category']==k for c in cells)})") for k in ("one", "multiple", "three", "many", "unknown", "loss")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, -.045), ncol=6, fontsize=9, frameon=False)


def draw_overview(cells, height, width, output, dpi):
    fig, ax = plt.subplots(figsize=(max(12, width * .48), max(7, height * .43)))
    ax.set_ylim(height + .5, .5)
    ax.set_yticks(range(1, height + 1))
    for cell in cells:
        h, w, cat = cell["height"], cell["width"], cell["category"]
        ax.add_patch(Rectangle((w-.5, h-.5), 1, 1, facecolor=COLORS[cat], edgecolor="#777777", linewidth=.3))
        label = ("P"+str(cell["priority"])+( "*" if cell["priority_running"] else "")) if cell.get("priority") else "L" if cat == "loss" else "·" if cat == "unknown" else str(cell["move_count"])
        if cell["derived_transpose"]:
            label += "$^{T}$"
        ax.text(w, h, label, ha="center", va="center", fontsize=8, color="#111111",fontweight="bold" if cell.get("priority") else "normal")
    decorate(ax, width, height, cells)
    ax.text(.5, -.095, "Numbers = winning moves; P1-P9 = scheduled priority (* = running), still unknown. Full lists: SVG / PDF / HTML / CSV.", transform=ax.transAxes,
            ha="center", fontsize=9)
    fig.subplots_adjust(left=.035, right=.995, top=.93, bottom=.105)
    fig.savefig(output, dpi=dpi, facecolor="white")
    plt.close(fig)


def draw_detail(cells, height, width, svg, pdf):
    by_board = {(c["height"], c["width"]): c for c in cells}
    # Allocate enough vertical space to print EVERY move in every cell.
    # Vector files remain legible under zoom; long lists are never truncated.
    row_sizes = []
    for h in range(1, height + 1):
        lines = max(max(1, len(by_board[h,w]["moves"] or [])) + bool(by_board[h,w]["source_code"]) for w in range(1, width+1))
        row_sizes.append(max(.38, .18 + lines * .105))
    bounds = [0.0]
    for size in row_sizes:
        bounds.append(bounds[-1] + size)
    fig, ax = plt.subplots(figsize=(max(12, width*.70), max(7, bounds[-1]+1.5)))
    ax.set_ylim(bounds[-1], 0)
    ax.set_yticks([(bounds[h-1]+bounds[h])/2 for h in range(1,height+1)])
    ax.set_yticklabels(range(1,height+1))
    for cell in cells:
        h,w,cat = cell["height"],cell["width"],cell["category"]
        lo,hi = bounds[h-1],bounds[h]
        rect = Rectangle((w-.5,lo),1,hi-lo,facecolor=COLORS[cat],edgecolor="#777777",linewidth=.3)
        rect.set_gid(f"board-{h}-{w}")
        ax.add_patch(rect)
        if cat == "unknown":
            text = priority_text(cell)+"\nunsearched" if cell.get("priority") else "unsearched"
        elif cat == "loss":
            text = "L"
        else:
            text = "\n".join(f"({r},{c})" for r,c in cell["moves"]) or "0"
        if cell["source_code"]:
            text += "\n[" + cell["source_code"] + (" T" if cell["derived_transpose"] else "") + "]"
        ax.text(w,(lo+hi)/2,text,ha="center",va="center",fontsize=5.5,linespacing=1.05)
    decorate(ax,width,height,cells,True)
    ax.text(.5,-.095,"Every move is listed. P1-P9 = priority; RUN = running, still unknown. [Jn] = source; T = transpose. Details in HTML/CSV.",
            transform=ax.transAxes,ha="center",fontsize=9)
    fig.subplots_adjust(left=.035,right=.995,top=.94,bottom=.11)
    # Text remains actual searchable SVG text; PDF embeds TrueType fonts.
    with matplotlib.rc_context({"svg.fonttype":"none", "pdf.fonttype":42}):
        fig.savefig(svg,facecolor="white")
        with PdfPages(pdf) as document:
            document.savefig(fig,facecolor="white")
            sources={c["source_code"]:c["source_job"] for c in cells if c["source_code"]}
            lines=["Source jobs — identifiers printed in each result cell", "T marks an explicitly recorded transpose-derived result.", ""]
            for code,source in sources.items():
                lines.extend(textwrap.wrap(f"{code}: {source}",width=105,subsequent_indent="    ") or [code])
                lines.append("")
            for first in range(0,len(lines),60):
                appendix=plt.figure(figsize=(8.27,11.69))
                appendix.text(.06,.95,"\n".join(lines[first:first+60]),ha="left",va="top",fontsize=8,linespacing=1.35)
                document.savefig(appendix,facecolor="white")
                plt.close(appendix)
    # Native SVG tooltips preserve the exact source and the complete move list.
    markup=svg.read_text(encoding="utf-8")
    for cell in cells:
        tag=f'<g id="board-{cell["height"]}-{cell["width"]}">'
        markup=markup.replace(tag,tag+"<title>"+html.escape(tooltip(cell))+"</title>",1)
    svg.write_text("\n".join(line.rstrip() for line in markup.splitlines())+"\n",encoding="utf-8")
    plt.close(fig)


def write_csv(cells,path):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["height","width","category","recorded","move_count","moves","source_code","source_job","derived_transpose","priority","priority_running"],lineterminator="\n")
        writer.writeheader()
        for cell in cells:
            row=cell.copy();row["moves"]=json.dumps(cell["moves"],separators=(",",":"))
            writer.writerow(row)


def write_html(cells,status,path,height,width,metadata):
    # JSON is embedded without allowing user-supplied strings to end the script.
    data=json.dumps(cells,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    css="""
:root{font-family:system-ui,sans-serif;color:#222;background:#fafafa}body{margin:20px}h1{font-size:24px}a{color:#0569a9}
.legend{display:flex;gap:18px;flex-wrap:wrap;margin:12px 0}.swatch{display:inline-block;width:18px;height:18px;border:1px solid #777;vertical-align:middle}
.scroll{max-width:100%;overflow:auto;border:1px solid #777}.grid{display:grid;grid-template-columns:35px repeat(WIDTH,38px);gap:1px;width:max-content;background:#777}
.cell,.axis{box-sizing:border-box;min-height:32px;display:flex;align-items:center;justify-content:center;font-size:12px;padding:3px}.cell{border:0;cursor:pointer;font-family:inherit;color:#222}.cell:hover,.cell:focus{outline:3px solid #222;outline-offset:-3px}.axis{background:white;font-weight:bold}
.detail{background:white;border:1px solid #aaa;padding:12px;margin:10px 0;min-height:56px;position:sticky;top:0;z-index:1;white-space:pre-wrap;overflow-wrap:anywhere}
input{font:inherit;padding:6px;width:min(700px,90%)}table{border-collapse:collapse;font-size:13px;width:100%;background:white}th,td{border:1px solid #ccc;padding:5px;text-align:left;vertical-align:top}th{position:sticky;top:0;background:#eee}td.moves{min-width:180px;overflow-wrap:anywhere}.tablewrap{max-height:65vh;overflow:auto;margin-top:10px}.muted{color:#555;font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere}sup{font-size:8px}
""".replace("WIDTH",str(width))
    legend="".join(f'<span><i class="swatch" style="background:{COLORS[k]}"></i> {html.escape(LABELS[k])}</span>' for k in ("one","multiple","three","many","unknown","loss"))
    status_text=html.escape(json.dumps(status,ensure_ascii=False,indent=2)) if status is not None else "No status file supplied."
    metadata_text=html.escape(json.dumps(metadata,ensure_ascii=False,indent=2))
    js=r"""
const cells=DATA, H=HEIGHT, W=WIDTH;
const colors=COLORS;
const grid=document.getElementById('grid'), detail=document.getElementById('detail');
function moves(c){return c.category==='unknown'?'Not recorded (unsearched, unavailable, or timeout)':c.category==='loss'?'L: no legal moves':c.moves.map(m=>'('+m.join(',')+')').join(', ')||'0 winning moves recorded'}
function origin(c){return c.derived_transpose?'transpose-derived':c.recorded?'direct':c.category==='loss'?'known singleton':'unrecorded'}
function priority(c){return c.priority?'P'+c.priority+(c.priority_running?' (running)':' (planned)'):''}
function show(c){detail.textContent=priority(c)+' '+c.height+' × '+c.width+' | '+moves(c)+'\nSource job: '+(c.source_job||'none')+' | '+origin(c)+(c.recorded?' | recorded':' | no campaign result');}
function axis(s){const d=document.createElement('div');d.className='axis';d.textContent=s;grid.append(d)}
axis('h / w');for(let w=1;w<=W;w++)axis(w);
for(let h=1;h<=H;h++){axis(h);for(let w=1;w<=W;w++){const c=cells[(h-1)*W+w-1],b=document.createElement('button');b.className='cell';b.style.background=colors[c.category];b.textContent=c.priority?'P'+c.priority+(c.priority_running?'*':''):c.category==='unknown'?'·':c.category==='loss'?'L':c.move_count;if(c.priority)b.style.fontWeight='bold';if(c.derived_transpose){const t=document.createElement('sup');t.textContent='T';b.append(t)}b.title=c.height+'x'+c.width+' | '+moves(c)+' | '+(c.source_job||'none')+' | '+origin(c)+' | '+priority(c);b.setAttribute('aria-label',b.title);b.onmouseenter=()=>show(c);b.onfocus=()=>show(c);b.onclick=()=>show(c);grid.append(b)}}
const tbody=document.getElementById('rows');
function render(){const q=document.getElementById('filter').value.toLowerCase();let count=0;tbody.replaceChildren();for(const c of cells){const vals=[c.height,c.width,priority(c),c.category,c.move_count??'',moves(c),c.source_job,origin(c)];if(q&&!vals.join(' ').toLowerCase().includes(q))continue;const tr=document.createElement('tr');vals.forEach((v,i)=>{const td=document.createElement('td');td.textContent=v;if(i===5)td.className='moves';tr.append(td)});tr.firstChild.style.background=colors[c.category];tbody.append(tr);count++}document.getElementById('count').textContent=count+' / '+cells.length+' boards shown'}
document.getElementById('filter').addEventListener('input',render);render();
""".replace("HEIGHT",str(height)).replace("WIDTH",str(width)).replace("COLORS",json.dumps(COLORS)).replace("DATA",data)
    page=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Chomp campaign — {height} × {width}</title><style>{css}</style>
<h1>Chomp winning openings: {height} rows × {width} columns</h1>
<p>Recorded results only. All move coordinates are <strong>zero based</strong>. T identifies a result recorded as transpose-derived; no extra transpose or mathematical prediction is generated here. Every missing result, including an unavailable or timed-out run, stays gray. The sole built-in result is the poisoned 1×1 singleton (L).</p>
<p class="muted">Display crop: heights 1–{height}, widths 1–{width}. Valid input records outside this grid excluded: {metadata["crop"]["excluded_records"]} (of {metadata["crop"]["input_records"]}).</p>
<div class="legend">{legend}</div><p class="muted">Grid numbers count winning moves. Hover, focus, or click any cell to read its complete list and source job. Gray dots mean unknown, not zero moves. P1–P9 mark the current scheduled priorities; * means running. Priorities can change as results arrive.</p>
<div id="detail" class="detail" aria-live="polite">Hover or select a board.</div><div class="scroll"><div id="grid" class="grid"></div></div>
<p><a href="chomp_winning_moves_overview.png">PNG overview</a> · <a href="chomp_winning_moves_detail.svg">SVG: every move</a> · <a href="chomp_winning_moves_detail.pdf">PDF: every move</a> · <a href="chomp_winning_moves.csv">CSV</a></p>
<h2>All boards, including unsearched boards</h2><label>Search height, width, moves, category, source, or “transpose”: <input id="filter" type="search" placeholder="e.g. transpose or (1,2)"></label><p id="count" class="muted"></p>
<div class="tablewrap"><table><thead><tr><th>Height</th><th>Width</th><th>Priority</th><th>State</th><th># moves</th><th>All moves (row,column)</th><th>Source job</th><th>Origin</th></tr></thead><tbody id="rows"></tbody></table></div>
<details><summary>Campaign status (informational; never used to infer results)</summary><pre>{status_text}</pre></details><details><summary>Artifact metadata</summary><pre>{metadata_text}</pre></details><script>{js}</script></html>'''
    path.write_text(page,encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results",type=Path,required=True)
    parser.add_argument("--status",type=Path)
    parser.add_argument("--sequence",type=Path,help="Full sequence status; otherwise detect it from the frozen solver path")
    parser.add_argument("--output-dir",type=Path,required=True)
    parser.add_argument("--height",type=int,default=32)
    parser.add_argument("--width",type=int,default=62)
    parser.add_argument("--dpi",type=int,default=160)
    args=parser.parse_args()
    if min(args.height,args.width,args.dpi)<1:
        parser.error("height, width and dpi must be positive")
    crop_stats={}
    raw_results=args.results.read_bytes()
    cells=normalize(json.loads(raw_results),args.height,args.width,crop_stats)
    raw_status=args.status.read_bytes() if args.status else None
    status=json.loads(raw_status) if raw_status is not None else None
    output=args.output_dir;output.mkdir(parents=True,exist_ok=True)
    auto_path=output/'autopilot.json'
    autopilot=load_json(auto_path) if auto_path.exists() else None
    sequence,sequence_path=load_sequence_status(args.sequence,output,status)
    priorities=annotate_priorities(cells,status,autopilot,sequence)
    metadata={"generated_utc":datetime.now(timezone.utc).isoformat(),"height":args.height,"width":args.width,
              "results_path":str(args.results.resolve()),"results_sha256":hashlib.sha256(raw_results).hexdigest(),
              "status_path":str(args.status.resolve()) if args.status else None,
              "status_sha256":hashlib.sha256(raw_status).hexdigest() if raw_status is not None else None,
              "source_codes":{c["source_code"]:c["source_job"] for c in cells if c["source_code"]},
              "crop":crop_stats,"priorities":priorities,
              "sequence_status_path":str(sequence_path.resolve()) if sequence_path else None,
              "move_coordinates":"zero based","missing_results":"gray; never inferred",
              "transpose":"only explicitly supplied derived_transpose flags; never inferred",
              "counts":{k:sum(c["category"]==k for c in cells) for k in COLORS}}
    # Render a complete generation off to the side; each published file is
    # replaced atomically so a reader never opens a half-written PNG or SVG.
    with tempfile.TemporaryDirectory(prefix=".plot-chomp-",dir=output) as temp:
        stage=Path(temp)
        write_csv(cells,stage/"chomp_winning_moves.csv")
        write_html(cells,status,stage/"chomp_winning_moves.html",args.height,args.width,metadata)
        draw_overview(cells,args.height,args.width,stage/"chomp_winning_moves_overview.png",args.dpi)
        draw_detail(cells,args.height,args.width,stage/"chomp_winning_moves_detail.svg",stage/"chomp_winning_moves_detail.pdf")
        # Additional preferred report view; retain the established live outputs.
        from render_square_preview import draw as draw_square,apply_square_theorem
        square_cells=normalize(json.loads(raw_results),60,60)
        square_completions=apply_square_theorem(square_cells)
        square_priorities=annotate_priorities(square_cells,status,autopilot,sequence)
        style_files=[Path(__file__)]+[Path(__file__).with_name(name) for name in ('render_square_preview.py','render_design_previews.py')]
        signature=hashlib.sha256(raw_results+json.dumps(square_priorities,sort_keys=True).encode()+b''.join(path.read_bytes() for path in style_files)).hexdigest()
        old_metadata=load_json(output/'metadata.json') if (output/'metadata.json').exists() else {}
        square_files=('porcelain-60x60-full.png','porcelain-60x60-full.svg')
        if old_metadata.get('square_report',{}).get('signature')!=signature or not all((output/name).exists() for name in square_files):
            draw_square(square_cells,stage,'full',60)
        metadata['square_report']={'height':60,'width':60,'priorities':square_priorities,
                                   'signature':signature,
                                   'theorem_completed_square_sizes':square_completions,
                                   'counts':{k:sum(c['category']==k for c in square_cells) for k in COLORS},
                                   'unknown':'uniform gray, including outside forward encoding limits',
                                   'png':square_files[0],'svg':square_files[1]}

        (stage/"metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        for artifact in stage.iterdir():
            os.replace(artifact,output/artifact.name)
    print(json.dumps({"output_dir":str(output.resolve()),"counts":metadata["counts"],"excluded_records":crop_stats["excluded_records"]},ensure_ascii=False))

if __name__=="__main__":
    try:main()
    except (ValueError,OSError) as exc:
        print(f"Error: {exc}",file=sys.stderr);sys.exit(1)
