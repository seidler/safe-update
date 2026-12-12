# safe-update 1.0.0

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
