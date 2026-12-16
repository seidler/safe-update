"""Select newer RPM releases only within one repository and build target."""
from functools import cmp_to_key

def choices_for(name, available, version):
    choices = set(p for p in available if p.name == name and p.version == version)
    if len(choices) <= 1 or len({p.repository for p in choices}) != 1:
        return choices
    # Different KMP build targets must never be collapsed into one release.
    if len({p.edition.rsplit('-', 1)[0] for p in choices}) != 1:
        return choices
    try:
        import rpm
    except ImportError:
        return choices  # no approximate RPM ordering
    def evr(p):
        v, r = p.edition.rsplit('-', 1)
        e, v = v.split(':', 1) if ':' in v else ('0', v)
        return e, v, r
    ordered = sorted(choices, key=cmp_to_key(lambda a,b: rpm.labelCompare(evr(a),evr(b))))
    return {p for p in ordered if rpm.labelCompare(evr(p),evr(ordered[-1])) == 0}
