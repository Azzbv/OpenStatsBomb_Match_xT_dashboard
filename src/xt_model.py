"""Standalone xT grid helpers.

NOTE: This module is currently not wired into the app (the live pipeline in
src/processing.py inlines its own vectorised binning). It is kept as a
reference implementation. Coordinates are assumed to already be in the SPADL
105x68 m frame, matching processing.py — NOT StatsBomb's raw 120x80.
"""
import numpy as np

PITCH_LENGTH = 105.0
PITCH_WIDTH = 68.0


def calculate_xt_added(start_val, end_val):
    """Simple difference in xT value (only meaningful for successful moves)."""
    return end_val - start_val


def get_grid_bins(x, y, x_bins=12, y_bins=8):
    """Convert SPADL (105x68 m) coordinates to grid bin indices."""
    x_bin = np.clip(int(x / (PITCH_LENGTH / x_bins)), 0, x_bins - 1)
    y_bin = np.clip(int(y / (PITCH_WIDTH / y_bins)), 0, y_bins - 1)
    return x_bin, y_bin
