"""Compatibility import for visualization.progressive_video."""
from importlib import import_module
import sys

sys.modules[__name__] = import_module("visualization.progressive_video")
