"""Generate the vector documentation preview from the actual tooth model."""

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from SketchedGears.geometry import build_tooth


def render():
    gear = build_tooth(24, 4/24, .015)
    pts = [gear.xy(p) for p in gear.points]
    def full(p):
        return (250+p[0]*92, 270-p[1]*92)
    def detail(p):
        return (750+(p[0]-1.4)*500, 245-(p[1]-1.4)*500)
    def poly(points, mapper):
        return " ".join(f"{x:.3f},{y:.3f}" for x, y in map(mapper, points))
    outline = []
    for i in range(24):
        c, s = math.cos(i*math.pi/12), math.sin(i*math.pi/12)
        outline.extend((x*c-y*s, x*s+y*c) for x, y in pts[:-1])
    wedge = [gear.xy(p) for p in gear.wedge]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="540" viewBox="0 0 1040 540">
<rect width="1040" height="540" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="30" y="36" font-size="22">SketchedGears — mathematical preview</text>
<text x="30" y="62" font-size="14">24 teeth · Pitch diameter 40 mm · Root fillet 0.15 mm · Pressure angle 20°</text>
<text x="155" y="510" font-size="16">Full circular pattern</text><text x="660" y="510" font-size="16">Master tooth (enlarged)</text></g>
<polygon points="{poly(outline, full)}" fill="#e2e8f0" stroke="#334155" stroke-width="1.2"/>
<circle cx="250" cy="270" r="184" fill="none" stroke="#d97706" stroke-dasharray="5 4"/>
<polyline points="{poly(pts, full)}" fill="none" stroke="#2563eb" stroke-width="3"/>
<g stroke="#d97706" stroke-dasharray="5 4" fill="none">
<polyline points="{poly([wedge[0], (0,0), wedge[1]], full)}"/>
</g><circle cx="250" cy="270" r="3" fill="#d97706"/>
<line x1="510" y1="100" x2="510" y2="470" stroke="#cbd5e1"/>
<polyline points="{poly(pts, detail)}" fill="none" stroke="#2563eb" stroke-width="2.2"/>
<g fill="#2563eb">{''.join(f'<circle cx="{detail(p)[0]:.3f}" cy="{detail(p)[1]:.3f}" r="2"/>' for p in pts)}</g>
<g font-family="sans-serif" font-size="13" fill="#475569"><text x="575" y="440">Normal geometry: sampled involute + root rounding</text>
<text x="575" y="462">Construction: pitch circle + sector boundaries</text></g>
</svg>'''
    target = Path(__file__).resolve().parents[1] / "docs" / "gear-preview.svg"
    target.write_text(svg, encoding="utf-8")
    print(target)


if __name__ == "__main__":
    render()
