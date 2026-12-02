# Handoff: SketchedGears, version 1 feature scope

Updated 2026-12-01. Read this first in a new session, then read the code for the feature to be changed.

## Status at handoff

The user considers the version 1 features largely complete and will give the next session a new task. **The actual manifest version is now 0.14.4.** No change to 1.0, publication or release has been requested. Do not do this automatically.

The printer has broken down. Complete physical tests, especially of the new TPU belt and timing pulleys, are therefore postponed. Local tests do not mean Fusion or printing has been verified.

Last check run at handoff:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
```

**104 tests pass.** They cover mathematics, expressions, persistence, validation, editing dialogs, menu startup and simulated API boundaries. Autodesk Fusion is not available in this Linux environment. `fusion_checks/` contains separate scripts for testing in real Fusion; execution here has not verified them.

## Important user decisions

- Work in **main**, no new branches. The user manages Git. Do not create commits, pushes or PRs without a new assignment.
- No backward compatibility is needed for old Fusion objects. The user has explicitly accepted new test files/sketches after model changes.
- The product and GitHub repository are named **SketchedGears**, formerly GearSketcher. Repository: <https://github.com/Krillegeddon/SketchedGears>. The local working folder is now `/home/krillegeddon/source/SketchedGears` (renamed on 2026-12-02).
- The add-in installation folder is the **`SketchedGears/` subfolder**, not the entire repository root.
- No User Parameters should be created automatically. The user may create them and enter their names/expressions in our input fields.
- All timing objects are now **completely independent**. Do not reintroduce belt references in Timing Cogwheel or object selection in Distance Line.
- No Custom Graphics, gear symbol or clickable icon should be drawn in the sketch. Editing uses the menu command.
- The latest discussion about taller timing teeth ended with **keep the defaults**. Do not automatically change Tooth Height to 2 mm.
- The user communicates in Swedish and appreciates concrete changes, brief replies and continued work without unnecessary confirmations.

## User interface

All seven commands are in the active 2D sketch under **Sketch → Create → Sketched Gears →**:

1. Sketched Cogwheel
2. Sketched Rack
3. Sketched Timing Belt
4. Sketched Timing Cogwheel
5. Sketched Timing Distance Line
6. Sketched Internal Gear
7. Edit SketchedGears Object

Distance Line is registered last to isolate import errors, but explicitly placed directly after Timing Cogwheel using `addCommand(definition, 'SketchedGears_CreateTimingCogwheel', False)`.

The menu has ID `SketchedGears_Menu` in `SketchCreatePanel`. Registration functions receive the dropdown as their `panel` parameter, since both panels and dropdowns offer `.controls`. `stop()` unregisters commands and removes the submenu.

Since **0.14.4**, no Create dialogs have a Name field. Cogwheel, Rack, Belt, Timing Cogwheel and Internal Gear call next_prefix(design) internally when reading inputs; it chooses an unused prefix based on existing model parameters. Native input dimensions reserve the prefix. Distance Line already had no Name field. The editor retains the Object list and Pick Object; existing metadata.name/prefix values are internal identities, not user inputs. Backend API prefix arguments remain for safe internal identification and smoke tests.

104 local tests pass after the change. No new native Fusion run has been performed. New installation package: `dist/SketchedGears-0.14.4.zip`, built with `python3 tools/package.py`, without bytecode caches. No commit/push/release. Do not recreate the user's own shared parameters or change profile mathematics for this UI change.

## Features and inputs

| Feature | Geometry selection and numeric inputs |
| --- | --- |
| Cogwheel | Centre point; teeth, module, fillet, pressure_angle, backlash |
| Rack | Pitch Line, Start Point on the line, Back Point; teeth, module, pressure_angle, backlash |
| Internal Gear | Centre point; teeth, module, fillet, pressure_angle, backlash, back_thickness |
| Timing Belt | Centre point; teeth, module, thickness, tooth_height |
| Timing Cogwheel | Centre point; teeth, clearance, module, thickness, tooth_height |
| Timing Distance Line | Existing straight local line; module, belt_teeth, wheel_one_teeth, wheel_two_teeth |

The numeric key order above is the backend input order, not always the dialog's visible order. Preserve the mapping between the first shape parameters and the respective `*_INPUT_KEYS`.

- Cogwheel is a metric, unshifted involute gear with line-approximated flanks and root fillets. 8–128 teeth are supported as contours. Low tooth counts are not a guarantee against undercut/interference; tool-generated trochoids and profile shift are not modelled.
- Pitch Diameter is information, not an input: `module * teeth`.
- Rack has **no fillet**, either in the dialog or calculations. Back Point selects travel direction, backing depth and the side opposite the teeth. See the rack document for the coordinate frame.
- Internal Gear is a rigid internal involute ring gear, not a belt. At 20°, its model requires at least 34 teeth because the tooth tip must lie outside the base circle; the limit varies with angle. Maximum 128.
- The timing system is a custom trapezoidal profile, not a promise of ISO/T5/GT2/HTD compatibility and not intended to match standard Cogwheel/Rack/Internal Gear.

## Timing model

Current code: `belt_geometry.py`, profile ID `trapezoidal-40-v1`. 8–512 teeth, with additional geometric validation.

Belt defaults: 64 teeth, Module `5 mm / PI`, Thickness `2 mm`, Tooth Height `1.2 mm`.
Timing pulley defaults: 12 teeth, same module/thickness/tooth height, Clearance `0.1 mm`.

`5 mm / PI` is approximately **1.59155 mm module**, giving exactly **5 mm tooth pitch**. Module 2 mm gives approximately 6.283 mm tooth pitch. Tooth height is independent of module and does not scale automatically.

With p=πm, N=belt tooth count, t=backing thickness and H=tooth height:

- Nominal pitch radius of the print ring `R=mN/2`.
- The length-preserving line is assumed to lie halfway through the backing.
- Root radius `R−t/2`, tooth tip radius `R−t/2−H`, outer radius `R+t/2`.
- Tooth width at the root `.53*p`, at the tip `.53*p−2H*tan(20°)`.
- Included flank angle 40°, hardcoded. No Pressure Angle/Backlash/Fillet in timing dialogs.
- The contour maps straight local tooth coordinates to a circle with angle `x/R`; 20 master segments per sector, then a native Circular Pattern.

The timing pulley uses its **own** z and the same profile values m,t,H entered by the user. Pitch radius `r=mz/2`, land radius `r−t/2−C`, groove bottom `r−t/2−H−C`. Groove half-widths increase by C. Clearance is nominally radial plus per side at the pitch line, not an exact normal offset everywhere.

**Belt thickness is needed on the pulley in this model**, because t/2 is the distance between the pitch line and the inside of the backing. It is not a pulley body thickness. The belt tooth count is not needed for the pulley profile. No beltReference is stored.

At zero clearance, the virtually rebent belt contour matches the pulley at the same m,t,H. This is mathematical consistency, not a verified TPU material model. The assumed neutral line may differ during actual bending, stretching and pretension. The old bent-rack belt produced overly close teeth in the user's print and was replaced by this concept. Do not reintroduce compensation tied to a single mating pulley.

## Distance Line

`distance_geometry.py` is API-free mathematics. Inputs are module and three tooth counts, without object references. Thickness/tooth height/clearance do not affect nominal pitch dimensions and are absent from the dialog.

```text
L = π*m*belt_teeth
r1 = m*wheel_one_teeth/2
r2 = m*wheel_two_teeth/2
d = abs(r1-r2)
L(C) = 2*C*sqrt(1-(d/C)^2) + π*(r1+r2) + 2*d*asin(d/C)
```

Open belt, two pulleys, no crossing/idler/stretch/pretension. Conservatively requires `C >= r1+r2` for non-overlapping pitch circles. A belt that is too short is rejected. Eight Newton steps from `C0=(L−π(r1+r2))/2`, derivative `2*sqrt(1-(d/C)^2)`. Example: m=2 mm, belt64T, pulleys12T/24T gives **144.013017 mm** centre distance.

Native persistence: four input circles + nine solver circles (initial value + eight steps), all construction geometry. The solver's stored diameter is `.05 cm + .01*C` to keep helper circles small. The line's aligned length dimension references the final step. The final expression has a native condition that becomes invalid through a zero denominator if the belt becomes too short. No update callback is required.

The line may be construction geometry and its endpoints may be the pulley centres. It must be free to change length. A fixed/projected line is rejected. An existing driving aligned dimension is reused; an existing horizontal/vertical endpoint dimension must be removed first. We do not delete the user's constraints automatically.

Since **0.14.3**, Distance Line can be edited in Edit SketchedGears Object: four inputs and Centre Distance as information. The tagged line can be selected with Pick Object/preselection. The create command can also be rerun on the same line. Both paths reuse native dimensions and geometry. Distance attributes from 0.14 without prefix/name are supplemented when read.

## Architecture and persistence

- `SketchedGears.py`: entry point, Cogwheel dialog, menu and isolated startup/error logging.
- `geometry.py`: ParametricShape, involute model, InlineExpressions. Derived formulas expand inline or bind to previously created native dimensions, not hundreds of User Parameters.
- `rack_geometry.py`, `internal_geometry.py`, `belt_geometry.py`, `distance_geometry.py`: respective mathematics without Autodesk dependencies.
- `fusion_backend.py`: cogwheel/native dimensions and `prepare_inputs`.
- `ring_backend.py`: shared radial contour, pitch circle, optional outer circle, Circular Pattern; used by internal gear and timing objects.
- `rack_backend.py`: coordinate frame, rack profile and pattern.
- `timing_backend.py`: thin independent adapter to the ring backend. No belt searches/links/dependency checks remain.
- `distance_backend.py`: line dimension, native solver graph, separate metadata and step-specific error context.
- `*_command.py`: Fusion dialogs, selection, validation and execute events.
- `sketch_storage.py`: sketch-owned input dimensions, object list, token resolution, expressions and transactional editing for all six object types.
- `sketch_editor.py`: menu-based editor, dropdown and Pick Object. Fields are created once and visibility switched to avoid duplicate native input IDs.
- `local_parameters.py`: InputCodec; `identity.py`: attribute group name.
- `selection_flow.py`, `constraint_graph.py`: selection and native geometric relation support.

Fusion uses **cm for length and radians for angles internally**, even when the dialog displays mm/deg. Always include explicit units in generated expressions.

Each input is stored in a small construction-circle diameter dimension. InputCodec has positive offset `.05*(index+1) cm`; lengths use scale=1, scalars/angles scale=.01. Scalar references use round for tooth count. This allows zero clearance/backlash without zero-size circles. Angles are encoded through `/ (1 rad)`.

Standard objects store JSON on the sketch in attribute group `SketchedGears`, storage `sketch-dimensions-v1`, with name/prefix/kind/inputRecords/anchorToken/references where needed. Native dimension tokens and parameter names are saved. `read_inputs` preserves the user expression while it matches the dimension's live value, otherwise returning the current literal.

Distance Line stores JSON on the sketch under `SketchedGearsTimingDistance`, keyed by UUID, plus a `definition` tag on the line. `objects`/`load_object` also expose this group in the editor. Generic editing uses the same four driving dimensions, writes back to the correct group and preserves the solver/line dimension. No duplicate registration in the normal attribute group.

`edit_object` validates geometry before `design.modifyParameters`, then updates metadata. Mutation must happen in the execute event so Fusion can roll back a failed command transaction. Cancel and validation must not create geometry. Contour lines/patterns are retained during changes to reduce the risk of lost Extrude profiles; this does not guarantee every possible change in Fusion.

## Important troubleshooting history

1. `Sketch.is3D` does not exist as assumed. Do not check planarity by reintroducing this property.
2. Rack caused duplicate point-on-line/coincident constraints and solver errors. Backend/guards were rebuilt; see the rack document and native guard tests. Do not blindly reapply the same constraint to user geometry.
3. Large sketches with many objects became slow: the user reported around 40 seconds for a gear in an existing sketch, about 8 seconds in a new sketch and just over a second for a separate rack sketch. Small objects do not imply few native solver dependencies. Do not conclude that Python mathematics is the bottleneck without measurement.
4. Gear symbols/Custom Graphics also left white ghost boxes after sketches were deleted. All such code/refresh/listeners were removed; restarting Fusion clears old transients. Do not reintroduce icons.
5. The Fusion loader had `__package__` unset. `importlib.import_module('.rack_command', __package__)` caused TypeError. Standard `from . import rack_command` works and is now used. Startup tests cover unset package. Do not revert imports to the incorrect form.
6. `ValueError: bad marshal data` occurred while loading a bytecode cache on Windows. Do not deliver local `__pycache__`/`.pyc` files to Fusion. `.gitignore` ignores these. Source syntax was checked separately without writing caches.
7. Distance Line reported `Some input argument is invalid` in **addDiameterDimension for calculation circle 1**. In 0.14.2, textPoint moved from the exact circle centre to `(center.x+diameter, center.y+diameter, 0)`. A local regression test requires the label to be outside the circle. Whether this correction resolves the native error has **not yet been confirmed by the user**. Error text now includes the step and the full traceback is logged.
8. Latest native startup error after 0.14.3: `SyntaxError: source code string cannot contain null bytes` when importing sketch_editor or its imports. All 26 source files here were examined: no null bytes, all parse. We did not change code based on guesses; a clean reinstall from ZIP was recommended. The cause in the Windows copy is undetermined. No explicit confirmation that reinstalling resolved it has arrived.

Core imports are caught by the entry point and shown in a modal dialog and `%TEMP%\SketchedGears-startup.log`. The Distance command is imported/registered separately last so errors there do not stop the other commands. **Ctrl + Alt + C** opens Text Commands in Fusion on Windows; the earlier reference to a View menu was misleading.

## Installation and artifacts

The Windows installation is normally `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\SketchedGears`. The folder must contain `SketchedGears.py`, `SketchedGears.manifest` and the other package files. The user runs Fusion in VMware.

For normal updates, stopping/starting the add-in may suffice, but Python modules can remain loaded. For startup/import/cache errors, close Fusion completely, replace the installation folder with a clean copy and restart. For a damaged copy, extract files from an archive on Windows rather than mixing them with old files.

Previously verified installation archive: `/tmp/SketchedGears-0.14.3.zip`. The current archive is `dist/SketchedGears-0.14.4.zip`. It contains the add-in folder and no bytecode caches; all archived Python files were parsed and ZIP CRC verified. **/tmp is temporary**; recreate the archive from current sources if needed. It is not a GitHub release. The ZIP was created after the latest code change for Distance Line editing.

## Further testing and next session

- Wait for the next task; this handoff does not request new feature work or a new release.
- Do not assume the latest version starts in the user's Fusion until the clean installation is confirmed.
- Later, test create/edit for every object, document saving/opening, changes to custom User Parameters with the add-in disabled, multiple objects in the same sketch and continued Extrude operation.
- In particular, test Distance Line dimension placement, horizontal/vertical/slanted lines, centres at line endpoints, generic editing, input changes without duplicate helpers and belts that are too short.
- `fusion_checks/TimingSmoke/` creates and edits independent pulleys/belts with Extrudes. `DistanceSmoke/` creates three lines without pulleys/belts and changes four manually created User Parameters; it also tests the generic editing path. Scripts create new unsaved documents.
- Physical timing-system fit must be tested when the printer works. Earlier user tests of standard gears/racks/internal gears and Fusion images are not evidence of the new belt profile's mechanical performance.
- `tools/SketchedGearsCleanup/` is an older migration/cleanup script for older User Parameter-based models, not the normal editor or an installation repair tool.
- `tools/render_*preview.py` generates mathematical SVG images, not images of actual Fusion geometry.

## Further reading

- [README and usage](../README.md)
- [Sketch-local storage and editor](sketch-local-editor.md)
- [Timing mathematics and Distance Line](belt-implementation.md)
- [Standard gear](implementation.md)
- [Rack](rack-implementation.md)
- [Internal Gear](internal-gear-implementation.md)
- [API research](fusion-api-research.md)

This handoff and the current code describe the latest decisions. Older document sections may reflect historical limitations or earlier implementation steps; do not restore old source links or icon solutions based on them.
