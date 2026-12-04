"""Draw the selected experimental maps from the saved layouts."""

import json
from pathlib import Path

from campus import GATES, POLICY_LAYOUT, SITES

DIRECTORY = Path(__file__).resolve().parents[1]/"results"/"campus_v1"


def panel(offset, name, sites, title, subtitle):
    def xy(node):
        x,y = map(int,node.split(","))
        return 50+offset+x*42, 97+y*42
    def line(q,r):
        x,y = xy(q)
        a,b = xy(r)
        return f'<path d="M{x} {y} L{a} {b}"/>'
    parts = [f'<text class="title" x="{offset+20}" y="27">{title}</text>',
             f'<text x="{offset+20}" y="51">{subtitle}</text>', '<g stroke="#b6c1b8" stroke-width="3">']
    for x in range(7):
        for y in range(5):
            n=f"{x},{y}"
            if x<6 and (x!=2 or y in GATES[name]):
                parts.append(line(n,f"{x+1},{y}"))
            if y<4:
                parts.append(line(n,f"{x},{y+1}"))
    parts.append('</g>')
    for site in SITES:
        x,y = xy(site)
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="white" stroke="#546d60" stroke-width="2"/>')
    for label,site in zip("PABCDEF",("0,2",*sites),strict=True):
        x,y=xy(site)
        color = "#a24f24" if label=="P" else "#245842"
        parts.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{color}"/><text class="site" x="{x}" y="{y+5}">{label}</text>')
    return parts


if __name__=="__main__":
    games=list(map(json.loads,(DIRECTORY/"layout_games.jsonl").read_text().splitlines()))
    selected={r["phase"]:r for r in games if r["deadline"]==31 and r["phase"] in ("initial","global")}
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 330" role="img" aria-label="Tre mappe delle istanze del campus">',
           '<style>text{font:14px Arial,sans-serif;fill:#26362c}.title{font-size:18px;font-weight:bold}.site{fill:white;text-anchor:middle;font-weight:bold}</style>',
           '<rect width="1040" height="330" fill="#fcfcf8"/>']
    lines += panel(0,"central",POLICY_LAYOUT,"Strategie · un varco","Buono → mappa → codice → E → F")
    for offset,phase,title in ((345,"initial","Disposizione mediana"),(690,"global","Cammino minimo globale")):
        row=selected[phase]
        lines += panel(offset,row["map"],row["layout"],title,f'A → B → C → D → E → F · {row["walk"]} min di cammino')
    lines += ['<text x="20" y="312">P = partenza. Cerchio vuoto = sito libero. Ogni strada vale un minuto. La recinzione permette solo i collegamenti disegnati.</text>', '</svg>']
    (DIRECTORY/"mappe.svg").write_text("\n".join(lines)+"\n",encoding="utf-8")
