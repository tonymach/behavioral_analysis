"""
Visualization Constants for Behavioral Analysis

Centralized constants for consistent styling across all figures.
All visualization scripts should import from this module to ensure consistency.
"""

# Participant Color Mapping (ColorBrewer Set1 - High Contrast, Colorblind-Friendly)
# These colors are maximally distinct and work in grayscale printing
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Bright red
    'FAR2': '#377EB8',  # Bright blue
    'FAR3': '#4DAF4A',  # Bright green
    'FAR4': '#984EA3',  # Purple
    'FAR6': '#FF7F00',  # Orange
    'FAR7': '#FFFF33',  # Yellow
    'FAR8': '#A65628',  # Brown
}

# Matplotlib rcParams for Nature Journal Style
NATURE_STYLE = {
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 7,
    'axes.linewidth': 0.5,
    'xtick.major.width': 0.5,
    'ytick.major.width': 0.5,
    'text.usetex': False
}

# Matplotlib rcParams for LaTeX/Academic Style (Tables)
ACADEMIC_STYLE = {
    'font.family': 'serif',
    'font.serif': ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif'],
    'font.size': 9,
    'text.usetex': False
}

# Figure Export Settings
FIGURE_DPI = 300  # Print quality
FIGURE_FORMAT = 'png'
FIGURE_FACECOLOR = 'white'
FIGURE_EDGECOLOR = 'none'
FIGURE_BBOX = 'tight'

# Statistical Significance Markers
SIG_MARKERS = {
    'p<0.001': '***',
    'p<0.01': '**',
    'p<0.05': '*',
    'ns': 'ns'
}

# Group Mean Styling
GROUP_MEAN_COLOR = 'black'
GROUP_MEAN_LINEWIDTH = 2.5
GROUP_MEAN_MARKER = 's'
GROUP_MEAN_MARKERSIZE = 5
GROUP_MEAN_ALPHA = 0.2  # For SEM shading

# Individual Trajectory Styling
INDIVIDUAL_LINEWIDTH = 1.5
INDIVIDUAL_MARKERSIZE = 4
INDIVIDUAL_ALPHA = 0.7

# Grid and Axis Styling
GRID_ALPHA = 0.2
GRID_LINEWIDTH = 0.5
SPINE_LINEWIDTH = 0.5


def get_participant_color(participant_id: str, default: str = '#999999') -> str:
    """
    Get consistent color for a participant ID

    Args:
        participant_id: Participant identifier (e.g., 'FAR1', 'FAR2')
        default: Default color if participant not in mapping

    Returns:
        Hex color code string
    """
    return PARTICIPANT_COLORS.get(participant_id, default)


def apply_nature_style():
    """Apply Nature journal style to matplotlib"""
    from matplotlib import rcParams
    for key, value in NATURE_STYLE.items():
        rcParams[key] = value


def apply_academic_style():
    """Apply academic/LaTeX style to matplotlib"""
    from matplotlib import rcParams
    for key, value in ACADEMIC_STYLE.items():
        rcParams[key] = value


def format_p_value(p_value: float) -> str:
    """
    Format p-value with appropriate significance markers

    Args:
        p_value: P-value from statistical test

    Returns:
        Formatted string with significance markers
    """
    if p_value < 0.001:
        return f"{p_value:.4f}***"
    elif p_value < 0.01:
        return f"{p_value:.3f}**"
    elif p_value < 0.05:
        return f"{p_value:.3f}*"
    else:
        return f"{p_value:.3f}"


def get_significance_marker(p_value: float) -> str:
    """
    Get significance marker for p-value

    Args:
        p_value: P-value from statistical test

    Returns:
        Significance marker string (***/**/*/ ns)
    """
    if p_value < 0.001:
        return '***'
    elif p_value < 0.01:
        return '**'
    elif p_value < 0.05:
        return '*'
    else:
        return 'ns'
