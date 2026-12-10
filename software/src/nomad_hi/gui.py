"""Optional desktop application entry point."""
from __future__ import annotations

import sys


def main():
    try:
        import PySide6  # noqa: F401
        import pyqtgraph  # noqa: F401
    except ImportError as exc:
        print(
            "The NOMAD desktop interface requires the optional GUI dependencies. "
            "From the software directory, install them with: python -m pip install -e '.[gui]'",
            file=sys.stderr,
        )
        raise SystemExit(2) from exc
    from .desktop import launch

    return launch()


if __name__ == "__main__":
    main()
