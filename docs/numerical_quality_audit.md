# Numerical verification and coverage audit

The latest recorded baseline passed 239 GoogleTests and 296 Python tests on Linux/WSL. The coverage measurements below describe the explicitly listed earlier source/workload combinations and have not been recomputed for every current module. Coverage is an execution metric, not proof of correct results, numerical convergence, biological validity or absence of bugs.

## Recorded coverage measurements

| Scope | Executed lines | Executed branch edges | Workload |
|---|---:|---:|---|
| C++ core, initial | 828/851 (97.30%) | 1470/2222 (66.16%) | 180 GoogleTest |
| C++ core, after regressions | 831/853 (97.42%) | 1473/2224 (66.23%) | 186 GoogleTest |
| C++ core, plus integration | 848/853 (99.41%) | 1599/2224 (71.90%) | 186 GoogleTest + four executable output checks |
| All C++ src/, plus integration | 1055/1067 (98.88%) | 2167/3352 (64.65%) | Same expanded workload |
| All Python, initial | 1380/4392 (31.42%) | 376/1516 (24.80%) | 136 tests; parent-process measurement |
| All Python, expanded | 1473/4420 (33.33%) | 406/1526 (26.61%) | 143 tests + CLI checks; Python subprocess tracing enabled |
| Nine named Python analysis/audit modules | 513/547 (93.78%) | 147/162 (90.74%) | Same expanded workload |

C++ counts use gcov-reported executable lines in src/*.cpp. Core excludes the four *_main.cpp/main.cpp executable entry points. Headers, tests, GoogleTest and system libraries are excluded. Branch counts include compiler-generated exception edges; they are not MC/DC or directly comparable to Python branch metrics. Some remaining gcov line entries are closing braces or exception cleanup paths. The initial C++ executable-driver line coverage was zero because that measurement only ran GoogleTest. The larger final increase primarily comes from actually exercising the entry points, not from hundreds of new unit tests.

All Python includes every script under python/, archived gastric studies, plotting, renderers and campaign entry points; no files are omitted to raise the percentage. The low global value exposes substantial gaps in command-line campaign/graphics paths. The named numerical/audit subset is reported separately and never substituted for global coverage: coculture_classes.py, coculture_dynamic_fit.py, coculture_identifiability.py, coculture_observation.py, signal_tracking.py, study_support.py, validate_antigen_patch.py, validate_coculture.py, validate_coculture_growth.py. Source totals changed slightly because measurement/checking tools and regression fixes were added. The final workload also traces child Python processes, so this is not a controlled estimate of the effect of extra unit tests alone.

## Failures found and fixed

1. A swept-sphere collision with representable coordinates, displacement, radii and endpoint could miss an entry because the intermediate sum d+r overflowed. New regression: start x=-1.4e308, displacement 7e307, both radii 5e307. Before the fix the move ended inside the obstacle without reporting collision. Normalize the sum before addition only in the overflow regime; ordinary-range arithmetic is preserved. This is a floating-point stress test, not a biological length scale.
2. The antigen-output auditor accepted a live target radius changed from 5 to 4 um. It now checks fixed live radii, upper radius limits and non-increasing dead radii across frames.
3. The auditor accepted a changed outside-initial-box count despite unchanged positions. It now recomputes the count at exported times.

The regressions were executed against the old implementations: one new C++ and two new Python cases failed as intended. Logs remain in results/quality_20261029_regressions/. All pass after the fixes.

## Additional tests

Six C++ cases cover the overflow regression, analytic collision scaling across length units, rigid-coordinate equivariance, identical dynamic Gillespie paths under volume-unit conversion, time-unit scaling including effector budgets with both division/loss, and zero-duration path exposure. Four Python cases check dimensional transformations of conditional estimates/continuous-time likelihood density and rejection of corrupted exports. Three integration tests exercise the short A/B/OR campaign, source/output hashes, class-summary conservation and refusal to overwrite completed evidence.

All 186 GoogleTest and 143 Python tests pass. The same 186 GoogleTest pass in a separate AddressSanitizer + UndefinedBehaviorSanitizer build, including leak detection and halt-on-UB settings, with no diagnostics in this run. This does not establish safety of unexecuted paths or all platforms. Four instrumented executable entry points produce outputs independently checked by existing validators; missing arguments fail. One saved ordinary-scale 120-minute spatial reference has byte-identical counts after the collision fix. Prior scientific campaigns/videos are retained, not recomputed or relabeled under new source hashes.

## Reproduce

Use separate build directories and fresh counters when measuring. The following sequence assumes build-quality-coverage is a NEW directory; for repeat measurements use a new directory or explicitly reset only generated .gcda files within the chosen build after checking its resolved path. Do not delete scientific output folders.

```sh
cmake -S . -B build-quality-coverage -DCMAKE_BUILD_TYPE=Debug -DCARTFFRONT_ENABLE_COVERAGE=ON
cmake --build build-quality-coverage -j 4
ctest --test-dir build-quality-coverage --output-on-failure
python3 python/check_cli_outputs.py build-quality-coverage results/new_cli_checks
python3 python/collect_cpp_coverage.py build-quality-coverage results/new_cpp_coverage

python3 -m venv --system-site-packages .venv/quality
.venv/quality/bin/python -m pip install coverage==7.17.0
.venv/quality/bin/python -m coverage erase
.venv/quality/bin/python -m coverage run -m unittest discover -s tests -p "test_*.py"
.venv/quality/bin/python -m coverage run python/check_cli_outputs.py build-quality-coverage results/new_python_cli_checks
.venv/quality/bin/python -m coverage combine
.venv/quality/bin/python -m coverage json
.venv/quality/bin/python -m coverage html

cmake -S . -B build-quality-sanitize -DCMAKE_BUILD_TYPE=Debug -DCARTFFRONT_ENABLE_SANITIZERS=ON
cmake --build build-quality-sanitize -j 4
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 build-quality-sanitize/cartffront_tests
```

.coveragerc records the full Python scope, branch measurement and subprocess patch. Coverage and sanitizer builds are intentionally separate; simultaneous options are rejected. C++ coverage needs GCC/gcov; sanitizer flags support GCC/Clang. Python integration tests currently expect normal executables in build/, so build and test the normal configuration first. When used without prior generated reference results, the CLI checker reports reference comparison unavailable instead of fabricating a pass. No graphics rendering is included in the measured Python workload.

## Next gaps

Prioritize tests for interrupted/full campaign recovery and source integrity, realistic interval-censored observation likelihoods, more representable-range numerical cases and selected renderer/data-boundary failures. Additional campaigns need prespecified timestep/Monte Carlo precision criteria. More coverage does not supply missing biological constraints, and a 100% line target is not a substitute for adversarial numerical tests.

## Tool versions

- compiler: g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- gcov: gcov (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- python: Python 3.12.3
- coverage: Coverage.py, version 7.17.0 with C extension

## Verification reports

- [Continuous-reference verification](numerical_reference_verification.md) covers exact laws, error bounds, first-order splitting and isolated defect checks.
- [Spatial timestep sensitivity](spatial_timestep_sensitivity.md) reports full-population changes across three timesteps.
- [Pipeline integration tests](pipeline_integration_tests.md) cover execution, evidence integrity and reporting boundaries.
- [Clean-checkout verification](clean_checkout_verification.md) records the source/build/environment scope of the isolated checkout check.
- [Microwell reproduction](majzner_microwell_reproduction.md) records source-data checks and competing-risk adapter verification.

Sanitizer evidence applies to the workloads specified in those reports. The recorded coverage percentages retain their original scope.
