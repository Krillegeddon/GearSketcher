"""Walk explicit constraint relationships without comparing entity tokens."""


def optional_items(collection):
    """Fusion may return null rather than an empty entity/constraint array."""
    return () if collection is None else collection


def connected(start,target,neighbors):
    pending,visited = [start],[]
    while pending:
        current = pending.pop()
        if current == target:
            return True
        if any(current == previous for previous in visited):
            continue
        visited.append(current)
        pending.extend(optional_items(neighbors(current)))
    return False


def apply_coincidence(add_constraint,is_on_line):
    """Accept Fusion's explicit 'already applied' result only on the target line.

    A native relationship may be implied by constraints that are not exposed as
    a direct CoincidentConstraint. Do not treat geometric overlap alone, generic
    offset errors, or arbitrary solver failures as proof of a relationship.
    """
    try:
        return add_constraint()
    except RuntimeError as error:
        if ("constraint has already been applied to the selected sketch object" in str(error).casefold()
                and is_on_line()):
            return None
        raise
