# Missing-dependency interoperability fixture

This fixture is the concrete A06 → B06 E2 sample for one missing dependency.

## Oracle

- Target: `main.o`
- Actual dependency: `config.h`, read through `#include "config.h"` in `main.c:2`
- Declared rule: `main.o: main.c` in `Makefile:10`
- Expected finding: `MISSING`, because `config.h` is read when creating `main.o` but is absent from its declared prerequisites.

## Reproduction

Run on Linux with GNU Make and a C compiler:

```sh
sh verify.sh
```

The script works in a temporary copy and demonstrates:

1. A clean build with `VALUE=1` prints `1`.
2. After only `config.h` changes to `VALUE=2`, incremental `make` still prints stale value `1`.
3. A clean build from the same modified source prints `2`.

The initial report uses `INSTRUCTOR_ORACLE` provenance because BuildChecker has not yet been implemented. It must not be presented as an automatically detected result.
