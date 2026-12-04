# Clean-checkout verification

## Scope

Verified source commit: `7641676dd61a14ff2917033ed18dca1d4148fea1`.

A new Git clone of the committed local repository was created without copying existing builds, ignored raw data or results. A new Python 3.12 virtual environment was created with system-site-packages disabled. All five external Python modules were confirmed to load from that environment, and `pip check` passed. The complete resolved package list matches `requirements.txt`.

This is a clean source/build/Python-environment check on the existing Ubuntu 24.04 / WSL system, not a fresh operating-system image or container test. Existing g++ 13.3, CMake 3.28.3, GoogleTest 1.14, ffmpeg 6.1.1, DejaVu fonts and Mesa/EGL libraries were used. No native Windows or cluster deployment is claimed.

## Results

| Check | Result |
| --- | --- |
| Fresh Debug configure/build | Passed |
| CTest | 226 passed |
| Fresh Release coculture target | Passed |
| Isolated Python suite | 257 passed, zero skipped |
| Antigen technical campaign | 24 audited one-minute cases |
| Technical antigen report | Produced with technical-verification label |
| Headless 3D preview | Valid 1920 x 1080 PNG and manifest; no scientific movie |
| Dose/persistence technical campaign | 18 audited four-minute cases |
| Dose checkpoint resume | Re-audited successfully |
| Scientific dose report on technical data | Correctly rejected before creating output |
| Source tree after checks | Clean |

Both display environment variables were removed during execution; the VTK preview and render integration tests ran off-screen. The short campaigns are pipeline checks, not the 192/144-case scientific studies and not new biological evidence. Historical outputs were neither copied nor modified.

## Documentation fixes

- Added `requirements.txt` with all 14 resolved Python packages pinned.
- Added the [Ubuntu / WSL quickstart](quickstart.md), including system packages, an isolated environment and both technical examples.
- Added the Release coculture build to the README test commands. Several Python integration tests otherwise skip when only Debug is built.
- Kept full-study and technical workflows distinct; source/design integrity guards remain enforced.

The new requirements and instructions document the environment exercised here; no model source or test implementation changed in this increment. Complete logs, per-step timings, frozen requirements, source identity and verification hashes remain local under `results/clean_checkout_20261031/`. A dependency version pin does not freeze the OS/compiler/graphics stack or replace a wheel/hash lock.
