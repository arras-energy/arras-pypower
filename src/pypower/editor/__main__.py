"""Run Arras PyPower: `python -m pypower.editor serve|convert|check ...` (see `pypower.editor`)"""

import sys

from pypower.editor.cli import main

sys.exit(main())
