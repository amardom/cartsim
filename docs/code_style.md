# Code style

C++ formatting follows the root `.clang-format`, verified with clang-format 18.1.8. It uses four-space indentation, a 100-column target and at most one consecutive empty line. Nonempty function and control-flow bodies use expanded formatting. Include order and string literals are preserved. Long string literals can exceed the column target.

Run from the repository root on the files being changed:

```sh
clang-format -i src/spatial_regrowth.cpp include/cartffront/spatial_regrowth.hpp
clang-format --dry-run --Werror src/spatial_regrowth.cpp include/cartffront/spatial_regrowth.hpp
```

Review formatting changes separately from equations, random-number consumption, event ordering and output schemas. Run the verification appropriate to the affected model or interface.

Campaign manifests record source hashes. Historical studies require their original source revision and retained evidence. New campaigns use fresh output directories and record their current source identity.
