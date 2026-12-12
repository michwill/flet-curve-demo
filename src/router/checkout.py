"""From a checkout, the router runs out of its submodule.

uv builds the desktop's two compiled halves from `vendor/electric-router`
(the `desktop` group in pyproject.toml), so the Python that drives them and
the caches it warms from must come from the same commit.  Then a submodule
bump moves all three together, and a clone runs with no build step.

`tools/build_router.py` leaves a copy of the package and the caches under
`src/` for the browser bundle.  The copy goes stale at the next bump, and it
would win the import, because `src/` leads `sys.path` -- the old Python
beside new extensions, which is how a quote dies on a missing attribute.

A bundle has no `vendor/`, so there `SUBMODULE` is None and the copies in it
are what runs.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SUBMODULE = Path(__file__).resolve().parents[2] / "vendor" / "electric-router"

#: The router's own checkout, when this is a checkout that has it.
SUBMODULE: Path | None = _SUBMODULE if (_SUBMODULE / "src" / "erouter").is_dir() else None


def import_from_submodule() -> None:
    """Make `import erouter` find the submodule before `src/erouter`.

    Call it before anything imports `erouter`: a module already imported
    stays wherever it was found.
    """
    if SUBMODULE is None:
        return
    source = str(SUBMODULE / "src")
    if source in sys.path:
        sys.path.remove(source)
    sys.path.insert(0, source)
