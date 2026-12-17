from pathlib import Path
from html import escape


def render(path,title,subtitle,curves,x_max,lo,hi,x_ticks,y_ticks,regions=()):
    w,h=1000,460
    x=lambda t:95+860*t/x_max
    y=lambda v:375-240*(v-lo)/(hi-lo)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">',
         '<rect width="100%" height="100%" fill="#101b20" rx="15"/>']
    def text(a,b,s,size=16,color="#dce9e1",anchor="start"):
        svg.append(f'<text x="{a}" y="{b}" font-family="monospace" font-size="{size}" text-anchor="{anchor}" fill="{color}">{escape(str(s))}</text>')
    text(44,55,title,30)
    text(45,84,subtitle,15,"#9fb9b1")
    for start,end,color in regions:
        svg.append(f'<rect x="{x(start):.2f}" y="132" width="{x(end)-x(start):.2f}" height="243" fill="{color}"/>')
    for v,label in y_ticks:
        yy=y(v)
        svg.append(f'<path d="M95 {yy:.2f} H955" stroke="#35504e"/>')
        text(84,yy+5,label,13,"#a2b8b0","end")
    for t,label in x_ticks:
        xx=x(t)
        svg.append(f'<path d="M{xx:.2f} 132 V375" stroke="#35504e"/>')
        text(xx,398,label,13,"#a2b8b0","middle")
    for j,(name,color,data) in enumerate(curves):
        points=" ".join(f"{x(t):.2f},{y(v):.2f}" for t,v in data)
        svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>')
        text(48+j*305,435,name,15,color)
    svg.append("</svg>")
    Path(path).write_text("\n".join(svg)+"\n",encoding="utf-8")

from power_quality import analyze,demo
rows=analyze(demo())
curves=[("Phase A RMS","#82e8ac",[(r["cycle"],r["a_pu"]) for r in rows]),
        ("Phase B/C RMS","#e7bb84",[(r["cycle"],r["b_pu"]) for r in rows])]
render("benchmark.svg","Three-phase voltage event",
       "Phase A sag at cycles 8-16; later harmonic burst has little RMS impact.",
       curves,42,.55,1.15,[(i,f"{i} cyc") for i in range(0,43,6)],
       [(i/100,f"{i/100:.2f} pu") for i in (60,70,80,90,100,110)],
       [(8,17,"#274336"),(25,32,"#41382d")])
