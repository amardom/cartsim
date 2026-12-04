# Resumable local campaigns

The fixed spatial-recognition design can now run through `python/campaign_runner.py`.
This Linux/WSL coordinator launches independent single-threaded C++ processes,
normally four at a time. It does not yet dispatch distributed Slurm jobs.

## Start, pause and resume

Short example (two paired blocks = 48 total cases), initially capped at five new
case launches:

```sh
python3 python/campaign_runner.py results/new_resumable --executable build-release/cartffront --workers 4 --seeds 2 --max-cases 5
python3 python/campaign_runner.py results/new_resumable --executable build-release/cartffront --workers 4 --seeds 2 --resume
```

Prepared example for a future approximately half-day allocation; choose the number
of blocks from the scientific design and storage budget rather than this example:

```sh
python3 python/campaign_runner.py results/new_budgeted --executable build-release/cartffront --workers 4 --seeds 32 --wall-seconds 43200
python3 python/campaign_runner.py results/new_budgeted --executable build-release/cartffront --workers 4 --seeds 32 --wall-seconds 43200 --resume
```

Thirty-two blocks here mean 768 finite cases, not a command to keep a machine busy
for twelve hours. The process ends earlier if the design finishes. No half-day run
was launched in this increment. Workers are not CPU-pinned; choose their count for
the allocated host. Wall and case limits can change across invocations.

`--max-cases` caps **new case launches in the current invocation**, including failed
attempts. Reused results do not count toward this cap. `--wall-seconds` is a soft
dispatch budget for the execution session, after startup checkpoint verification:
once it expires, no new case starts and in-flight cases finish. Runtime can therefore
exceed the budget by the remaining time of the slowest active case, plus report I/O.
It is not a hard per-case timeout. Zero starts no new cases. SIGINT/SIGTERM to the
coordinator request the same orderly stop. A process-group interrupt can also stop
children; interrupted attempts remain available for inspection and are retried.

## Integrity and recovery

- Each validated case gets an atomically replaced JSON checkpoint with parameters,
  computed endpoints and SHA256 hashes of its six essential output files.
- Resume checks file hashes and reruns scientific output validation before reuse.
  Changed/corrupt completed results cause `verification_failed`, not silent repair.
- Exact design, engine hash and source hashes are frozen. A change requires a new
  campaign directory. Resume must specify the same seed count and engine contents.
- A failed or hard-interrupted attempt without a checkpoint is retained; a fresh
  numbered attempt is used on retry. No simulation-internal time state is saved:
  that individual case restarts from t=0, while completed cases are reused.
- A Linux advisory lock prevents two cooperating coordinators from writing the
  same campaign simultaneously. The lock is released when the process exits.
- Checkpoints, not the last manifest count, determine reusable progress after a
  hard stop. Manifest states distinguish running, paused, failed, verification_failed
  and complete. `paused` is a campaign dispatch status, not an autonomous agent goal.
- The current implementation preserves rather than deletes failed attempts. Account
  for their storage when planning large campaigns; not all filesystems guarantee
  atomic-write durability under host/power failure.

No incomplete-design scientific report is produced: a paused run gets `progress.md`.
Complete runs regenerate the report from the entire validated design. Inspect the
manifest's status before using report files, especially after a failed integrity
check. Campaign revalidation and final reporting are deliberately serial.

## Scientific report

The design remains the documented map x clearance x rate x dt experiment. Each
block shares geometry, map realization and matched dynamic seeds across factors.
The report contains primary paired interactions, deterministic exploratory bootstrap
intervals over independent replicate blocks, and per-arm numerical controls.
Intervals are pointwise and do not establish population precision with few blocks.

Per-arm coarse-minus-fine kill differences have an exploratory +/-1-cell interval
target. Its failures are reported even when cancellation makes the primary
interaction refinement screen pass. Neither screen is a convergence proof.
All cases completing successfully is distinct from scientific/numerical acceptance.
The code does not reproduce GSU fluorescence or establish biological calibration.

## Verification

Seven Python tests cover exact budgets and reuse, zero time, corrupt checkpoints,
changed executable/design, preservation/retry of partial attempts, coordinator
exclusion, and failed engines. All 40 Python tests and 123 GoogleTest pass; no C++
model changes were introduced in this increment.

An executable-level test uses two blocks and four workers. It pauses after five
case launches, checks a zero-time resume, sends SIGTERM during another session,
resumes to completion, and compares against a separate continuous 48-case run.
Verification artifacts are in ignored `results/campaign_resume_verification_20261028/`.
The real test passed: SIGTERM preserved ten completed cases; the full resumed run
started exactly 48 cases in total, with no duplicate completed work. Its paired
outputs, numerical controls, bootstrap summaries and report match the continuous
run byte for byte. `cases.csv` matches after excluding measured runtime. The two
48-case campaigns used four workers each, sequentially. This was not a half-day run.

The generated two-block report flags 3/12 per-arm numerical intervals outside the
one-cell target, demonstrating why computational completion is distinct from
scientific acceptance. These small-sample results need further refinement, not
biological interpretation. A machine-readable `verification.json` records the
infrastructure checks.
