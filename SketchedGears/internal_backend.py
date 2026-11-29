"""Persistent native internal gear creation."""
from .internal_geometry import build_internal_gear_from_inputs,INTERNAL_INPUT_KEYS
from .ring_backend import create_ring


def create_internal_gear(design,sketch,center,values,expressions,name,*,local_inputs=True):
    return create_ring(design,sketch,center,values,expressions,name,
                       builder=build_internal_gear_from_inputs,input_keys=INTERNAL_INPUT_KEYS,
                       kind='internal-gear',profile='line-approximated-internal-involute',local_inputs=local_inputs)
