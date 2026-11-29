import math
import unittest

from SketchedGears.local_parameters import InputCodec
from SketchedGears.geometry import InlineExpressions,build_tooth,INPUT_KEYS
from SketchedGears.rack_geometry import build_rack,RACK_INPUT_KEYS
from SketchedGears.belt_geometry import build_belt,BELT_INPUT_KEYS
from SketchedGears.internal_geometry import build_internal_gear,INTERNAL_INPUT_KEYS
from test_inline_expressions import evaluate


def calculate(expression,values):
    # The only scalar carrier is the integral tooth count. Model Fusion round().
    return evaluate(expression.replace('round(','native_round('),values|{'native_round':round})


class LocalParameterTests(unittest.TestCase):
    def test_unit_safe_encoding_and_zero_backlash(self):
        for index,(unit,value,source) in enumerate((('',24,'24'),('mm',.1,'1 mm'),
                         ('cm',0,'0 cm'),('deg',math.radians(20),'20 deg'))):
            codec = InputCodec.for_input(unit,index)
            encoded = calculate(codec.encode_expression(source),{})
            self.assertGreater(encoded,0)
            self.assertAlmostEqual(encoded,codec.encode_value(value))
            self.assertAlmostEqual(codec.decode_value(encoded),value)
            self.assertAlmostEqual(calculate(codec.reference('carrier'),{'carrier':encoded}),value)

    def test_all_four_geometry_graphs_recompute_from_sketch_dimensions(self):
        cases = [
            (lambda v:build_tooth(*v[:3],pressure_angle=v[3],backlash=v[4]),INPUT_KEYS,
             (24,.1,.004,math.radians(20),0),(40,.2,.006,math.radians(25),.005)),
            (lambda v:build_rack(v[0],v[1],1,pressure_angle=v[2],backlash=v[3]),RACK_INPUT_KEYS,
             (10,.1,math.radians(20),0),(15,.15,math.radians(25),.005)),
            (lambda v:build_belt(*v),BELT_INPUT_KEYS,
             (64,.1,.015,math.radians(20),0,.2),(48,.15,.01,math.radians(25),.005,.3)),
            (lambda v:build_internal_gear(*v),INTERNAL_INPUT_KEYS,
             (64,.1,.015,math.radians(20),0,.2),(80,.15,.01,math.radians(25),.005,.3)),
        ]
        for builder,keys,original,updated in cases:
            initial = builder(original)
            compiler = InlineExpressions(initial.parameters,[initial.name(k) for k in keys])
            codecs = []
            for i,key in enumerate(keys):
                codec = InputCodec.for_input(initial.parameters[i].unit,i)
                compiler.bind(initial.name(key),codec.reference('input'+str(i)))
                codecs.append(codec)
            # Keep the same compiled graph while changing the native input dims.
            formulas = []
            for p in initial.parameters[len(keys):]:
                model = 'calculation'+str(len(formulas))
                formulas.append((p.name,compiler.expression(p.name),model))
                compiler.bind(p.name,model)
            expected = builder(updated)
            bindings = {'input'+str(i):codec.encode_value(updated[i]) for i,codec in enumerate(codecs)}
            for name,expression,model in formulas:
                actual = calculate(expression,bindings)
                self.assertAlmostEqual(actual,expected.values[name],places=9)
                bindings[model] = actual

    def test_teeth_are_integer_despite_length_roundoff(self):
        codec = InputCodec.for_input('',0)
        for teeth in range(1,129):
            for noise in (-1e-14,0,1e-14):
                result = calculate(codec.reference('carrier'),{'carrier':codec.encode_value(teeth)+noise})
                self.assertEqual(result,teeth)
                self.assertIsInstance(result,int)
