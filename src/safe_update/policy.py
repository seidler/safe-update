"""Conservative NVIDIA candidate diagnostics; never authorizes installation."""
import re

KMP = 'nvidia-open-driver-G07-signed-kmp-default'

def assess(names, available, version, kernel, allowed_repositories=()):
    rows = [p for p in available if p.name in names and p.version == version]
    missing = [n for n in names if not any(p.name == n for p in rows)]
    untrusted = sorted({p.repository for p in rows if p.repository.startswith('UNRESOLVED:') or p.repository not in allowed_repositories})
    targets = sorted({m[1].replace('_', '-') + '-default' for p in rows if p.name == KMP
                      if (m := re.search(r'_k(\d+(?:\.\d+)*_\d+(?:\.\d+)*)-', p.edition))})
    statuses = []
    if missing:
        statuses.append('INCOMPLETE UPDATE')
    if untrusted:
        statuses.append('UNTRUSTED REPOSITORY')
    if KMP in names:
        if KMP in missing:
            statuses.append("KMP MISSING")
        elif not targets:
            statuses.append('KMP TARGET UNKNOWN')
        elif kernel not in targets:
            statuses.append('KERNEL UPDATE REQUIRED')
    if not statuses:
        statuses.append('CONSISTENT CANDIDATE')
    return dict(statuses=statuses, missing=missing, untrusted_repositories=untrusted,
                kmp_targets=targets, running_kernel=kernel, installation_approved=False)

def nvml_status(installed, loaded):
    versions = sorted({p.version for p in installed if p.name == 'libnvidia-ml'})
    if not loaded or not re.fullmatch(r'\d+(?:\.\d+)+', loaded) or not versions:
        return 'UNKNOWN'
    return 'MATCH' if versions == [tuple(map(int, loaded.split('.')))] else 'NVML VERSION MISMATCH'
