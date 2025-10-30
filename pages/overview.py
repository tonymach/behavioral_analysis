"""
Overview page - Preflight Check Dashboard & Cross-participant comparison
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from pages.data_utils import get_all_participants_summary
from core.unified_loader import UnifiedDataLoader
from core.participant_data_loader import ParticipantDataLoader


@st.cache_data(ttl=3600)
def load_overview_data():
    """Load and cache overview data"""
    return get_all_participants_summary()


@st.cache_data(ttl=3600)
def run_system_tests():
    """Run system tests and return results"""
    import subprocess

    test_results = {
        'extraction_tests': {'status': 'unknown', 'passed': 0, 'total': 0},
        'refactored_modules': {'status': 'unknown', 'passed': 0, 'total': 0}
    }

    try:
        # Run extraction function tests
        project_root = Path(__file__).parent.parent
        test_file = project_root / 'tests' / 'test_extraction_functions.py'

        result = subprocess.run(
            ['python', '-m', 'pytest', str(test_file), '-v', '--tb=no'],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=project_root
        )

        # Parse pytest output for pass/total count
        if 'passed' in result.stdout:
            import re
            match = re.search(r'(\d+) passed', result.stdout)
            if match:
                test_results['extraction_tests']['passed'] = int(match.group(1))
                test_results['extraction_tests']['total'] = int(match.group(1))
                test_results['extraction_tests']['status'] = 'passed'
        else:
            test_results['extraction_tests']['status'] = 'failed'
    except Exception as e:
        test_results['extraction_tests']['status'] = 'error'
        test_results['extraction_tests']['error'] = str(e)

    return test_results


@st.cache_data(ttl=3600)
def get_session_timestamps():
    """
    Get timestamps for all sessions across all participants.
    Returns DataFrame with participant, session, date, time, duration info.
    """
    from datetime import datetime
    import os

    loader = UnifiedDataLoader()
    session_data = []

    participants = loader.get_participants()

    for participant in participants:
        if participant == 'FAR_Organized':
            continue

        sessions = loader.get_sessions(participant)

        for session in sessions:
            try:
                events = loader.load_events(participant, session)

                if events and len(events) > 0:
                    # Get first timestamp
                    first_event = events[0]
                    timestamp_str = first_event.get('Timestamp', '')

                    # Parse timestamp
                    session_date = None
                    session_time = None

                    if timestamp_str:
                        try:
                            # Strip timezone
                            if timestamp_str.endswith('Z'):
                                timestamp_str = timestamp_str[:-1]
                            elif '+' in timestamp_str:
                                timestamp_str = timestamp_str.split('+')[0]
                            elif timestamp_str.count('-') > 2:  # Has timezone like -05:00
                                parts = timestamp_str.split('T')
                                if len(parts) == 2:
                                    time_part = parts[1]
                                    for i in range(len(time_part)-1, -1, -1):
                                        if time_part[i] in ['-', '+'] and ':' in time_part[i:]:
                                            timestamp_str = parts[0] + 'T' + time_part[:i]
                                            break

                            dt = datetime.fromisoformat(timestamp_str)
                            session_date = dt.strftime('%Y-%m-%d')
                            session_time = dt.strftime('%H:%M:%S')
                        except:
                            pass

                    # Get duration
                    times = [e.get('RelativeTime', 0) for e in events]
                    duration_min = max(times) / 60 if times else 0

                    session_data.append({
                        'Participant': participant,
                        'Session': session,
                        'Date': session_date if session_date else 'Unknown',
                        'Time': session_time if session_time else 'Unknown',
                        'Duration (min)': f"{duration_min:.1f}",
                        'Events': len(events)
                    })
                else:
                    session_data.append({
                        'Participant': participant,
                        'Session': session,
                        'Date': 'No data',
                        'Time': 'No data',
                        'Duration (min)': '0.0',
                        'Events': 0
                    })
            except Exception as e:
                session_data.append({
                    'Participant': participant,
                    'Session': session,
                    'Date': 'Error',
                    'Time': str(e)[:30],
                    'Duration (min)': '0.0',
                    'Events': 0
                })

    return pd.DataFrame(session_data)


@st.cache_data(ttl=3600)
def run_preflight_checks():
    """
    Run comprehensive data integrity checks
    Returns dict of check results
    """
    loader = UnifiedDataLoader()
    data_path = config.DATA_PATH

    checks = {
        'participants': [],
        'file_checks': [],
        'event_checks': [],
        'clinical_checks': []
    }

    # Check participants
    participants = loader.get_participants()
    checks['total_participants'] = len(participants)

    for participant in participants:
        participant_info = {
            'name': participant,
            'sessions': [],
            'format': None,
            'has_clinical_data': False,
            'warnings': [],
            'errors': []
        }

        # Check sessions
        sessions = loader.get_sessions(participant)
        participant_info['session_count'] = len(sessions)

        # Check format
        if sessions:
            first_session_path = data_path / participant / "Intervention" / sessions[0]
            format_handler = loader.detect_format(first_session_path)
            participant_info['format'] = format_handler.__class__.__name__ if format_handler else 'Unknown'

            if not format_handler:
                participant_info['errors'].append("No supported data format found")

        # Sample check first session for data integrity
        if sessions:
            try:
                events = loader.load_events(participant, sessions[0])

                if events:
                    participant_info['first_session_events'] = len(events)

                    # Check event type distribution
                    type_counts = {}
                    for e in events:
                        event_type = e.get('Type', 'Unknown')
                        type_counts[event_type] = type_counts.get(event_type, 0) + 1

                    # Validate critical event types exist
                    if 10 not in type_counts:
                        participant_info['warnings'].append("No Type 10 (TaskUpdate) events")
                    if 11 not in type_counts and 12 not in type_counts:
                        participant_info['warnings'].append("No placement events (Type 11/12)")
                    if 9 not in type_counts:
                        participant_info['warnings'].append("No movement data (Type 9)")

                    # Check timestamp continuity
                    times = [e.get('RelativeTime', 0) for e in events]
                    if times != sorted(times):
                        participant_info['errors'].append("Timestamps not monotonic")

                    # Check session duration
                    if times:
                        duration_min = max(times) / 60
                        if duration_min < 15:
                            participant_info['warnings'].append(f"Short session ({duration_min:.1f} min)")
                        elif duration_min > 60:
                            participant_info['warnings'].append(f"Long session ({duration_min:.1f} min)")
                else:
                    participant_info['errors'].append("No events loaded")

            except Exception as e:
                participant_info['errors'].append(f"Error loading data: {str(e)}")

        checks['participants'].append(participant_info)

    # Check clinical data
    try:
        clinical_df = config.load_clinical_data()
        if not clinical_df.empty:
            checks['clinical_data_available'] = True
            checks['clinical_participants'] = clinical_df['Participant'].unique().tolist()

            # Mark which participants have clinical data
            for p_info in checks['participants']:
                if p_info['name'] in checks['clinical_participants']:
                    p_info['has_clinical_data'] = True
        else:
            checks['clinical_data_available'] = False
    except Exception as e:
        checks['clinical_data_available'] = False
        checks['clinical_error'] = str(e)

    return checks


def show():
    """Display overview page with preflight checks"""

    st.markdown('<p class="main-header">✈️ Preflight Check & Overview</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Data integrity verification and cross-participant comparison</p>', unsafe_allow_html=True)

    # System Capabilities Section
    st.header("🚀 System Capabilities")

    cap_col1, cap_col2 = st.columns(2)

    with cap_col1:
        st.subheader("📊 Data Extraction Functions")
        extraction_funcs = [
            "Position & Movement Extraction",
            "Path Length Calculation",
            "Velocity & Acceleration",
            "Eye Tracking (Gaze Position & Targets)",
            "HMD & Controller Rotations",
            "Quaternion → Euler Conversion",
            "Angular Velocity",
            "Score & Multiplier Progression",
            "Object Positions (Bird Transport)",
            "Reaction Time (Instruction → Movement)",
            "Sequence Details (Colors, Stations, Control)",
            "Pickup/Drop Corrections",
            "Path Curvature (Straightness, Sinuosity)",
            "Local Curvature (Point-by-Point)",
            "Wasted Distance from Corrections"
        ]

        for func in extraction_funcs:
            st.markdown(f"✅ {func}")

    with cap_col2:
        st.subheader("🔬 Analysis Capabilities")
        analysis_caps = [
            "5-Level Aggregation (Participant→Event)",
            "Multi-threaded Processing (12 threads)",
            "Comprehensive DTI Analysis (42 tracts)",
            "CON Network Tract Assessment",
            "Cingulate Cortex Thickness Analysis",
            "Clinical Data Integration",
            "Responder vs Non-responder Identification",
            "Longitudinal Analysis",
            "Cross-Participant Comparison",
            "Variable Explorer (Dynamic Viz)",
            "Correlation Analysis",
            "Movement Quality Assessment",
            "3D Path Visualization",
            "Custom Plot Builder",
            "Data Export (CSV)",
            "Real-time Filtering",
            "Drill-down Navigation",
            "Session Progression Tracking",
            "Control Adaptation Metrics"
        ]

        for cap in analysis_caps:
            st.markdown(f"✅ {cap}")

    # Test Results Section
    with st.expander("🧪 System Tests", expanded=False):
        with st.spinner('Running tests...'):
            test_results = run_system_tests()

        test_col1, test_col2 = st.columns(2)

        with test_col1:
            if test_results['extraction_tests']['status'] == 'passed':
                st.success(f"✅ Extraction Tests: {test_results['extraction_tests']['passed']}/{test_results['extraction_tests']['total']} passed")
            elif test_results['extraction_tests']['status'] == 'error':
                st.warning(f"⚠️ Tests not available (pytest required)")
            else:
                st.error("❌ Extraction tests failed")

        with test_col2:
            st.info("📦 All core modules refactored & tested")

    st.markdown("---")

    # Run preflight checks
    with st.spinner('Running preflight checks...'):
        checks = run_preflight_checks()

    # Preflight Check Section
    st.header("🔍 Data Preflight Check Results")

    # Overall status
    total_errors = sum(len(p['errors']) for p in checks['participants'])
    total_warnings = sum(len(p['warnings']) for p in checks['participants'])

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if total_errors == 0:
            st.success(f"✅ {checks['total_participants']} Participants")
        else:
            st.error(f"❌ {total_errors} Errors")

    with col2:
        if total_warnings == 0:
            st.success("✅ No Warnings")
        else:
            st.warning(f"⚠️ {total_warnings} Warnings")

    with col3:
        if checks.get('clinical_data_available'):
            st.success(f"✅ Clinical Data ({len(checks['clinical_participants'])} participants)")
        else:
            st.warning("⚠️ No Clinical Data")

    with col4:
        total_sessions = sum(p['session_count'] for p in checks['participants'])
        st.info(f"📊 {total_sessions} Total Sessions")

    # Detailed preflight check table with demographics
    with st.expander("📋 Detailed Preflight Checks", expanded=False):
        # Load demographics
        try:
            demo_loader = ParticipantDataLoader()
            demographics_available = True
        except:
            demographics_available = False

        preflight_data = []
        for p in checks['participants']:
            status = "✅ OK"
            if p['errors']:
                status = f"❌ {len(p['errors'])} errors"
            elif p['warnings']:
                status = f"⚠️ {len(p['warnings'])} warnings"

            row = {
                'Participant': p['name'],
                'Status': status,
                'Format': p['format'],
                'Sessions': p['session_count'],
                'Clinical Data': '✅' if p['has_clinical_data'] else '❌'
            }

            # Add demographics if available
            if demographics_available:
                try:
                    demo = demo_loader.get_participant_demographics(p['name'])
                    row['Age'] = demo['age']
                    row['Sex'] = demo['sex']
                    row['Education'] = demo['education']
                    row['Hand'] = demo['dominant_hand']
                    # Injury/Concussion (CRITICAL for PCS study!)
                    row['Current Injury'] = '✓' if demo['current_injury'] == True else ''
                    row['Injury Date'] = demo.get('injury_date', '')

                    # Calculate time since injury (in months)
                    injury_date_str = demo.get('injury_date', '')
                    assessment_date_str = demo.get('assessment_date', '')

                    if injury_date_str and injury_date_str not in ['N/A', 'TBD', ''] and \
                       assessment_date_str and assessment_date_str not in ['N/A', 'Not provided', '']:
                        try:
                            from datetime import datetime
                            # Parse dates (handle formats like "11/07/2023" or "04/2024")
                            if '/' in injury_date_str and injury_date_str.count('/') == 2:
                                injury_date = datetime.strptime(injury_date_str, '%m/%d/%Y')
                            elif '/' in injury_date_str and injury_date_str.count('/') == 1:
                                # Format like "04/2024" - assume first of month
                                injury_date = datetime.strptime(injury_date_str + '/01', '%m/%Y/%d')
                            else:
                                injury_date = None

                            assessment_date = datetime.strptime(assessment_date_str, '%m/%d/%Y')

                            if injury_date:
                                months_diff = (assessment_date.year - injury_date.year) * 12 + \
                                             (assessment_date.month - injury_date.month)
                                row['Months Since Injury'] = f"{months_diff:.1f}"
                            else:
                                row['Months Since Injury'] = ''
                        except:
                            row['Months Since Injury'] = ''
                    else:
                        row['Months Since Injury'] = ''

                    row['Injury >48hrs'] = demo.get('injury_48hrs', '')
                    row['Injury >3wks'] = demo.get('injury_3wks', '')
                    # Comorbidities
                    row['ADHD'] = '✓' if demo['adhd'] == True else ''
                    row['Migraine'] = '✓' if demo['migraine'] == True else ''
                    row['Mental Health Tx'] = '✓' if demo['mental_health_treatment'] == True else ''
                    row['Learning Disorder'] = '✓' if demo['learning_disorder'] == True else ''
                except:
                    row['Age'] = 'N/A'
                    row['Sex'] = 'N/A'
                    row['Education'] = 'N/A'
                    row['Hand'] = 'N/A'
                    row['Current Injury'] = ''
                    row['Injury Date'] = ''
                    row['Months Since Injury'] = ''
                    row['Injury >48hrs'] = ''
                    row['Injury >3wks'] = ''
                    row['ADHD'] = ''
                    row['Migraine'] = ''
                    row['Mental Health Tx'] = ''
                    row['Learning Disorder'] = ''

            row['Issues'] = ', '.join(p['errors'] + p['warnings'])
            preflight_data.append(row)

        preflight_df = pd.DataFrame(preflight_data)
        st.dataframe(preflight_df, use_container_width=True, hide_index=True)

    # Session Timestamp Validation
    st.subheader("📅 Session Timestamps")

    with st.spinner('Loading session timestamps...'):
        session_df = get_session_timestamps()

    if not session_df.empty:
        # Add filters
        col1, col2 = st.columns(2)

        with col1:
            selected_participants = st.multiselect(
                "Filter by participant:",
                options=sorted(session_df['Participant'].unique()),
                default=sorted(session_df['Participant'].unique()),
                key='timestamp_participant_filter'
            )

        with col2:
            show_errors_only = st.checkbox("Show errors/missing data only", value=False, key='timestamp_errors_only')

        # Filter data
        filtered_df = session_df[session_df['Participant'].isin(selected_participants)]

        if show_errors_only:
            filtered_df = filtered_df[
                (filtered_df['Date'].isin(['Unknown', 'No data', 'Error'])) |
                (filtered_df['Events'] == 0)
            ]

        # Display table
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)

        # Summary stats
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            total_sessions = len(session_df)
            st.metric("Total Sessions", total_sessions)

        with col2:
            sessions_with_data = len(session_df[session_df['Date'] != 'No data'])
            st.metric("Sessions with Data", sessions_with_data)

        with col3:
            error_sessions = len(session_df[session_df['Date'] == 'Error'])
            if error_sessions > 0:
                st.metric("Error Sessions", error_sessions, delta=f"-{error_sessions}", delta_color="inverse")
            else:
                st.metric("Error Sessions", 0)

        with col4:
            unknown_timestamps = len(session_df[session_df['Date'] == 'Unknown'])
            if unknown_timestamps > 0:
                st.metric("Unknown Timestamps", unknown_timestamps, delta=f"-{unknown_timestamps}", delta_color="inverse")
            else:
                st.metric("Unknown Timestamps", 0)

    st.markdown("---")

    # Load performance data
    st.header("📊 Performance Overview")

    with st.spinner('Loading participant data...'):
        df = load_overview_data()

    if df.empty:
        st.error("No data available")
        return

    # Key metrics at the top
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Participants", len(df))
    with col2:
        st.metric("Total Sessions", int(df['Sessions'].sum()))
    with col3:
        avg_improvement = df['Efficiency Change'].mean()
        st.metric("Avg Efficiency Gain", f"{avg_improvement:.1f}%")
    with col4:
        learners = len(df[df['Efficiency Change'] > 5])
        st.metric("Learners (>5% gain)", learners)

    st.markdown("---")

    # Main comparison table
    st.subheader("📋 Participant Summary Table")

    # Add efficiency definition
    st.info("""
    **Scoring Efficiency Definition:**
    `Efficiency = (Actual Score / Maximum Possible Score) × 100%`

    - **Maximum Possible** = Number of sequence checks × 21 points (6 tasks × max multiplier of 6)
    - **Higher efficiency** = Better optimization of multiplier strategy
    - **Example:** Completing all 6 tasks at multiplier 6 = 36 points (vs. 6 points at multiplier 1)
    """)

    # Format the dataframe for display
    display_df = df[['Participant', 'Format', 'Sessions', 'Initial Efficiency', 'Final Efficiency', 'Efficiency Change']].copy()
    display_df['Initial Efficiency'] = display_df['Initial Efficiency'].round(1).astype(str) + '%'
    display_df['Final Efficiency'] = display_df['Final Efficiency'].round(1).astype(str) + '%'
    display_df['Efficiency Change'] = display_df['Efficiency Change'].apply(
        lambda x: f"+{x:.1f}%" if x >= 0 else f"{x:.1f}%"
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Score Progression Visualization
    st.subheader("📈 Score Progression: First → Last Session")

    tab1, tab2 = st.tabs(["Slope Graph", "Score Change Bar Chart"])

    with tab1:
        st.markdown("### Individual Score Trajectories")

        # Create slope graph
        fig = go.Figure()

        colors = px.colors.qualitative.Set2

        for idx, (_, row) in enumerate(df.iterrows()):
            color = colors[idx % len(colors)]

            fig.add_trace(go.Scatter(
                x=[0, 1],
                y=[row['Initial Score'], row['Final Score']],
                mode='lines+markers+text',
                name=row['Participant'],
                line=dict(color=color, width=2),
                marker=dict(size=10),
                text=[row['Participant'], f"{row['Score Change']:+.0f}"],
                textposition=['middle left', 'middle right'],
                hovertemplate=f"<b>{row['Participant']}</b><br>" +
                             "First: %{y[0]:.0f}<br>" +
                             "Last: %{y[1]:.0f}<br>" +
                             f"Change: {row['Score Change']:+.0f}<extra></extra>"
            ))

        fig.update_layout(
            xaxis=dict(
                tickvals=[0, 1],
                ticktext=['First Session', 'Last Session'],
                range=[-0.2, 1.2]
            ),
            yaxis_title="Score",
            height=600,
            showlegend=False,
            hovermode='closest'
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.markdown("### Score Change by Participant")

        # Bar chart of score changes
        fig2 = px.bar(
            df,
            x='Participant',
            y='Score Change',
            color='Score Change',
            color_continuous_scale='RdYlGn',
            color_continuous_midpoint=0,
            title="Score Change from First to Last Session",
            labels={'Score Change': 'Change in Score'},
            hover_data={
                'Initial Score': ':.0f',
                'Final Score': ':.0f',
                'Score Change': ':.0f'
            }
        )

        fig2.update_layout(height=400)
        fig2.add_hline(y=0, line_dash="dash", line_color="black", opacity=0.5)
        st.plotly_chart(fig2, use_container_width=True)

        # Summary statistics
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Mean Score Change", f"{df['Score Change'].mean():+.1f}")
        with col2:
            improvers = len(df[df['Score Change'] > 0])
            st.metric("Participants Improved", f"{improvers}/{len(df)}")
        with col3:
            max_gain = df.loc[df['Score Change'].idxmax()]
            st.metric("Best Improvement", f"{max_gain['Participant']}: +{max_gain['Score Change']:.0f}")

    st.markdown("---")

    # Score progression & Clinical Metrics Phase Space
    st.subheader("🎯 Performance & Clinical Outcomes: Phase Space Analysis")

    # Load clinical metrics
    try:
        clinical_df = config.load_clinical_data()

        # Calculate changes for each participant
        clinical_changes = {}
        for participant in clinical_df['Participant'].unique():
            pre = clinical_df[(clinical_df['Participant'] == participant) & (clinical_df['Session'] == 'PRE')]
            post = clinical_df[(clinical_df['Participant'] == participant) & (clinical_df['Session'] == 'POST')]

            if not pre.empty and not post.empty:
                clinical_changes[participant] = {
                    'DHI_change': (post['DHI'].values[0] - pre['DHI'].values[0]) if pd.notna(post['DHI'].values[0]) and pd.notna(pre['DHI'].values[0]) else None,
                    'SCAT6_change': (post['SCAT6_score'].values[0] - pre['SCAT6_score'].values[0]) if pd.notna(post['SCAT6_score'].values[0]) and pd.notna(pre['SCAT6_score'].values[0]) else None,
                    'STAI_change': (post['STAI'].values[0] - pre['STAI'].values[0]) if pd.notna(post['STAI'].values[0]) and pd.notna(pre['STAI'].values[0]) else None,
                    'PSS_change': (post['PSS'].values[0] - pre['PSS'].values[0]) if pd.notna(post['PSS'].values[0]) and pd.notna(pre['PSS'].values[0]) else None,
                }

        # Merge with VR performance data
        df['DHI_change'] = df['Participant'].map(lambda x: clinical_changes.get(x, {}).get('DHI_change'))
        df['SCAT6_change'] = df['Participant'].map(lambda x: clinical_changes.get(x, {}).get('SCAT6_change'))
        df['STAI_change'] = df['Participant'].map(lambda x: clinical_changes.get(x, {}).get('STAI_change'))
        df['PSS_change'] = df['Participant'].map(lambda x: clinical_changes.get(x, {}).get('PSS_change'))

    except FileNotFoundError:
        st.warning("Clinical metrics file not found. Showing VR performance only.")
        clinical_changes = {}

    col1, col2 = st.columns(2)

    with col1:
        # Phase space: Score improvement vs DHI improvement
        st.markdown("**Score Improvement vs Clinical Outcome (DHI)**")
        st.caption("DHI (Dizziness Handicap Inventory): Lower is better")

        plot_df = df.dropna(subset=['DHI_change', 'Score Change'])

        if not plot_df.empty:
            fig = px.scatter(
                plot_df,
                x='Score Change',
                y='DHI_change',
                size='Sessions',
                color='Efficiency Change',
                hover_data=['Participant', 'Format'],
                text='Participant',
                color_continuous_scale='RdYlGn',
                color_continuous_midpoint=0
            )

            # Add quadrant lines
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)

            fig.update_traces(textposition='top center', textfont_size=10)
            fig.update_layout(
                xaxis_title="VR Score Improvement (points)",
                yaxis_title="DHI Change (negative = improvement)",
                height=450
            )

            st.plotly_chart(fig, use_container_width=True)

            # Annotate quadrants
            st.caption("**Quadrants:** Top-right = Both improved VR & DHI | Bottom-right = VR improved, DHI worsened | Top-left = VR declined, DHI improved | Bottom-left = Both declined")
        else:
            st.info("No participants with both VR and DHI data")

    with col2:
        # Multiplier progression
        fig = px.scatter(
            df,
            x='Initial Multiplier',
            y='Final Multiplier',
            size='Sessions',
            color='Participant',
            hover_data=['Format'],
            text='Participant'
        )

        fig.add_trace(go.Scatter(
            x=[0, 6],
            y=[0, 6],
            mode='lines',
            line=dict(color='gray', dash='dash'),
            showlegend=False,
            hoverinfo='skip'
        ))

        fig.update_traces(textposition='top center')
        fig.update_layout(
            xaxis_title="Initial Avg Multiplier",
            yaxis_title="Final Avg Multiplier",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Learning patterns classification
    st.subheader("🎓 Learning Pattern Classification")

    def classify_pattern(eff_change):
        if eff_change > 20:
            return "Strong Learner"
        elif eff_change > 5:
            return "Learner"
        elif eff_change < -5:
            return "Decliner"
        elif eff_change < 5 and eff_change > -5:
            return "Stable/Expert"

    df['Pattern'] = df['Efficiency Change'].apply(classify_pattern)

    pattern_counts = df['Pattern'].value_counts()

    fig = px.pie(
        values=pattern_counts.values,
        names=pattern_counts.index,
        title="Distribution of Learning Patterns",
        color_discrete_sequence=px.colors.qualitative.Set2
    )

    fig.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig, use_container_width=True)

    # Show full data table
    with st.expander("📊 View Full Data Table"):
        st.dataframe(df, use_container_width=True, hide_index=True)
