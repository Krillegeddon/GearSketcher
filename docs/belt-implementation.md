# Timing Belt and Timing Cogwheel — version 0.14

## Two matching products

**Sketched Timing Belt** replaces Sketched Belt. **Sketched Timing Cogwheel** is a new feature for belt drives. The standard Cogwheel, Rack and Internal Gear retain their previous mathematics. The timing family must not be combined with their profiles.

Belt takes a centre point, Module, Number Of Teeth, Thickness and Tooth Height. Tooth Profile is read-only **Trapezoidal**. Timing Cogwheel takes its own centre point, Number Of Teeth, Module, Belt Thickness, Tooth Height and Clearance. All inputs are independent; no belt reference is saved. Shared User Parameter expressions can be entered manually in the corresponding fields.

Module is a convenient way to specify pitch `p=πm`. Industrial timing profiles normally specify pitch and a defined profile family; arbitrary module, backing thickness and tooth height do not make a standardized T5 or GT2 product.

## The profile actually implemented

Profile ID: `trapezoidal-40-v1`.

- The trapezoid's included flank angle is 40°, or 20° per side.
- The flat tooth root width is `w=0.53p`.
- The flat tooth tip width is `w_tip=w-2H tan(20°)`.
- H is Tooth Height, t is Thickness (continuous backing only, excluding tooth height).
- Tooth pitch is measured on the backing centreline, assumed to be the effective neutral line.
- The timing family has no selectable pressure angle, backlash or fillet fields.
- Root and tip corners are sharp. Circular arcs and curved flanks are approximated with four line segments per part, totalling 20 segments per master period.

The 40° angle and width ratio are inspired by T5: [SDP/SI's profile overview](https://sdp-si.com/D815/D815-Reference-Section.pdf) shows 40° and a 2.65 mm root width at 5 mm pitch. This is **not** a full implementation of the standard's radii, tolerances or pulley tooling. The first version promises compatibility within its own geometric model, not with purchased T5/HTD/GT2 parts.

Defaults: belt tooth count 64, Module `5 mm / PI` (5 mm pitch), Thickness 2 mm, Tooth Height 1.2 mm. This gives a T5-inspired tooth width but arbitrary backing; the profile is therefore shown as custom. The timing pulley defaults to 12 teeth and Clearance 0.1 mm. Both support 8–512 teeth, within the contour's other validity limits. 200-tooth timing pulleys are supported; the corresponding performance limit for standard Cogwheel is unchanged.

## Shared geometry

For a belt with N teeth:

`R_belt = N*p/(2π) = Nm/2`

`backing_inner = R_belt-t/2`

`backing_outer = R_belt+t/2`

`tooth_tip = R_belt-t/2-H`

One period in the neutral line's arc coordinate runs from `x=-p/2` to `x=p/2`. Tooth root corners lie at `x=±w/2`; tip corners at `x=±w_tip/2`. The angle is `45°+x/R_belt`. Visible points lie in the first quadrant relative to the centre point. The pitch circle is construction geometry; the outer circle and toothed inner contour bound the belt material.

For a Timing Cogwheel with z teeth:

`R_wheel = z*p/(2π) = zm/2`

`land_radius = R_wheel-t/2-C`

`groove_radius = R_wheel-t/2-H-C`

`groove_half_root = w/2+C`

`groove_half_tip = w_tip/2+C`

Angles are calculated using the same x coordinates along the neutral line, but divided by `R_wheel`. C is Clearance: radial clearance and nominal widening per side at the pitch line. C is not an exact constant normal offset to every flank; actual flank spacing is affected by curvature. C does not change pitch diameter.

At C=0, the timing pulley's contour is exactly the inner contour of the belt virtually bent around this pulley, with the same sampled points. Belt material lies outside the contour and pulley material inside. Positive C makes the pulley smaller and widens its grooves. No separate outer circle may create a circular body that fills the grooves; the pulley's only normal outer contour is the circular pattern. The pitch circle is construction geometry. The user draws any shaft/centre hole.

## Why this works for different tooth counts in the model

When the same belt bends from the print radius to another radius, we assume length is preserved along the backing centreline. A point at distance u inward from this line moves from `R_belt-u` to `R_wheel-u`, while its local angle changes from `x/R_belt` to `x/R_wheel`. The timing pulley is constructed using exactly this mapping.

The same definition can therefore produce 12-, 24- or 200-tooth timing pulleys without the belt needing a mating-pulley parameter. Changing belt tooth count changes belt length/print diameter, but not pulley diameters. The pulley's pitch circle lies outside its tooth tips/lands, unlike a standard Spur Gear.

This is a consistent **geometric bending model**, not a verified material model for TPU. Tooth stiffness, large deformations and pretension can shift the neutral line. The model omits reinforcing cords, shrinkage and manufacturing tolerances. A test print is required. The user must also check total belt length and a feasible path around the chosen pulleys; a 64-tooth belt cannot wrap around a 200-tooth pulley. Paths, centre distances and pretension are not calculated here.

## Storage and editing

Belt stores four sketch-owned input dimensions: teeth, module, thickness, tooth_height. Timing Cogwheel stores five: teeth, clearance, module, thickness, tooth_height. The pulley's thickness is belt backing thickness, not pulley body thickness. It is needed for `land_radius = R_wheel − thickness/2 − clearance`. This follows from the chosen centreline model for TPU. The belt tooth count is not needed for the pulley profile.

No User Parameters are created automatically. Entered expressions such as `DriveModule` are saved and encoded in native sketch dimensions. The user can use the same User Parameter on several objects; otherwise the objects are independent. No source reference, global update event or timeline order between objects is needed.

Edit SketchedGears Object displays all the respective inputs and preserves contour lines and patterns. No gear symbols are created. Older definitions are not migrated.

## Code and verification

`belt_geometry.py` describes both profiles. `belt_backend.py` and `timing_backend.py` call `ring_backend.py` with their respective independent inputs. `belt_command.py` and `timing_command.py` provide the dialogs. `sketch_storage.py` and `sketch_editor.py` store and edit them.

Local tests check neutral-line pitch, thickness, tip/root widths, sector closure and self-intersections. Points from the same 64-tooth belt are mapped to 8/12/24/200/512-tooth pulleys and compared with the actual contour at zero clearance. Positive clearance is checked against the polygon contour of the virtual mesh. Tests check five independent pulley inputs, creation without a belt, editing without a source and that editing a belt does not affect an independent pulley.

`fusion_checks/TimingSmoke/` creates a new unsaved document, extrudes a belt and two pulleys and edits the objects independently. The script has **not been run in Fusion here**. The native solver, preserved Extrude and physical TPU fit need testing.

## Background

The previous belt used a bent rack with its pitch line within the tooth height. The user's TPU test produced teeth too closely spaced around a standard Cogwheel. A later proposed compensation for a single pulley did not meet the goal of the same belt fitting different pulley sizes and is not used. Version 0.12 therefore replaces both belt model and mating profile with a separate timing concept.

Sources: [SDP/SI on profile geometry](https://sdp-si.com/D815/D815-Reference-Section.pdf), [SDP/SI on pitch line and pulley diameter, section 8](https://sdp-si.com/D820/PDFS/Technical-Section.pdf). A standard belt has its load-bearing cord at the pitch line; choosing the centreline of our homogeneous TPU backing is our own simplified assumption.

## Sketched Timing Distance Line — version 0.14

Select an existing straight line in the active sketch and enter Module, Belt Number Of Teeth, Wheel 1 Number Of Teeth and Wheel 2 Number Of Teeth. All fields accept User Parameter expressions. Belt and pulley objects do not need to exist and no object sources are saved. Tooth counts are validated as integers 8–512.

The command drives the line's **centre distance**, not the tangent length of a belt span. The line's construction status is preserved. The command does not place pulleys automatically. The user attaches the line's endpoints to the model and determines direction/position with standard constraints.

The dimension uses nominal pitch length and pitch radii, not the print ring's outer diameter. The model describes an open belt around two pulleys, without crossing, idlers, stretch or pretension. Thickness, Tooth Height and Clearance do not change these nominal pitch dimensions.

### Calculation

Let `L=πm*N_belt`, `r1=m*z1/2`, `r2=m*z2/2`, `d=abs(r1-r2)` and C be the centre distance. The full geometric length is:

`L(C)=2C*sqrt(1-(d/C)^2)+π(r1+r2)+2d*asin(d/C)`

See [SDP/SI's handbook, section 22](https://www.sdp-si.com/D820/PDFS/Technical-Section.pdf) for open-belt arcs, tangents and centre distance. The equation is used here in an equivalent form with radii and radians.

For equal pulleys, the result simplifies to `C=(L-2πr)/2`. For unequal pulleys, the equation is solved with eight Newton steps starting from `C0=(L-π(r1+r2))/2`. The derivative is `2*sqrt(1-(d/C)^2)`. For the supported physical branch `C>=r1+r2`, the solution is unique and the initial value lies above the root. A belt that is too short is rejected using the limit `L_min=L(r1+r2)`. This is a conservative requirement for non-overlapping pitch circles, not a check of mechanical load or minimum teeth in mesh.

### Persistent updates

Nine small construction circles carry the initial value and eight calculation steps as standard native diameter dimensions. Each step references the preceding dimension instead of expanding the expression exponentially. Helper lengths are encoded as `D=0.05 cm+0.01*C` to keep geometry small. The final dimension on the selected line references the last step.

Four additional construction circles carry the independent inputs. Expressions use these dimensions, which may in turn reference manually created User Parameters. No compute callback is required. A total of 13 circles are created: four inputs and nine solver steps. The final expression's native condition invalidates a belt that is too short through a zero denominator.

Sketch attributes under `SketchedGearsTimingDistance` save the line, its final dimension, helper dimensions and inputRecords with source expressions. No belt/pulley references are saved. The line appears in **Edit SketchedGears Object** as **Timing Distance Line**, with module, belt tooth count, both pulley tooth counts and calculated centre distance. The tagged line can be selected with Pick Object. Alternatively, rerun **Sketched Timing Distance Line** with the same line. The dialog reloads saved expressions and reuses existing dimensions.

### Prerequisites and testing

The line must be locally drawn and free to change length. Fixed/projected geometry is rejected. An existing driving aligned dimension between the endpoints can be reused. A horizontal/vertical endpoint dimension must be removed first; otherwise duplicate length requirements may result. Other existing constraints are never deleted automatically. Native solver errors abort the command transaction.

Local tests verify equal/unequal radii, module scaling, boundary cases, short belts, saved expressions updating without callbacks and editing without duplication. `fusion_checks/DistanceSmoke/` is a Fusion script **not yet run** that creates three independent lines without belts or pulleys and changes four shared User Parameters to check automatic recalculation.
