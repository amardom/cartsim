"""Compatibility entry point; implementation lives in visualization.render_antigen_patch."""
from importlib import import_module
import sys

if __name__ == "__main__":
    import_module("visualization.render_antigen_patch").main()
else:
    # Alias the module itself: imports and monkeypatches share one implementation.
    sys.modules[__name__] = import_module("visualization.render_antigen_patch")
