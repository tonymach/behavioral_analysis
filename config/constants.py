"""
Global constants and configuration settings for behavioral analysis.
"""

from pathlib import Path

# Data paths
BASE_PATH = Path("/Users/anthonymachula/Documents/Flight")
OUTPUT_PATH = BASE_PATH / "behavioral_analysis" / "output"
CACHE_PATH = BASE_PATH / "behavioral_analysis" / "cache"

# Ensure directories exist
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)
CACHE_PATH.mkdir(parents=True, exist_ok=True)

# Sampling and timing constants
DEFAULT_SAMPLE_RATE = 60.0  # Hz
MICRO_SCALE = (0.01, 1.0)   # 10ms - 1s
MESO_SCALE = (1.0, 60.0)     # 1s - 60s
MACRO_SCALE = (60.0, 600.0)  # 1min - 10min

# Task-specific constants
NUM_STATIONS = 6  # Number of stations in the task
SEQUENCE_LENGTH = 6  # Length of digit sequence
MENU_BUTTON_CODE = 18  # EventType code for menu button press

# Analysis windows (in seconds)
PRE_EVENT_WINDOW = 2.0
POST_EVENT_WINDOW = 5.0
UNCERTAINTY_WINDOW = 3.0
ERROR_RECOVERY_WINDOW = 3.0

# Thresholds
MIN_MOVEMENT_VELOCITY = 0.02  # m/s - below this is considered stationary
CONFIDENCE_THRESHOLD = 0.7    # For classification confidence
TREMOR_FREQUENCY_RANGE = (4, 12)  # Hz - typical tremor frequency band

# Performance thresholds
HIGH_PERFORMER_THRESHOLD = 0.80  # Success rate
LOW_PERFORMER_THRESHOLD = 0.50   # Success rate
FREQUENT_CHECKER_THRESHOLD = 0.75  # Percentile for menu checking
RARE_CHECKER_THRESHOLD = 0.25     # Percentile for menu checking

# Visualization settings
PLOT_DPI = 150
FIGURE_SIZE_DEFAULT = (12, 8)
COLOR_PALETTE = 'husl'

# Cache settings
CACHE_ENABLED = True
CACHE_EXPIRY_HOURS = 24