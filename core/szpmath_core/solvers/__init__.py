"""Importing this package registers every solver.

Solvers are found from the folders (`solvers/<module>/<page>.py`), so adding a page
never edits this file. Works the same from source and from the bytecode archive.
"""

import importlib
import pkgutil

for _module in pkgutil.walk_packages(__path__, prefix=f"{__name__}."):
    importlib.import_module(_module.name)
