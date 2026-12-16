# safe-update 1.4.0

**Author of the initial implementation:** ChatGPT (OpenAI), AI-assisted software development.

Read-only prototype for consistency-aware package updates on openSUSE Leap 16.1. Python 3.11+, no third-party runtime dependencies. Initial profile: NVIDIA G07.

## Run from source

```sh
PYTHONPATH=src python3 -m safe_update.cli --status
PYTHONPATH=src python3 -m safe_update.cli --check --config config/nvidia-g07.toml
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Add `--verbose` to show available editions. Cached metadata is used; refresh separately with `sudo zypper refresh` if needed. Optional installation: `python3 -m venv .venv` then `.venv/bin/pip install .` (build dependencies may require network access).

## Safety

No package installation, removal, unlocking or upgrade is implemented. A common numeric driver version is only a candidate, not proof of installability. RPM release and KMP kernel suffix are excluded from the comparison. EGL, firmware, SELinux policy and CUDA toolkit have independent versions and are excluded. The profile only covers the specified architecture. The checker does not verify loaded modules, kernel ABI, solver transactions, repository priorities, vendor changes, locks or metadata freshness. Keep existing locks. XML tests use synthetic fixtures; real Leap 16.1 integration remains untested. Zypper may maintain internal caches.

Exit codes: 0 = installed group version-consistent, 2 = inconsistent/incomplete installed group, 3 = analysis error. Exit 0 is NOT update approval.

## Roadmap

1.1 solver simulation and validation; 1.2 controlled installation and locks; 1.3 systemd; 2.0 generalized policies.

## Git

```sh
git init
git add .
git commit -m "Initial safe-update 1.0.0 prototype"
```

License selection is pending maintainer confirmation. Add a license before public release.

## Version 1.1.0

The executable `safe-update` can be called by absolute path or through a symlink
from any directory. No PYTHONPATH is necessary. For an independent installation,
use `python3 -m venv ~/.local/share/safe-update-venv` and install the project
with that environment's pip, then link its bin/safe-update into ~/.local/bin.
Remove that link and dedicated environment to uninstall. Never run a user-owned
installation as root. For metadata refresh prefer `sudo zypper refresh` separately.

New options: `--dry-run`, `--json`, `--refresh`. Configuration precedence:
explicit --config, user XDG config (non-root only), /etc/safe-update, bundled profile.
Dry-run preserves existing locks and refuses ambiguous candidate editions. It
may therefore be blocked by locks. It does not install or remove RPMs. Solver
XML validation is experimental and tested only with synthetic fixtures; unknown
structures are rejected. No kernel ABI or installed vendor validation is provided.
The locks XML is captured for inspection, not interpreted as authorization.
Exit 4 means simulation blocked or exact plan not verified; 0 never authorizes
installation. A no-candidate dry-run does not invoke the solver.

## Version 1.1.1

System tools use a fixed system PATH. Kernel diagnostics distinguish MATCH,
MISMATCH and UNKNOWN; a version match is not ABI validation. Default output
summarizes installed packages; --verbose restores individual package details.
Lock names are best-effort XML diagnostics; unknown formats remain UNKNOWN.
No arguments prints help. JSON retains raw lock XML and installed package data.
The 1.1.0 no-candidate path was tested on Leap 16.1; actual candidate solver
validation and real lock XML parsing still require integration testing.

## Version 1.2.0

Run ./safe-update --check --verbose first. Use ./safe-update --dry-run --json
to inspect a candidate with the current system locks. No lock is removed.
Each lock can contain multiple names. lock_matches uses shell-style patterns
on package names only. Version, repository and other constraints can change
the actual effect. Zypper evaluates those during the simulation. Unrecognized
lock inventories block simulation. The dry run never grants approval.

Installed cuda-drivers and cuda-drivers-NNN RPMs of the profile architecture
join the driver group automatically. This conservative policy requires the
same normalized upstream version and checks numeric branch suffixes. It may
exclude independently versioned metapackages. CUDA toolkit/runtime versions,
other architectures and application compatibility are outside this check.
Candidate issues list missing packages and competing editions or repositories.
The highest complete candidate is checked without falling back on ambiguity.
A partial newer set alone produces NO UPDATE and no solver call.
Inspect missing_by_version even on exit 0. Solver discrepancies are in
simulation.reasons. A command failure is reported in simulation.reason.

Run PYTHONPATH=src python3 -m unittest discover -s tests -v from the source
directory for offline tests. Future editions in tests/test_future.py are
synthetic. Live verification on Leap 16.1 with a complete update is pending.

## Version 1.3.0

Candidate diagnostics now distinguish incomplete sets, repositories outside an
explicit local alias allowlist, and KMP build targets differing from the running
kernel. Configure `allowed_repositories` only after inspecting `zypper lr -u`;
the default empty list blocks NVIDIA simulation. Aliases alone do not authenticate
repository origin. KMP edition parsing is a conservative build-target comparison,
not a kernel ABI or signature check. A different target may still be ABI-compatible.
NVML compares installed libnvidia-ml RPM versions with the loaded module; it does
not inspect the actual dynamically loaded library. Unknown or mismatched module
state blocks NVIDIA simulation. Existing locks remain intact. Meta dependencies
are checked only indirectly by the existing solver simulation; kernel updates,
CUDA toolkit compatibility and repository signatures require separate verification.
No automatic approval or lock removal is implemented. Offline synthetic tests only.

## Version 1.4.0
Repository display names are resolved to unique aliases using the XML repository inventory. Unknown identities are blocked by the allowlist. For the tested Leap setup, after verifying URLs, use `allowed_repositories = ["NVIDIA", "openSUSE:repo-oss"]`. The default remains empty. Same-repository releases are ranked using the system Python rpm bindings (python3-rpm); without them ambiguity remains. Different repositories and KMP targets remain ambiguous. Runtime NVML is checked with nvidia-smi. Cached metadata age, per-package repository rules, signatures and ABI are not yet verified. No installation approval.
