# Frozen R&D Archive (`labs/archive/`)

Historical iterations, superseded prototypes (`V1–V4` dead ends, intermediate `R1–R4` / `C01–C08` rounds, `MW_95 v2–v4`, `MW_229 v3`, legacy one-off packers/renderers, and `archive_jobs/`).

- **Read-only by convention:** Never import from `labs/archive/` in new code.
- **Want to pull something back into R&D or re-run an old experiment?**
  ```powershell
  python labs/archive/run_archived.py labs/archive/<cluster>/<script.py> [args...]
  ```
  `run_archived.py` automatically loads `cosplaydad`'s compatibility import resolver so even old scripts execute cleanly.
