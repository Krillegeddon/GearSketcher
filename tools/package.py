#!/usr/bin/env python3
"""Build a clean Fusion add-in ZIP without Python bytecode caches."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
addin=ROOT/'SketchedGears'
version=json.loads((addin/'SketchedGears.manifest').read_text())['version']
archive=ROOT/'dist'/f'SketchedGears-{version}.zip'
archive.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(addin.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo'):continue
        if p.suffix=='.py':ast.parse(p.read_bytes(),filename=str(p))
        z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name in z.namelist():
        assert '__pycache__' not in name
        if name.endswith('.py'):ast.parse(z.read(name),filename=name)
sha=hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix('.zip.sha256').write_text(f'{sha}  {archive.name}\n')
print(archive)
print(sha)
