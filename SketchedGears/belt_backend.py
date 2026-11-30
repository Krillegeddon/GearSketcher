"""Persistent native belt creation, sharing the annular sketch backend."""
from .belt_geometry import build_belt_from_inputs,BELT_INPUT_KEYS,TIMING_PROFILE
from .ring_backend import create_ring


def create_belt(design,sketch,center,values,expressions,name,*,local_inputs=True):
    return create_ring(design,sketch,center,values,expressions,name,
                       builder=build_belt_from_inputs,input_keys=BELT_INPUT_KEYS,
                       kind='timing-belt',profile=TIMING_PROFILE,local_inputs=local_inputs)
