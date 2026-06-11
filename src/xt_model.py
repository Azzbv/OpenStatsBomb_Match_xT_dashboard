import numpy as np

def calculate_xt_added(start_val, end_val):
    """Simple difference in xT value."""
    return end_val - start_val

def get_grid_bins(x, y, x_bins=12, y_bins=8):
    """Convert coordinates to grid bins."""
    x_bin = np.clip(int(x / (120 / x_bins)), 0, x_bins - 1)
    y_bin = np.clip(int(y / (80 / y_bins)), 0, y_bins - 1)
    return x_bin, y_bin
