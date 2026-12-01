"""Internal parameter-prefix allocation and validation (no user Name field)."""

import re


def validate_gear_name(name, parameter_names=()):
    name = name.strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
        raise ValueError("Name must start with a letter and contain only A–Z, a–z, digits or underscores (maximum 64 characters).")
    # Reserve the namespace, including parameters from older add-in versions.
    # Case-insensitive comparison avoids names that differ only in capitalization.
    namespace = name.casefold() + "_"
    if any(existing.casefold().startswith(namespace) for existing in parameter_names):
        raise ValueError(f"The name '{name}' is already in use. Choose a different gear name.")
    return name


def next_gear_name(parameter_names):
    names = tuple(parameter_names)
    index = 1
    while True:
        candidate = f"GS{index:04d}"
        if not any(name.casefold().startswith(candidate.casefold()+"_") for name in names):
            return candidate
        index += 1
