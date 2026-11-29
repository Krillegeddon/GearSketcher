"""Unit-safe encoding of editable inputs in positive sketch diameter dimensions.

No Autodesk imports. An offset represents zero backlash without zero-size curves.
Scalar counts/angles use a small length scale so carriers stay near the anchor.
"""
from dataclasses import dataclass

STORAGE = 'sketch-dimensions-v1'


@dataclass(frozen=True)
class InputCodec:
    unit: str
    offset: float
    scale: float

    @classmethod
    def for_input(cls,unit,index):
        return cls(unit,.05*(index+1),.01 if unit in ('','deg','rad') else 1.0)

    def encode_value(self,value):
        return self.offset+self.scale*value

    def decode_value(self,value):
        return (value-self.offset)/self.scale

    def encode_expression(self,expression):
        if self.unit in ('deg','rad'):
            term = f'(({expression})/(1 rad))*({self.scale:.17g} cm)'
        elif self.unit == '':
            term = f'({expression})*({self.scale:.17g} cm)'
        else:
            term = f'({expression})*{self.scale:.17g}'
        return f'({self.offset:.17g} cm)+({term})'

    def reference(self,parameter_name):
        value = f'(({parameter_name})-({self.offset:.17g} cm))'
        if self.unit in ('deg','rad'):
            return f'({value}/({self.scale:.17g} cm))*(1 rad)'
        if self.unit == '':
            return f'round({value}/({self.scale:.17g} cm))'
        return f'{value}/{self.scale:.17g}'


def literal(value,unit):
    """Explicit internal units avoid dependence on document display preferences."""
    suffix = 'rad' if unit in ('deg','rad') else ('cm' if unit else '')
    return f'{value:.17g} {suffix}'.strip()
