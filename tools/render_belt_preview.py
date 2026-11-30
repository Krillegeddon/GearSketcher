"""Render the timing belt contour at its backing midline as a code-native SVG preview."""
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from SketchedGears.belt_geometry import build_belt


def render():
    belt = build_belt(64,.2,.2,.12)
    seed = [belt.xy(p) for p in belt.points]
    outline = []
    for i in range(64):
        c,s = math.cos(i*2*math.pi/64),math.sin(i*2*math.pi/64)
        outline.extend((x*c-y*s,x*s+y*c) for x,y in seed[:-1])
    points = ' '.join(f'{360+x*40:.3f},{355-y*40:.3f}' for x,y in outline)
    radius = belt.values[belt.name('outer_radius')]*40
    pitch = belt.values[belt.name('rp')]*40
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="720" height="690" viewBox="0 0 720 690">
<rect width="720" height="690" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="24" y="32" font-size="22">Sketched Timing Belt — mathematical preview</text>
<text x="24" y="57" font-size="14">64 teeth · Module 2 mm · Thickness 2 mm · Tooth height 1.2 mm</text></g>
<circle cx="360" cy="355" r="{radius}" fill="#cbd5e1" stroke="#334155" stroke-width="1.5"/>
<polygon points="{points}" fill="#f8fafc" stroke="#334155" stroke-width="1.5"/>
<circle cx="360" cy="355" r="{pitch}" fill="none" stroke="#d97706" stroke-dasharray="6 5"/>
<circle cx="360" cy="355" r="4" fill="#2563eb"/>
<text x="24" y="664" font-family="sans-serif" font-size="14" fill="#475569">Inward teeth · Circular print layout · Neutral-line diameter 128 mm</text>
</svg>'''
    target = Path(__file__).resolve().parents[1]/'docs'/'belt-preview.svg'
    target.write_text(svg,encoding='utf-8')
    print(target)


if __name__ == '__main__':
    render()
