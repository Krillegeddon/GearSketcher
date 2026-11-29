"""Draw the documented rack example from the actual rack contour."""

from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from SketchedGears.rack_geometry import build_rack,rack_frame


def render():
    rack = build_rack(6,.1,.4)
    frame = rack_frame((-.1,0),(2,0),(0,0),(.35,.4))
    pitch = rack.values[rack.name("linear_pitch")]
    seed = [rack.xy(p) for p in rack.points]
    contour = [(x+i*pitch,y) for i in range(6) for x,y in seed[:-1]]
    contour += [rack.xy(rack.back_points[-1]),rack.xy(rack.back_points[1]),rack.xy(rack.back_points[0])]
    def point(local):
        x,y = frame.world(local)
        return (95+450*x,305-450*y)
    def points(locals):
        return " ".join(f"{x:.3f},{y:.3f}" for x,y in map(point,locals))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="480" viewBox="0 0 1120 480">
<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#475569"/></marker></defs>
<rect width="1120" height="480" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="28" y="34" font-size="22">Sketched Rack — mathematical preview</text>
<text x="28" y="60" font-size="14">6 teeth · Module 1 mm · Pressure angle 20° · Sharp roots</text></g>
<polygon points="{points(contour)}" fill="#e2e8f0" stroke="#334155" stroke-width="1.5"/>
<line x1="35" y1="305" x2="1040" y2="305" stroke="#d97706" stroke-dasharray="7 5"/>
<polyline points="{points(seed)}" fill="none" stroke="#2563eb" stroke-width="3"/>
<circle cx="95" cy="305" r="5" fill="#2563eb"/>
<circle cx="252.5" cy="125" r="5" fill="#059669"/>
<g font-family="sans-serif" font-size="15"><text x="180" y="103" fill="#047857">Back Point (right + above)</text>
<text x="36" y="396" fill="#1d4ed8">Start Point: first flank crosses pitch line</text>
<text x="935" y="290" fill="#b45309">Pitch Line</text>
<text x="435" y="438" fill="#475569">Travel right</text><text x="975" y="368" fill="#475569">Teeth down</text></g>
<line x1="94" y1="381" x2="95" y2="314" stroke="#2563eb"/>
<line x1="545" y1="433" x2="660" y2="433" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
<line x1="1020" y1="315" x2="1020" y2="344" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
</svg>'''
    target = Path(__file__).resolve().parents[1]/"docs"/"rack-preview.svg"
    target.write_text(svg,encoding="utf-8")
    print(target)


if __name__ == "__main__":
    render()
