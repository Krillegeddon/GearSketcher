"""Selection focus policy, independent of Fusion's event scheduling."""

RACK_SELECTIONS = ("pitchLine", "startPoint", "backPoint")


def next_rack_selection(counts, changed=None):
    """Advance on a completed selection, never steal focus from field edits.

    With changed=None this is the initial focus after restoring preselection.
    Clearing a selection leaves focus on the field the user chose to clear.
    """
    if changed is not None and (changed not in RACK_SELECTIONS or counts[changed] != 1):
        return None
    return next((key for key in RACK_SELECTIONS if counts[key] == 0), None)
