"""Standalone timing cogwheel; all profile inputs belong to this sketch object."""
from .belt_geometry import build_timing_wheel_from_inputs,TIMING_WHEEL_INPUT_KEYS,TIMING_PROFILE
from .ring_backend import create_ring


def create_timing_wheel(design,sketch,center,values,expressions,name):
    return create_ring(design,sketch,center,values,expressions,name,
        builder=build_timing_wheel_from_inputs,input_keys=TIMING_WHEEL_INPUT_KEYS,
        kind='timing-cogwheel',profile=TIMING_PROFILE,outer_circle=False)
