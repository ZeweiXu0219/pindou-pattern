#!/usr/bin/env python3
"""Portable Python launcher for pindou_generate.py.

Once this interpreter has started, the launcher removes PYTHONPATH/PYTHONHOME
from the child environment. Use pindou_run.sh or pindou_run.cmd when those
variables must be cleared before Python starts. All CLI arguments and the child
process exit code are passed through unchanged.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


def main() -> int:
    script = Path(__file__).resolve().with_name("pindou_generate.py")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    command = [sys.executable, str(script), *sys.argv[1:]]
    return subprocess.call(command, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
