"""A rack wrapped around its pitch line into a printable, inward-toothed belt.

This is not an internal involute gear or a commercial timing-belt standard.
Lengths are cm; angles are radians. No Autodesk dependency.
"""
import math
import re

from .geometry import ParametricShape, DEFAULT_PRESSURE_ANGLE, _round_root, MIN_TEETH, MAX_TEETH

BELT_INPUT_KEYS = ('teeth','module','fillet','pressure_angle','backlash','back_thickness')
FLANK_SAMPLES = 4
ARC_SAMPLES = 4


def build_belt(teeth, module, root_fillet, pressure_angle=DEFAULT_PRESSURE_ANGLE,
               backlash=0, back_thickness=.2, prefix='Belt01'):
    if not all(math.isfinite(v) for v in (teeth,module,root_fillet,pressure_angle,backlash,back_thickness)):
        raise ValueError('All belt inputs must be finite numbers.')
    if int(teeth) != teeth or not MIN_TEETH <= teeth <= MAX_TEETH:
        raise ValueError(f'Number Of Teeth must be an integer from {MIN_TEETH} to {MAX_TEETH}.')
    if min(module,root_fillet,back_thickness) <= 0:
        raise ValueError('Module, Root Fillet Radius and Back Thickness must be greater than zero.')
    if not 0 < pressure_angle < math.pi/4 or backlash < 0:
        raise ValueError('Pressure Angle must be between 0° and 45°; Backlash must be zero or greater.')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',prefix):
        raise ValueError('Invalid belt name.')
    g = ParametricShape(prefix)
    for key,unit,value in zip(BELT_INPUT_KEYS,('','mm','mm','deg','mm','mm'),
                              (teeth,module,root_fillet,pressure_angle,backlash,back_thickness)):
        suffix = 'rad' if key == 'pressure_angle' else ('' if key == 'teeth' else 'cm')
        g.add(key,unit,f'{value:.17g} {suffix}'.strip())
    z,m,f,a,b,t = [g.name(k) for k in BELT_INPUT_KEYS]
    pitch = g.add('linear_pitch','cm',f'PI*{m}')
    radius = g.add('rp','cm',f'{m}*{z}/2')
    g.add('pitch','cm',f'2*{radius}')
    root = g.add('root_radius','cm',f'{radius}+1.25*{m}')
    g.add('outer_radius','cm',f'{root}+{t}')
    thickness = g.add('tooth_thickness','cm',f'{pitch}/2-{b}')
    depth = g.add('dedendum','cm',f'1.25*{m}')
    if g.values[thickness]-2*module*math.tan(pressure_angle) <= 1e-6:
        raise ValueError('Pressure Angle and Backlash leave no width at the belt tooth tip.')
    if g.values[pitch]-g.values[thickness]-2*1.25*module*math.tan(pressure_angle) <= 1e-6:
        raise ValueError('Pressure Angle leaves no space between the belt tooth roots.')
    boundary = g.point('flat_boundary_',f'-{pitch}/2',f'-{depth}')
    corner = g.point('flat_corner_',f'-{thickness}/2-{depth}*tan({a})',f'-{depth}')
    top = g.point('flat_top_',f'-{thickness}/2+{m}*tan({a})',m)
    rounded = _round_root(g,boundary,corner,top)
    left = [boundary]+rounded
    for i in range(1,FLANK_SAMPLES+1):
        left.append(g.point(f'flat_flank{i}_',*[f'{v}+({w}-{v})*{i}/{FLANK_SAMPLES}'
                                                 for v,w in zip(rounded[-1],top)]))
    tip = [g.point(f'flat_tip{i}_',f'{top[0]}*(1-2*{i}/{ARC_SAMPLES})',m)
           for i in range(1,ARC_SAMPLES)]
    right = [g.point(f'flat_mirror{i}_',f'-{p[0]}',p[1]) for i,p in enumerate(reversed(left))]
    # Full nonlinear wrap, not merely reflecting a spur gear radially.
    # Positive master-sector coordinates permit the existing coordinate backend.
    g.flat_points = left+tip+right
    g.points = [g.polar(f'belt{i}_',f'({radius}-{p[1]})',f'45 deg+({p[0]}/{radius})*(1 rad)')
                for i,p in enumerate(g.flat_points)]
    g.helper_points = [corner,(g.name('root_la'),g.name('root_lb')),
                       (g.name('root_trim'),g.name('root_h')),
                       (g.name('root_cx'),g.name('root_cy'))]
    return g


def build_belt_from_inputs(values,prefix='Belt01'):
    if len(values) != len(BELT_INPUT_KEYS):
        raise ValueError('Expected six belt inputs.')
    return build_belt(*values,prefix=prefix)
