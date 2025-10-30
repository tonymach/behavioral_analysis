"""
Generate publication-ready pre/post intervention statistics table

Creates LaTeX-style table with:
- Outcome measure
- n (sample size)
- Pre median (IQR)
- Post median (IQR)
- % change
- p-value (one-tailed Wilcoxon signed-rank test)
- Effect size r = Z/√N

Output: PNG table at 300 DPI for manuscript insertion
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from scipy import stats
from pathlib import Path
import sys

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Set LaTeX-style defaults
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif']
rcParams['font.size'] = 9
rcParams['text.usetex'] = False

# File paths
CLINICAL_CSV = PROJECT_ROOT / 'data' / 'clinical' / 'participant_questionnaire_data.csv'
OUTPUT_PNG = PROJECT_ROOT / 'outputs' / 'statistics' / 'pre_post_intervention_stats_table.png'
OUTPUT_CSV = PROJECT_ROOT / 'outputs' / 'statistics' / 'pre_post_intervention_stats.csv'


def calculate_statistics(pre_values, post_values, measure_name, higher_is_better=True, participant_ids=None, sessions_completed=None):
    """
    Calculate pre/post statistics including Wilcoxon test and effect size

    Args:
        pre_values: array of pre-intervention scores
        post_values: array of post-intervention scores
        measure_name: name of the measure
        higher_is_better: True if improvement means higher scores, False if lower is better
        participant_ids: array of participant IDs corresponding to values
        sessions_completed: dict mapping participant ID to sessions completed

    Returns:
        dict with all statistics
    """
    # Remove NaN pairs
    valid_mask = ~(np.isnan(pre_values) | np.isnan(post_values))
    pre_clean = pre_values[valid_mask]
    post_clean = post_values[valid_mask]

    # Track valid participants for session counting
    valid_participants = []
    if participant_ids is not None and sessions_completed is not None:
        valid_participants = participant_ids[valid_mask]

    n = len(pre_clean)

    # Get session info for valid participants
    session_info = None
    if len(valid_participants) > 0 and sessions_completed is not None:
        valid_sessions = [sessions_completed[p] for p in valid_participants]
        unique_sessions = set(valid_sessions)
        if len(unique_sessions) == 1:
            session_info = str(list(unique_sessions)[0])
        else:
            session_info = f"{min(unique_sessions)}-{max(unique_sessions)}"

    if n == 0:
        return {
            'measure': measure_name,
            'n': 0,
            'pre_median': np.nan,
            'pre_q25': np.nan,
            'pre_q75': np.nan,
            'post_median': np.nan,
            'post_q25': np.nan,
            'post_q75': np.nan,
            'pct_change': np.nan,
            'p_value': np.nan,
            'effect_size_r': np.nan,
            'sessions_completed': session_info
        }

    # Calculate descriptive statistics (medians and IQR)
    pre_median = np.median(pre_clean)
    pre_q25 = np.percentile(pre_clean, 25)
    pre_q75 = np.percentile(pre_clean, 75)

    post_median = np.median(post_clean)
    post_q25 = np.percentile(post_clean, 25)
    post_q75 = np.percentile(post_clean, 75)

    # Calculate percent change based on medians
    if pre_median != 0:
        pct_change = ((post_median - pre_median) / pre_median) * 100
    else:
        pct_change = np.nan

    # Wilcoxon signed-rank test (one-tailed)
    # For measures where higher is better: alternative='greater'
    # For measures where lower is better: alternative='less'
    if higher_is_better:
        alternative = 'greater'
    else:
        alternative = 'less'

    try:
        if n >= 3:  # Need at least 3 pairs for Wilcoxon
            # FIX: Swap argument order - test if post differs from pre in expected direction
            stat_result = stats.wilcoxon(post_clean, pre_clean, alternative=alternative, method='approx')
            p_value = stat_result.pvalue

            # Get z-score - try zstatistic first, then compute from statistic
            if hasattr(stat_result, 'zstatistic'):
                z_score = stat_result.zstatistic
            else:
                # Manual z-score calculation from Wilcoxon statistic
                # For normal approximation: z = (T - mu) / sigma
                # where T is the test statistic, mu = n(n+1)/4, sigma = sqrt(n(n+1)(2n+1)/24)
                T = stat_result.statistic
                mu = n * (n + 1) / 4
                sigma = np.sqrt(n * (n + 1) * (2 * n + 1) / 24)
                z_score = (T - mu) / sigma if sigma > 0 else np.nan

            # Effect size r = |Z| / sqrt(N)
            if not np.isnan(z_score):
                effect_size_r = abs(z_score) / np.sqrt(n)
            else:
                effect_size_r = np.nan
        else:
            p_value = np.nan
            effect_size_r = np.nan
    except Exception as e:
        print(f"Warning: Wilcoxon test failed for {measure_name}: {e}")
        p_value = np.nan
        effect_size_r = np.nan

    return {
        'measure': measure_name,
        'n': n,
        'pre_median': pre_median,
        'pre_q25': pre_q25,
        'pre_q75': pre_q75,
        'post_median': post_median,
        'post_q25': post_q25,
        'post_q75': post_q75,
        'pct_change': pct_change,
        'p_value': p_value,
        'effect_size_r': effect_size_r,
        'sessions_completed': session_info
    }


def generate_statistics_table():
    """Generate pre/post intervention statistics table"""

    # Load clinical data
    df = pd.read_csv(CLINICAL_CSV)

    # Pivot to get pre/post pairs
    pre_df = df[df['Session'] == 'PRE'].set_index('Participant')
    post_df = df[df['Session'] == 'POST'].set_index('Participant')

    # Track sessions completed per participant
    # FAR5 has only 2 sessions (but no data), others have full intervention
    sessions_completed = {}
    for participant in pre_df.index:
        if participant == 'FAR5':
            sessions_completed[participant] = 2
        else:
            sessions_completed[participant] = 10  # Full intervention

    # Get all participant IDs
    all_participants = pre_df.index.values

    # Define measures and their properties
    # Format: (column_name, display_name, higher_is_better)
    measures = [
        ('SCAT6_score', 'SCAT6 Total Score', True),
        ('DHI', 'Dizziness Handicap Inventory', False),
        ('PSQI', 'Pittsburgh Sleep Quality Index', False),
        ('PSS', 'Perceived Stress Scale', False),
        ('STAI', 'State-Trait Anxiety Inventory', False),
        ('RPQ3', 'Rivermead Post-Concussion (3-item)', False),
        ('RPQ13', 'Rivermead Post-Concussion (13-item)', False),
        ('Physical_functioning', 'SF-36: Physical Functioning', True),
        ('Role_limitations_physical', 'SF-36: Role Limitations (Physical)', True),
        ('Role_limitations_emotional', 'SF-36: Role Limitations (Emotional)', True),
        ('Energy_fatigue', 'SF-36: Energy/Fatigue', True),
        ('Emotional_wellbeing', 'SF-36: Emotional Well-being', True),
        ('Social_functioning', 'SF-36: Social Functioning', True),
        ('Pain', 'SF-36: Pain', True),
        ('General_health', 'SF-36: General Health', True),
        ('BRIEF_A', 'BRIEF-A Executive Function', False),
    ]

    # Calculate statistics for each measure
    results = []
    for col_name, display_name, higher_is_better in measures:
        if col_name in pre_df.columns and col_name in post_df.columns:
            pre_vals = pre_df[col_name].values
            post_vals = post_df[col_name].values

            stats_dict = calculate_statistics(
                pre_vals, post_vals, display_name, higher_is_better,
                participant_ids=all_participants,
                sessions_completed=sessions_completed
            )
            results.append(stats_dict)

    # Create DataFrame
    results_df = pd.DataFrame(results)

    # Add MCID values to dataframe
    mcid_values = {
        'SCAT6 Total Score': 5.0,
        'Dizziness Handicap Inventory': 18.0,
        'Pittsburgh Sleep Quality Index': 3.0,
        'Perceived Stress Scale': 2.5,
        'State-Trait Anxiety Inventory': 10.0,
        'Rivermead Post-Concussion (3-item)': None,
        'Rivermead Post-Concussion (13-item)': None,
        'SF-36: Physical Functioning': 7.0,
        'SF-36: Role Limitations (Physical)': 5.0,
        'SF-36: Role Limitations (Emotional)': 5.0,
        'SF-36: Energy/Fatigue': 6.5,
        'SF-36: Emotional Well-being': 4.0,
        'SF-36: Social Functioning': 5.0,
        'SF-36: Pain': 10.0,
        'SF-36: General Health': 5.0,
        'BRIEF-A Executive Function': None,
    }

    # Add median change and MCID columns
    results_df['median_change'] = results_df['post_median'] - results_df['pre_median']
    results_df['mcid'] = results_df['measure'].map(mcid_values)
    results_df['exceeds_mcid'] = results_df.apply(
        lambda row: abs(row['median_change']) >= row['mcid'] if pd.notna(row['mcid']) else None,
        axis=1
    )

    # Save CSV
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(OUTPUT_CSV, index=False)
    print(f"✅ Saved statistics CSV: {OUTPUT_CSV}")

    # Create publication-ready table
    create_publication_table(results_df)

    return results_df


def create_publication_table(df):
    """Create formatted publication table as PNG"""

    # MCID values from literature (PPCS populations where available)
    mcid_values = {
        'SCAT6 Total Score': 5.0,  # Validated MCID for SCAT6
        'Dizziness Handicap Inventory': 18.0,  # PPCS population
        'Pittsburgh Sleep Quality Index': 3.0,  # General population (no PPCS-specific)
        'Perceived Stress Scale': 2.5,  # General population (no PPCS-specific)
        'State-Trait Anxiety Inventory': 10.0,  # Applicable across populations including PPCS
        'Rivermead Post-Concussion (3-item)': None,  # No established MCID
        'Rivermead Post-Concussion (13-item)': None,  # No established MCID (use cutoff ≥12 for screening)
        'SF-36: Physical Functioning': 7.0,  # General population
        'SF-36: Role Limitations (Physical)': 5.0,  # General population estimate
        'SF-36: Role Limitations (Emotional)': 5.0,  # General population estimate
        'SF-36: Energy/Fatigue': 6.5,  # Mean of literature range 3-12
        'SF-36: Emotional Well-being': 4.0,  # Mean of literature range 3-5
        'SF-36: Social Functioning': 5.0,  # General population estimate
        'SF-36: Pain': 10.0,  # Mean of literature range 3-29
        'SF-36: General Health': 5.0,  # General population estimate
        'BRIEF-A Executive Function': None,  # No MCID established
    }

    # Prepare table data
    table_data = []
    headers = ['Outcome Measure', 'n', 'Pre\nMedian (IQR)', 'Post\nMedian (IQR)', 'Median\nChange', 'MCID', 'p-value', 'Effect Size\n(r)']

    for _, row in df.iterrows():
        if row['n'] == 0:
            continue

        # Format strings
        n_str = str(int(row['n']))

        # Format median (IQR)
        pre_iqr = row['pre_q75'] - row['pre_q25']
        post_iqr = row['post_q75'] - row['post_q25']
        pre_str = f"{row['pre_median']:.1f} ({pre_iqr:.1f})"
        post_str = f"{row['post_median']:.1f} ({post_iqr:.1f})"

        # Median change (absolute, not percent)
        median_change = row['post_median'] - row['pre_median']
        change_str = f"{median_change:+.1f}"

        # MCID
        mcid = mcid_values.get(row['measure'])
        if mcid is not None:
            mcid_str = f"{mcid:.1f}"
            # Add asterisk if change exceeds MCID
            if abs(median_change) >= mcid:
                mcid_str += "*"
        else:
            mcid_str = '—'

        # P-value with significance stars
        if not np.isnan(row['p_value']):
            p_val = row['p_value']
            if p_val < 0.001:
                p_str = f"{p_val:.4f}***"
            elif p_val < 0.01:
                p_str = f"{p_val:.3f}**"
            elif p_val < 0.05:
                p_str = f"{p_val:.3f}*"
            else:
                p_str = f"{p_val:.3f}"
        else:
            p_str = '—'

        # Effect size r
        if not np.isnan(row['effect_size_r']):
            es_str = f"{row['effect_size_r']:.3f}"
        else:
            es_str = '—'

        table_data.append([
            row['measure'],
            n_str,
            pre_str,
            post_str,
            change_str,
            mcid_str,
            p_str,
            es_str
        ])

    # Create figure
    fig, ax = plt.subplots(figsize=(14, 10))
    ax.axis('tight')
    ax.axis('off')

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='left', loc='center',
                    colWidths=[0.24, 0.05, 0.12, 0.12, 0.08, 0.07, 0.09, 0.08])

    # Center align numeric columns
    for i, cell in table.get_celld().items():
        if i[1] > 0:  # All columns except first
            cell.set_text_props(ha='center')

    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 2.0)

    # LaTeX booktabs styling
    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', color='black', fontsize=9)
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''

    # Title
    plt.text(0.5, 0.98, 'Table 2',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.96, 'Pre-Post Intervention Clinical Outcomes',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = (
        r'Note. Statistical analysis of clinical outcome measures before and after VR intervention. '
        'IQR = interquartile range; Median Change = Post Median − Pre Median (absolute change). '
        'MCID = Minimal Clinically Important Difference from literature (PPCS populations where available, otherwise general population). '
        'MCID values followed by * indicate observed change exceeds MCID threshold. '
        'p-values from one-tailed Wilcoxon signed-rank test. '
        'Effect size r = |Z| / √N (small: 0.1, medium: 0.3, large: 0.5). '
        '*p < .05, **p < .01, ***p < .001. '
        'SCAT6 = Sport Concussion Assessment Tool 6 (0–60, higher is better); '
        'DHI = Dizziness Handicap Inventory (0–100, lower is better); '
        'PSQI = Pittsburgh Sleep Quality Index (0–21, lower is better); '
        'PSS = Perceived Stress Scale (0–40, lower is better); '
        'STAI = State-Trait Anxiety Inventory (20–80, lower is better); '
        'RPQ = Rivermead Post-Concussion Questionnaire (lower is better, no MCID established but ≥12 suggests clinical symptoms); '
        'SF-36 = Short Form Health Survey (0–100, higher is better); '
        'BRIEF-A = Behavior Rating Inventory of Executive Function–Adult (higher scores indicate greater impairment, no MCID established).'
    )

    plt.figtext(0.05, 0.01, footnote, ha='left', fontsize=7,
               wrap=True, style='italic', family='serif')

    plt.tight_layout()
    plt.subplots_adjust(top=0.94, bottom=0.12)

    # Save
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')

    print(f"✅ Generated publication table: {OUTPUT_PNG}")


def print_summary(df):
    """Print summary of significant findings"""
    print("\n" + "="*80)
    print("SUMMARY OF SIGNIFICANT FINDINGS (p < .05)")
    print("="*80)

    sig_results = df[df['p_value'] < 0.05].copy()

    if len(sig_results) == 0:
        print("No statistically significant changes found.")
    else:
        print(f"\nFound {len(sig_results)} significant changes:\n")
        for _, row in sig_results.iterrows():
            pre_iqr = row['pre_q75'] - row['pre_q25']
            post_iqr = row['post_q75'] - row['post_q25']
            print(f"{row['measure']}")
            print(f"  Pre:  {row['pre_median']:.1f} (IQR: {pre_iqr:.1f})")
            print(f"  Post: {row['post_median']:.1f} (IQR: {post_iqr:.1f})")
            print(f"  Change: {row['pct_change']:+.1f}%")
            print(f"  p = {row['p_value']:.4f}, r = {row['effect_size_r']:.3f}")
            print()


if __name__ == '__main__':
    print("="*80)
    print("Pre/Post Intervention Statistical Analysis")
    print("="*80)

    results_df = generate_statistics_table()
    print_summary(results_df)

    print("\n" + "="*80)
    print("Analysis complete!")
    print("="*80)
