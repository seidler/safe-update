"""Explain candidate and lock conflicts without changing the solver state."""
from fnmatch import fnmatchcase
import re


def lock_hits(names, patterns):
    # This is an advisory projection. Repository and edition constraints
    # are evaluated only by zypper, with all system locks still in force.
    if patterns is None:
        return None
    return {name: matches for name in names
            if (matches := [p for p in patterns if fnmatchcase(name, p)])}


def conflicts(names, available, version):
    problems = []
    for name in names:
        choices = sorted({(p.edition, p.repository) for p in available
                          if p.name == name and p.version == version})
        if not choices:
            problems.append(f'{name}: missing')
        elif len(choices) > 1:
            problems.append(f'{name}: ambiguous: ' + ', '.join(
                f'{edition} ({repo})' for edition, repo in choices))
        if re.fullmatch(r'cuda-drivers-[0-9]+', name):
            branch = int(name.split('-')[-1])
            if branch != version[0]:
                problems.append(f'{name}: requires driver branch {branch}')
    return problems
