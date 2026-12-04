"""Compatibility entry point; implementation lives in visualization.plot_attack_clearance."""
from importlib import import_module
import sys

if __name__ == "__main__":
    import_module("visualization.plot_attack_clearance").main()
else:
    # Alias the module itself: imports and monkeypatches share one implementation.
    sys.modules[__name__] = import_module("visualization.plot_attack_clearance")
