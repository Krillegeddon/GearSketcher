import math
import re
import unittest
from SketchedGears.distance_geometry import belt_length,centre_distance,initial_expression,step_expression,guarded_expression,NEWTON_STEPS
from SketchedGears.local_parameters import InputCodec


def evaluate(expression,values):
    text=re.sub(r'(\d+(?:\.\d+)?)\s+(cm|mm|rad)\b',r'(\1*\2)',expression)
    return eval(text.replace('if(','native_if(').replace(';',','),{'__builtins__':{}},
                dict(PI=math.pi,cm=1,mm=.1,rad=1,sqrt=math.sqrt,asin=math.asin,abs=abs,round=round,
                     native_if=lambda condition,yes,no:yes if condition else no)|values)


class DistanceGeometryTests(unittest.TestCase):
    def test_equal_wheels_have_closed_form(self):
        for radius in (.01,1.2,200):
            for C in (2*radius,5*radius,100*radius):
                length=2*C+2*math.pi*radius
                result=centre_distance(length,radius,radius)
                self.assertAlmostEqual(result.centre/C,1,places=12)

    def test_unequal_geometry_round_trips_symmetrically(self):
        for one,two in ((1.2,2.4),(.4,25.6),(4,4.000000001),(200,1)):
            for multiplier in (1,1.001,2,100):
                C=(one+two)*multiplier
                length=belt_length(C,one,two)
                self.assertAlmostEqual(centre_distance(length,one,two).centre/C,1,places=10)
                self.assertAlmostEqual(centre_distance(length,two,one).centre/C,1,places=10)

    def test_saved_native_expression_chain_follows_all_three_source_counts_and_module(self):
        codec=InputCodec('cm',.05,.01)
        length='PI*module*belt_teeth'
        one='module*one_teeth/2';two='module*two_teeth/2'
        formulas=[];previous=None
        for i in range(NEWTON_STEPS+1):
            expression=initial_expression(length,one,two) if i==0 else step_expression(previous,length,one,two)
            model='d'+str(i)
            formulas.append((codec.encode_expression(expression),model))
            previous=codec.reference(model)
        for m,nb,n1,n2 in ((.2,64,12,24),(.2,96,24,24),(.15,128,12,40),(.1,512,12,200)):
            env=dict(module=m,belt_teeth=nb,one_teeth=n1,two_teeth=n2)
            for expression,model in formulas:
                self.assertLess(len(expression),2500)
                env[model]=evaluate(expression,env)
            C=evaluate(previous,env)
            self.assertAlmostEqual(belt_length(C,m*n1/2,m*n2/2)/(math.pi*m*nb),1,places=10)

    def test_short_belts_and_invalid_values_are_rejected(self):
        for length,one,two in ((1,1,1),(0,1,1),(10,0,1),(float('nan'),1,1),(10,1,-1)):
            with self.assertRaises(ValueError):centre_distance(length,one,two)
        with self.assertRaises(ValueError):centre_distance(math.pi*.2*64,1.2,20)

    def test_module_scales_distance_and_larger_belt_increases_distance(self):
        first=centre_distance(math.pi*.2*64,1.2,2.4).centre
        larger=centre_distance(math.pi*.2*80,1.2,2.4).centre
        self.assertGreater(larger,first)
        self.assertAlmostEqual(centre_distance(math.pi*.4*64,2.4,4.8).centre,2*first)

    def test_native_output_guard_rejects_short_belt_even_without_addin(self):
        expression=guarded_expression('C','L','r1','r2')
        self.assertEqual(evaluate(expression,dict(C=10,L=30,r1=1,r2=1)),10)
        with self.assertRaises(ZeroDivisionError):
            evaluate(expression,dict(C=1,L=8,r1=1,r2=1))
