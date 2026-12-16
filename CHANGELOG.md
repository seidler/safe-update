# Changelog

## 1.0.0
- Read-only RPM and Zypper analysis.
- NVIDIA G07 profile and regression tests.

## 1.1.0
- External launcher and configuration discovery.
- Kernel diagnostics, raw lock XML, JSON and missing-package reports.
- Conservative dry-run with exact candidate matching; no lock bypass.
- Experimental solver XML validation; no installation approval.

## 1.1.1
- Fixed system tool search path and explicit running-kernel lookup.
- Three-state kernel diagnostics with errors, summary output and decision.
- Best-effort lock names, help without arguments and regression tests.
- No installation or lock bypass; solver and ABI limitations remain.

## 1.2.0
- Report possible lock matches, including multiple names per lock.
- Include installed cuda-drivers and numeric branch metapackages for the profile architecture.
- Explain missing and ambiguous candidates and solver plan deviations.
- Add offline future-version scenarios.

## 1.3.0

- Add conservative KMP target, repository allowlist and NVML diagnostics.
- Preserve locks and read-only solver simulation.

## 1.4.0
- Resolve repository aliases conservatively; rank same-source RPM releases using rpm bindings.
- Distinguish missing KMP, add compact candidate output and NVML runtime probe.
