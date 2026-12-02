# Autodesk Fusion: groundwork for a parametric sketch add-in

Documented on 2026-11-28 based on Autodesk's API documentation. This is a technical research document; the object's shape and final functionality have not yet been determined. No implementation or verification in Fusion has been performed.

## Intended workflow

1. The user edits a sketch and starts our command.
2. The user selects a point and enters parameters.
3. On OK, the add-in creates the object's lines, geometric constraints and driving dimensions.
4. Parameters can be changed later through User Parameters and possibly a custom editing dialog.
5. The sketch updates, and a downstream Extrude should continue working within the parameter changes we support.

The add-in should create sketch geometry. Extrude is a downstream operation the user may have created independently.

## Recommended architecture

Use a Python add-in and let Fusion's standard parametric system drive the geometry:

```text
User Parameters
    → expressions in driving sketch dimensions
    → sketch geometry and profile
    → downstream Extrude
```

Calculating coordinates and drawing lines at creation does not by itself produce a parametric sketch. Dimensions and constraints must describe how the geometry should change.

A sketch dimension has an associated model parameter. Its expression can reference a User Parameter, for example:

```python
# Illustrative example; dimension must be an existing driving dimension.
dimension.parameter.expression = "GS_01_width / 2"
```

User Parameters can be created through `design.userParameters.add(...)` or selected from existing parameters. Preserve expressions when the user enters something like `width / 2`; saving only the evaluated number would lose the link.

If all shape changes are expressed with standard Fusion dimensions and constraints, relationships reside in the document and do not need our Python code for recomputation. This is an architectural conclusion, not yet verified with our geometry. Fusion still needs to perform the calculation; the user may have disabled Automatic Compute.

Sources:

- [SketchDimension.parameter](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SketchDimension_parameter.htm)
- [ModelParameter.expression](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_ModelParameter_expression.htm)
- [UserParameters.add](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_UserParameters_add.htm)
- [Create or edit parameters](https://help.autodesk.com/view/fusion360/ENU/?contextId=SLD-MODIFY-CHANGE-PARAMETERS)

## Command, point selection and lines

Fusion's command system supports dialogs and events for execution, validation and preview, among other things. Final document changes can be made in the command's `execute` event on OK.

- Check that `app.activeEditObject` is an `adsk.fusion.Sketch`.
- Use `SelectionCommandInput` with the `SketchPoints` filter and a one-point selection limit.
- Also check that the point belongs to the intended sketch. The type filter alone does not guarantee this.
- Create lines through `sketch.sketchCurves.sketchLines.addByTwoPoints(...)`.
- Reuse existing `SketchPoint` objects where lines should share endpoints; add the appropriate constraints and dimensions.
- If the object should follow the selected point, the link must be expressed geometrically. Reading the point's coordinates at creation alone is insufficient.

It remains to be decided whether Point means an existing sketch point, a line endpoint or also a new point placed by the user. The initial proposal is an existing point in the active sketch.

Sources:

- [Fusion Commands](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Commands_UM.htm)
- [Selection Filters](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SelectionFilters_UM.htm)
- [SketchLines.addByTwoPoints: example](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SketchLines_addByTwoPoints_Sample.htm)

## Preserve downstream Extrude

Our design principle is to change existing dimensions and preserve the sketch's entities and profile structure. Avoid deleting the entire contour and creating new lines on every parameter change. This reduces the risk of lost references but does not guarantee every change.

| Change type | Assessment before implementation |
| --- | --- |
| Width, height, angles and distances with the same contour structure | Good candidate for standard dimensions and constraints |
| Changed number of lines, holes or repetitions | Requires specific investigation and profile-reference tests |
| Contour becomes open, self-intersecting or collapses | Can invalidate Extrude and must be prevented or handled |

Allowed parameter ranges must be determined from the object's geometry. We should also distinguish between Extrude retaining its profile and later features, such as fillets, retaining their edge references.

### Specific API warning: deferred sketch computation

Autodesk warns that setting `sketch.isComputeDeferred = True` when modifying an existing sketch used by features can cause incorrect profile results in dependent features.

Documented alternatives are to:

- avoid deferring sketch computation, or
- roll the timeline to immediately after the sketch, make the change with computation deferred, then restore the timeline.

If deferred computation is used, state must be restored even on failure. This performance optimization should only be introduced when needed and verifiable.

Source: [Sketch API reference, especially isComputeDeferred](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Sketch.htm).

## Later editing and saved metadata

The first option is editing through Change Parameters. A custom editing dialog can later find the object and update the same parameters.

Fusion Attributes can store named string values on entities and in the design. We can use this for, for example:

- object identity and schema version,
- links to the parameters and entities belonging to the object,
- settings that are not numeric dimensions.

Multiple objects need separate identities and unique parameter names. Metadata should help us find and edit the object; it does not replace parametric relationships. Handling deleted entities, manually changed geometry and renamed parameters needs design and testing.

Source: [Fusion Attributes](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Attributes_UM.htm).

## Custom Features: possible alternative with Preview limitations

Custom Features can provide a custom timeline node, editing dialog and compute event when dependencies or parameters change. This may be relevant if standard sketch parametrization is insufficient.

However, the relevant API parts are marked **Preview** at the time of research. Autodesk explicitly advises against distributing programs using Preview features because the API may change. We should therefore not base the first distributable version on this without a new decision and a fresh API-status check.

Autodesk also describes limitations for custom compute: the supported combination consists of base features, sketches and combine features. It is not a general facility for arbitrary model changes during recomputation. The fact that our object consists of sketch geometry does not mean every intended editing operation automatically works.

Sources:

- [Fusion Custom Features](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomFeatures_UM.htm)
- [CustomFeatureDependencies.add: Preview status](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomFeatureDependencies_add.htm)

## Language, development environment and units

Python is recommended for the first version. Autodesk describes an add-in as something that can load at startup and remain active to handle commands and events. VS Code is used for editing and debugging. A local development project can be linked from Scripts and Add-Ins in Fusion.

The documented development environment covers Windows and macOS. Our current Linux workspace can be used for source code and documentation; actual integration and geometry verification need a runnable Fusion environment.

The Design API's internal length unit is centimetres and its angle unit is radians. The user's document may use millimetres and degrees, for example. Use `ValueInput.createByString(...)` for expressions with units and `UnitsManager` for validation, evaluation and formatting. Raw API numbers must be interpreted according to the method's internal units.

Sources:

- [Python Specific Issues](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/PythonSpecific_UM.htm)
- [Creating a Script or Add-In](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/WritingDebugging_UM.htm)
- [C++ Specific Issues: platforms](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CPPSpecific_UM.htm)
- [Understanding Units in Fusion](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Units_UM.htm)

## Questions when defining object functionality

- Which contour should be created, and what does the selected point mean for placement?
- What parameters exist, what are their units and what ranges are valid?
- Do parameters change only dimensions or also the number of lines and profiles?
- Should the object follow when the reference point moves?
- Should multiple objects be allowed in the same sketch?
- Should existing User Parameters be reused, new ones created or both supported?
- Is a custom editing dialog needed in the first version?
- Should the user be allowed to edit generated lines manually?

## Proposed verification when implementation starts

First build a small representative prototype with real geometry and check the following in Fusion:

1. Create the object from a point and extrude its intended profile.
2. Change each parameter, including expressions referencing other parameters.
3. Check sketch and Extrude health states and that the correct profile is still used.
4. Move the point if following placement is to be supported.
5. Try valid boundary values and reject combinations producing invalid geometry.
6. Check Undo/Redo and that cancelling a command leaves no unintended changes.
7. Save, close and reopen the document; check parametrization and metadata again.
8. Check recomputation with the add-in disabled if using only standard sketch parametrization.
9. Try multiple objects and documents with different length units.

If the number of segments or profiles is to be changeable, include this early in the prototype. Stability for that kind of change must not be assumed merely because simpler dimensional changes work.
