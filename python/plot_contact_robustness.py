"""Compatibility entry point; implementation lives in visualization.plot_contact_robustness."""
from importlib import import_module
import sys

if __name__ == "__main__":
    import_module("visualization.plot_contact_robustness").main()
else:
    # Alias the module itself: imports and monkeypatches share one implementation.
    sys.modules[__name__] = import_module("visualization.plot_contact_robustness")
