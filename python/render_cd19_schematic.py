"""Compatibility entry point; implementation lives in visualization.render_cd19_schematic."""
from importlib import import_module
import sys

if __name__ == "__main__":
    import_module("visualization.render_cd19_schematic").main()
else:
    # Alias the module itself: imports and monkeypatches share one implementation.
    sys.modules[__name__] = import_module("visualization.render_cd19_schematic")
