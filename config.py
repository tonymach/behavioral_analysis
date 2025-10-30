"""
Centralized Configuration for Behavioral Analysis Dashboard

Single source of truth for paths, constants, and configuration parameters.
"""
from pathlib import Path

# ============================================================================
# DATA PATHS
# ============================================================================

# Main data directory containing all participant folders
DATA_PATH = Path('/Users/anthonymachula/Documents/Flight')
BASE_PATH = DATA_PATH  # Alias for backwards compatibility

# Cache directory
CACHE_PATH = Path(__file__).parent / '.cache'
CACHE_ENABLED = True

# Clinical data files (now in data/clinical/)
CLINICAL_DATA_FILE = Path('data/clinical/participant_questionnaire_data.csv')
DTI_DATA_FILE = Path('data/clinical/dti_tracula_comprehensive_wide.csv')  # Full TRACULA data with 42 tracts including CON network
CORTICAL_THICKNESS_FILE = Path('data/clinical/cortical_thickness_all_wide.csv')
FNIRS_DATA_FILE = Path('data/clinical/fnirs_dlpfc_metrics.csv')  # fNIRS dlPFC HbO2/HHb concentrations from XDF files

# ============================================================================
# EVENT TYPE MAPPING
# ============================================================================

EVENT_TYPES = {
    2: 'SessionStart',
    3: 'SessionEnd',
    4: 'ObjectMoveStart',
    5: 'ObjectMove',
    6: 'ObjectMoveEnd',
    9: 'DeviceStats',
    10: 'TaskUpdate',
    11: 'CorrectPlacement',
    12: 'IncorrectPlacement',
    13: 'ScoreChange',
    14: 'MultiplierChange',
    18: 'ButtonPress/MenuCheck'
}

# ============================================================================
# ANALYSIS PARAMETERS
# ============================================================================

# Default cache TTL (seconds)
CACHE_TTL = 3600  # 1 hour

# Session naming pattern
SESSION_PATTERN = r'I(\d+)'

# Participant naming pattern
PARTICIPANT_PATTERN = 'FAR*'

# Default subsampling for 3D visualizations (performance optimization)
VISUALIZATION_SUBSAMPLE_RATE = 10  # Show every Nth point

# Movement analysis thresholds
MOVEMENT_THRESHOLD = 0.1  # meters - minimum movement to consider
ROTATION_THRESHOLD = 5.0  # degrees - minimum rotation to consider
MIN_MOVEMENT_VELOCITY = 0.01  # m/s - minimum velocity to consider movement

# Reading time analysis
DEFAULT_READING_TIME_THRESHOLD = 0.5  # seconds

# Error analysis windows (seconds)
ERROR_DETECTION_WINDOW = 2.0  # Time window for error detection
RECOVERY_WINDOW = 5.0  # Time window for recovery analysis
MICRO_WINDOW = 0.5  # Micro-level analysis window

# Temporal analysis windows (seconds)
PRE_EVENT_WINDOW = 2.0  # Time before event
POST_EVENT_WINDOW = 3.0  # Time after event
MESO_WINDOW = 5.0  # Medium-scale window
UNCERTAINTY_WINDOW = 3.0  # Window for uncertainty detection

# ============================================================================
# DEVICE STATS SAMPLING RATES (Hz)
# ============================================================================

DEVICE_STATS_RATE = 50  # Type 9 events at ~50 Hz
OBJECT_MOVE_RATE = 65   # Type 5 events at ~65 Hz

# ============================================================================
# TASK PARAMETERS
# ============================================================================

# Maximum possible score per sequence check
MAX_SCORE_PER_CHECK = 21  # 6 tasks × max multiplier of 6 = 36 points

# Task counts
TASKS_PER_SEQUENCE = 6
SEQUENCE_LENGTH = 6  # Number of digits in sequence
NUM_STATIONS = 6  # Number of stations in the game

# Multiplier range
MIN_MULTIPLIER = 1
MAX_MULTIPLIER = 6

# ============================================================================
# VISUALIZATION DEFAULTS
# ============================================================================

# Default plot height
DEFAULT_PLOT_HEIGHT = 500

# Color schemes for common visualizations
PARTICIPANT_COLORS = [
    '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
    '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
]

# Performance classification thresholds
STRONG_LEARNER_THRESHOLD = 20  # % efficiency gain
LEARNER_THRESHOLD = 5
DECLINER_THRESHOLD = -5
SUCCESS_THRESHOLD = 0.7  # Success rate threshold for performance classification

# Phenotype classification thresholds
FREQUENT_CHECKER_THRESHOLD = 0.75  # Percentile threshold for frequent checkers
RARE_CHECKER_THRESHOLD = 0.25  # Percentile threshold for rare checkers
HIGH_PERFORMER_THRESHOLD = 0.8  # Success rate threshold for high performers
LOW_PERFORMER_THRESHOLD = 0.5  # Success rate threshold for low performers

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_event_type_name(event_type: int) -> str:
    """Get human-readable name for event type"""
    return EVENT_TYPES.get(event_type, f'Unknown({event_type})')


def validate_data_path() -> bool:
    """Check if DATA_PATH exists and is accessible"""
    return DATA_PATH.exists() and DATA_PATH.is_dir()


def get_all_participant_dirs():
    """Get all participant directories matching the pattern"""
    if not validate_data_path():
        return []
    return sorted([p for p in DATA_PATH.iterdir()
                   if p.is_dir() and p.name.startswith('FAR')])


def load_clinical_data():
    """Load clinical/questionnaire data"""
    import pandas as pd
    from pathlib import Path
    try:
        # Try local directory (behavioral_analysis folder) first
        local_path = Path(__file__).parent / CLINICAL_DATA_FILE
        if local_path.exists():
            return pd.read_csv(local_path)

        # Try DATA_PATH as fallback
        clinical_path = DATA_PATH / CLINICAL_DATA_FILE
        if clinical_path.exists():
            return pd.read_csv(clinical_path)

        return pd.DataFrame()
    except Exception as e:
        print(f"Error loading clinical data: {e}")
        return pd.DataFrame()


def load_dti_data():
    """Load DTI tract data"""
    import pandas as pd
    from pathlib import Path
    try:
        # Try local directory (behavioral_analysis folder) first
        local_path = Path(__file__).parent / DTI_DATA_FILE
        if local_path.exists():
            return pd.read_csv(local_path)

        # Try DATA_PATH as fallback
        dti_path = DATA_PATH / DTI_DATA_FILE
        if dti_path.exists():
            return pd.read_csv(dti_path)

        return pd.DataFrame()
    except Exception as e:
        print(f"Error loading DTI data: {e}")
        return pd.DataFrame()


def load_cortical_thickness_data():
    """Load cortical thickness data"""
    import pandas as pd
    from pathlib import Path
    try:
        # Try local directory (behavioral_analysis folder) first
        local_path = Path(__file__).parent / CORTICAL_THICKNESS_FILE
        if local_path.exists():
            return pd.read_csv(local_path)

        # Try DATA_PATH as fallback
        ct_path = DATA_PATH / CORTICAL_THICKNESS_FILE
        if ct_path.exists():
            return pd.read_csv(ct_path)

        return pd.DataFrame()
    except Exception as e:
        print(f"Error loading cortical thickness data: {e}")
        return pd.DataFrame()


def merge_clinical_data(behavioral_df):
    """
    Merge behavioral analysis results with clinical, DTI, and demographics data

    Args:
        behavioral_df: DataFrame with 'participant' column

    Returns:
        DataFrame with clinical, DTI, and demographics data merged
    """
    import pandas as pd

    result_df = behavioral_df.copy()

    # Load demographics data (NEW!)
    try:
        from core.participant_data_loader import ParticipantDataLoader
        demo_loader = ParticipantDataLoader()
        demo_df = demo_loader.load_demographics()

        if not demo_df.empty and 'participant' in result_df.columns:
            # Demographics uses 'participant_id', rename to match
            if 'participant_id' in demo_df.columns:
                demo_df = demo_df.rename(columns={'participant_id': 'participant'})

            result_df = result_df.merge(
                demo_df,
                on='participant',
                how='left',
                suffixes=('', '_demo')
            )
    except Exception as e:
        print(f"Warning: Could not load demographics: {e}")

    # Load clinical data
    clinical_df = load_clinical_data()
    if not clinical_df.empty and 'participant' in result_df.columns:
        # Clinical data uses 'Participant' (capital P), rename it
        if 'Participant' in clinical_df.columns:
            clinical_df = clinical_df.rename(columns={'Participant': 'participant'})

        # Merge on participant ID
        result_df = result_df.merge(
            clinical_df,
            on='participant',
            how='left',
            suffixes=('', '_clinical')
        )

    # Load DTI data
    dti_df = load_dti_data()
    if not dti_df.empty and 'participant' in result_df.columns:
        # DTI is tract-level, so we'll aggregate by participant
        # Calculate mean FA/MD changes per participant
        dti_summary = dti_df.groupby('participant_id').agg({
            'FA_change': 'mean',
            'FA_percent_change': 'mean',
            'MD_change': 'mean',
            'MD_percent_change': 'mean'
        }).reset_index()

        dti_summary.columns = [
            'participant',  # Rename to match behavioral data
            'dti_fa_change_mean',
            'dti_fa_pct_change_mean',
            'dti_md_change_mean',
            'dti_md_pct_change_mean'
        ]

        result_df = result_df.merge(
            dti_summary,
            on='participant',  # Now both use 'participant'
            how='left',
            suffixes=('', '_dti')
        )

    # Load cortical thickness data
    ct_df = load_cortical_thickness_data()
    if not ct_df.empty and 'participant' in result_df.columns:
        # Cortical thickness is region-level, aggregate by participant
        ct_summary = ct_df.groupby('participant_id').agg({
            'thickness_change_mm': 'mean',
            'thickness_percent_change': 'mean'
        }).reset_index()

        ct_summary.columns = [
            'participant',  # Rename to match behavioral data
            'cortical_thickness_change_mm_mean',
            'cortical_thickness_pct_change_mean'
        ]

        result_df = result_df.merge(
            ct_summary,
            on='participant',  # Now both use 'participant'
            how='left',
            suffixes=('', '_ct')
        )

    return result_df
