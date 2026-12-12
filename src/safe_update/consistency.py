"""A common version is a candidate, not transaction approval."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Result:
    consistent: bool
    missing_installed: tuple
    missing_available: tuple
    common: tuple
    newer: tuple

def analyze(names, installed, available):
    if not names:
        raise ValueError('Empty group')
    current = {n:set() for n in names}
    offered = {n:set() for n in names}
    for rows,target in ((installed,current),(available,offered)):
        for p in rows:
            if p.name in target:
                target[p.name].add(p.version)
    versions = set().union(*current.values())
    missing = tuple(n for n in names if not current[n])
    common = set.intersection(*offered.values())
    newer = {v for v in common if v > max(versions)} if versions and not missing else set()
    return Result(not missing and len(versions)==1,missing,tuple(n for n in names if not offered[n]),tuple(sorted(common,reverse=True)),tuple(sorted(newer,reverse=True)))
