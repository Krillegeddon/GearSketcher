"""Standalone timing wheels own every input and need no belt definition."""
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch
from test_sketch_storage import FakeDesign,FakeSketch,load_storage
from SketchedGears.belt_geometry import build_belt,BELT_INPUT_KEYS,TIMING_WHEEL_INPUT_KEYS,build_timing_wheel


class TimingLinksTests(unittest.TestCase):
    def setUp(self):
        self.store=load_storage();self.design=FakeDesign()
        self.source=FakeSketch(self.design);self.target=FakeSketch(self.design)
        self.captured={}
        ring=ModuleType('SketchedGears.ring_backend')
        def create(*args,**kwargs):
            self.captured.update(kwargs);self.captured['args']=args
            return 'Wheel'
        ring.create_ring=create
        spec=importlib.util.spec_from_file_location('SketchedGears._timing_test',Path(__file__).resolve().parents[1]/'SketchedGears'/'timing_backend.py')
        self.backend=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'SketchedGears.ring_backend':ring}):
            spec.loader.exec_module(self.backend)

    def add_wheel(self):
        w=build_timing_wheel(12,.01,.2,.2,.12,prefix='Wheel')
        _,records=self.store.create_sketch_inputs(self.design,self.target,self.target.anchor,w,{},TIMING_WHEEL_INPUT_KEYS)
        metadata=self.store.attach_storage(dict(name='Wheel',prefix='Wheel',kind='timing-cogwheel'),records,self.target.anchor)
        self.target.attributes.add('SketchedGears','Wheel',json.dumps(metadata))
        return metadata

    def test_creation_needs_no_belt_and_owns_all_five_inputs(self):
        values=(12,.01,.2,.2,.12)
        self.backend.create_timing_wheel(self.design,self.target,self.target.anchor,values,{'module':'GearModule'},'Wheel')
        self.assertEqual(self.captured['input_keys'],TIMING_WHEEL_INPUT_KEYS)
        self.assertEqual(self.captured['args'][3],values)
        self.assertEqual(self.captured['args'][4],{'module':'GearModule'})
        self.assertNotIn('linked_inputs',self.captured)
        self.assertNotIn('metadata_extra',self.captured)

    def test_edit_all_wheel_inputs_without_source_or_callbacks(self):
        self.add_wheel()
        metadata=self.store.edit_object(self.design,self.target,'Wheel',dict(
            teeth='24',clearance='0.2 mm',module='1.5 mm',thickness='1.5 mm',tooth_height='0.9 mm'))
        values,_=self.store.read_inputs(self.design,self.target,metadata)
        shape=self.store.build_edited_shape(self.design,self.target,metadata,values)
        self.assertAlmostEqual(shape.values[shape.name('pitch')],3.6)
        self.assertNotIn('beltReference',metadata)
        self.assertEqual(set(values),set(TIMING_WHEEL_INPUT_KEYS))

    def test_belt_edit_does_not_change_wheel_parameters(self):
        self.add_wheel()
        b=build_belt(64,.2,.2,.12,prefix='Belt')
        _,records=self.store.create_sketch_inputs(self.design,self.source,self.source.anchor,b,{},BELT_INPUT_KEYS)
        metadata=self.store.attach_storage(dict(name='Belt',prefix='Belt',kind='timing-belt'),records,self.source.anchor)
        self.source.attributes.add('SketchedGears','Belt',json.dumps(metadata))
        before=[d.parameter.expression for d in self.target.dimensions]
        self.store.edit_object(self.design,self.source,'Belt',dict(teeth='80',module='1.5 mm',thickness='1.5 mm',tooth_height='0.9 mm'))
        self.assertEqual(before,[d.parameter.expression for d in self.target.dimensions])
