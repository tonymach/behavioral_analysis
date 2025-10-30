"""
Longitudinal Analysis Report - Comprehensive analysis across all participants and sessions

REFACTORED: Now uses AnalysisRunner, config.py, and shared utilities.
Eliminated ~200 lines of duplicate code!
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.analysis_runner import AnalysisRunner, AnalysisMode, create_selection_ui
from utils.movement_analysis import process_session_movements
from utils.visualization import create_session_progression_chart


# No more st.set_page_config() - should be in main app only!

st.title("📈 Longitudinal Analysis Report")
st.markdown("Comprehensive analysis across all participants and sessions")

# ============================================================================
# PARTICIPANT & SESSION SELECTION (Using standardized UI!)
# ============================================================================

st.sidebar.header("Analysis Configuration")

# Cache clear button
if st.sidebar.button("🗑️ Clear Cache", help="Clear cached analysis results"):
    st.cache_data.clear()
    st.sidebar.success("✅ Cache cleared!")
    st.rerun()

# Use standardized selection UI from AnalysisRunner
selection = create_selection_ui(AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL)

# ============================================================================
# RUN ANALYSIS (Using AnalysisRunner - no more manual loops!)
# ============================================================================

if st.sidebar.button("🚀 Generate Longitudinal Report", type="primary"):
    if not selection['participants']:
        st.error("Please select at least one participant")
    else:
        with st.spinner("Analyzing..."):
            # THIS REPLACES ~80 LINES OF MANUAL LOOPING CODE!
            runner = AnalysisRunner()
            df = runner.run(
                analysis_func=process_session_movements,  # From utils.movement_analysis!
                mode=AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL,
                participants=selection['participants'],
                sessions=selection['sessions'],
                show_progress=True  # Automatic progress bars!
            )

            if df.empty:
                st.error("No data generated")
            else:
                # Cache results in session state
                st.session_state['longitudinal_df'] = df
                st.success(f"✅ Analyzed {len(df)} sessions across {len(df['participant'].unique())} participants")

# ============================================================================
# DISPLAY RESULTS
# ============================================================================

if 'longitudinal_df' in st.session_state:
    df = st.session_state['longitudinal_df']

    # Summary metrics at top
    st.header("📊 Summary Statistics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Sessions", len(df))
    with col2:
        st.metric("Participants", len(df['participant'].unique()))
    with col3:
        avg_hmd_direct = df['hmd_path_direct'].mean()
        st.metric("Avg HMD Path (Direct)", f"{avg_hmd_direct:.2f}m")
    with col4:
        avg_hmd_inverted = df['hmd_path_inverted'].mean()
        st.metric("Avg HMD Path (Inverted)", f"{avg_hmd_inverted:.2f}m")

    st.markdown("---")

    # ========================================================================
    # VISUALIZATIONS (Using shared visualization utilities!)
    # ========================================================================

    st.header("📈 Movement Trends Over Time")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "HMD Path Length",
        "Controller Path Length",
        "Direct vs Inverted Comparison",
        "Time Per Task",
        "Raw Data"
    ])

    with tab1:
        st.subheader("HMD Path Length Across Sessions")

        # Direct vs Inverted comparison
        col1, col2 = st.columns(2)

        with col1:
            # Use shared visualization function!
            fig = create_session_progression_chart(
                df=df,
                metric_col='hmd_path_direct',
                title="HMD Path - Direct Control",
                yaxis_title="Average Path Length (m)"
            )
            st.plotly_chart(fig, use_container_width=True, key="hmd_path_direct")

        with col2:
            fig = create_session_progression_chart(
                df=df,
                metric_col='hmd_path_inverted',
                title="HMD Path - Inverted Control",
                yaxis_title="Average Path Length (m)"
            )
            st.plotly_chart(fig, use_container_width=True, key="hmd_path_inverted")

    with tab2:
        st.subheader("Controller Path Length Across Sessions")

        col1, col2 = st.columns(2)

        with col1:
            fig = create_session_progression_chart(
                df=df,
                metric_col='controller_path_direct',
                title="Controller Path - Direct Control",
                yaxis_title="Average Path Length (m)"
            )
            st.plotly_chart(fig, use_container_width=True, key="controller_path_direct")

        with col2:
            fig = create_session_progression_chart(
                df=df,
                metric_col='controller_path_inverted',
                title="Controller Path - Inverted Control",
                yaxis_title="Average Path Length (m)"
            )
            st.plotly_chart(fig, use_container_width=True, key="controller_path_inverted")

    with tab4:
        st.subheader("Time Per Task Analysis")

        # Calculate time per task from path and session duration
        df['time_per_task_direct'] = df['session_duration'] * 60 / (df['task_counts_direct'] + 1e-6)
        df['time_per_task_inverted'] = df['session_duration'] * 60 / (df['task_counts_inverted'] + 1e-6)

        col1, col2 = st.columns(2)

        with col1:
            fig = create_session_progression_chart(
                df=df,
                metric_col='time_per_task_direct',
                title="Time Per Task - Direct Control",
                yaxis_title="Time (seconds)"
            )
            st.plotly_chart(fig, use_container_width=True, key="time_per_task_direct_tab4")

        with col2:
            fig = create_session_progression_chart(
                df=df,
                metric_col='time_per_task_inverted',
                title="Time Per Task - Inverted Control",
                yaxis_title="Time (seconds)"
            )
            st.plotly_chart(fig, use_container_width=True, key="time_per_task_inverted_tab4")

    with tab3:
        st.subheader("📊 Direct vs Inverted Control Comparison")

        # Determine which columns to use (backward compatible)
        if 'hmd_path_direct_avg' in df.columns:
            hmd_direct_col = 'hmd_path_direct_avg'
            hmd_inverted_col = 'hmd_path_inverted_avg'
            controller_direct_col = 'controller_path_direct_avg'
            controller_inverted_col = 'controller_path_inverted_avg'
            ylabel = "Average Path Length per Task (m)"
        else:
            hmd_direct_col = 'hmd_path_direct'
            hmd_inverted_col = 'hmd_path_inverted'
            controller_direct_col = 'controller_path_direct'
            controller_inverted_col = 'controller_path_inverted'
            ylabel = "Average Path Length (m)"

        # Group-level comparison
        st.markdown("### Group Averages")
        col1, col2 = st.columns(2)

        with col1:
            st.metric("HMD Path - Direct", f"{df[hmd_direct_col].mean():.2f}m")
            st.metric("Controller Path - Direct", f"{df[controller_direct_col].mean():.2f}m")

        with col2:
            st.metric("HMD Path - Inverted", f"{df[hmd_inverted_col].mean():.2f}m")
            st.metric("Controller Path - Inverted", f"{df[controller_inverted_col].mean():.2f}m")

        # Statistical comparison
        from scipy import stats

        st.markdown("### Statistical Tests (Paired T-Test)")

        # HMD comparison
        hmd_direct_vals = df[hmd_direct_col].dropna()
        hmd_inverted_vals = df[hmd_inverted_col].dropna()

        if len(hmd_direct_vals) > 0 and len(hmd_inverted_vals) > 0:
            t_stat, p_value = stats.ttest_rel(hmd_direct_vals, hmd_inverted_vals)
            effect_size = (hmd_direct_vals.mean() - hmd_inverted_vals.mean()) / hmd_direct_vals.std()

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("HMD T-statistic", f"{t_stat:.3f}")
            with col2:
                st.metric("P-value", f"{p_value:.4f}",
                         delta="Significant" if p_value < 0.05 else "Not significant")
            with col3:
                st.metric("Cohen's d", f"{effect_size:.3f}")

        # Visualization: Side-by-side comparison
        st.markdown("### Path Length Comparison by Participant")

        import plotly.express as px

        # Reshape data for comparison plot
        comparison_data = []
        for _, row in df.iterrows():
            comparison_data.append({
                'Participant': row['participant'],
                'Session': row['session'],
                'Control Type': 'Direct',
                'HMD Path': row[hmd_direct_col],
                'Controller Path': row[controller_direct_col]
            })
            comparison_data.append({
                'Participant': row['participant'],
                'Session': row['session'],
                'Control Type': 'Inverted',
                'HMD Path': row[hmd_inverted_col],
                'Controller Path': row[controller_inverted_col]
            })

        comparison_df = pd.DataFrame(comparison_data)

        # HMD comparison plot
        fig = px.box(comparison_df, x='Control Type', y='HMD Path',
                     color='Control Type', points='all',
                     title="HMD Path Length: Direct vs Inverted",
                     labels={'HMD Path': ylabel})
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True, key="hmd_direct_vs_inverted_box")

        # Controller comparison plot
        fig2 = px.box(comparison_df, x='Control Type', y='Controller Path',
                      color='Control Type', points='all',
                      title="Controller Path Length: Direct vs Inverted",
                      labels={'Controller Path': ylabel})
        fig2.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True, key="controller_direct_vs_inverted_box")

        # Per-participant trends
        st.markdown("### Individual Participant Trends")

        fig3 = go.Figure()

        for participant in df['participant'].unique():
            p_df = df[df['participant'] == participant].sort_values('session')

            # Direct
            fig3.add_trace(go.Scatter(
                x=p_df['session'],
                y=p_df[hmd_direct_col],
                mode='lines+markers',
                name=f"{participant} - Direct",
                line=dict(dash='solid')
            ))

            # Inverted
            fig3.add_trace(go.Scatter(
                x=p_df['session'],
                y=p_df[hmd_inverted_col],
                mode='lines+markers',
                name=f"{participant} - Inverted",
                line=dict(dash='dash')
            ))

        fig3.update_layout(
            title="HMD Path Length Over Time: Direct (solid) vs Inverted (dashed)",
            xaxis_title="Session",
            yaxis_title=ylabel,
            height=500,
            hovermode='x unified'
        )
        st.plotly_chart(fig3, use_container_width=True, key="hmd_direct_vs_inverted_trends")

    with tab5:
        st.subheader("Raw Session Data")

        # Format for display
        display_df = df[[
            'participant',
            'session',
            'hmd_path_direct',
            'hmd_path_inverted',
            'controller_path_direct',
            'controller_path_inverted',
            'task_counts_direct',
            'task_counts_inverted'
        ]].copy()

        # Round numeric columns
        numeric_cols = display_df.select_dtypes(include=['float64']).columns
        display_df[numeric_cols] = display_df[numeric_cols].round(3)

        st.dataframe(display_df, use_container_width=True, hide_index=True)

    # ========================================================================
    # EXPORT OPTIONS
    # ========================================================================

    st.header("💾 Export Data")

    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download Full Report (CSV)",
        data=csv,
        file_name="longitudinal_report.csv",
        mime="text/csv"
    )

    # ========================================================================
    # HEAD STABILIZATION ANALYSIS
    # ========================================================================

    st.markdown("---")
    st.header("🎯 Head Stabilization Analysis")
    st.markdown("*Tracking vestibular control and postural stability over time*")

    with st.spinner("Analyzing head stabilization across sessions..."):
        from pages.movement_quality import analyze_head_stabilization_longitudinal_v2

        head_stab_df = analyze_head_stabilization_longitudinal_v2(selection['participants'])

        if head_stab_df is not None and not head_stab_df.empty:

            tab_hs1, tab_hs2, tab_hs3 = st.tabs([
                "Roll Stability Trends",
                "Group Statistics",
                "Individual Trajectories"
            ])

            with tab_hs1:
                st.subheader("Roll Stability Over Sessions")
                st.markdown("*Lower values = better head stabilization*")

                # Line plot: Roll Std by session
                fig = go.Figure()

                for participant in head_stab_df['Participant'].unique():
                    pdata = head_stab_df[head_stab_df['Participant'] == participant]

                    fig.add_trace(go.Scatter(
                        x=pdata['Session_Num'],
                        y=pdata['Roll_Std'],
                        mode='lines+markers',
                        name=participant,
                        line=dict(width=2),
                        marker=dict(size=8)
                    ))

                fig.update_layout(
                    title="Head Roll Stability Across Sessions (Std Dev)",
                    xaxis_title="Session Number",
                    yaxis_title="Roll Standard Deviation (°)",
                    height=450,
                    hovermode='x unified'
                )

                st.plotly_chart(fig, use_container_width=True, key="head_stab_roll_std")

                # Mean Absolute Roll
                st.markdown("### Mean Absolute Roll Deviation")

                fig2 = go.Figure()

                for participant in head_stab_df['Participant'].unique():
                    pdata = head_stab_df[head_stab_df['Participant'] == participant]

                    fig2.add_trace(go.Scatter(
                        x=pdata['Session_Num'],
                        y=pdata['Mean_Abs_Roll'],
                        mode='lines+markers',
                        name=participant,
                        line=dict(width=2),
                        marker=dict(size=8)
                    ))

                fig2.update_layout(
                    title="Mean Absolute Roll Deviation from Level",
                    xaxis_title="Session Number",
                    yaxis_title="Mean Abs Roll (°)",
                    height=450,
                    hovermode='x unified'
                )

                st.plotly_chart(fig2, use_container_width=True, key="head_stab_mean_abs_roll")

                st.info("""**Interpretation:**
- **Decreasing trend** suggests improving vestibular control/postural stability
- **Consistent low values** indicate strong head stabilization
- **High variability** may indicate difficulty maintaining level head orientation""")

            with tab_hs2:
                st.subheader("Group-Level Statistics")

                # Overall stats
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Group Mean Roll Std", f"{head_stab_df['Roll_Std'].mean():.2f}°")
                    st.metric("Range", f"{head_stab_df['Roll_Std'].min():.2f}° - {head_stab_df['Roll_Std'].max():.2f}°")

                with col2:
                    st.metric("Group Mean Abs Roll", f"{head_stab_df['Mean_Abs_Roll'].mean():.2f}°")
                    st.metric("Range", f"{head_stab_df['Mean_Abs_Roll'].min():.2f}° - {head_stab_df['Mean_Abs_Roll'].max():.2f}°")

                with col3:
                    st.metric("Group Mean Max Roll", f"{head_stab_df['Max_Roll'].mean():.2f}°")
                    st.metric("Range", f"{head_stab_df['Max_Roll'].min():.2f}° - {head_stab_df['Max_Roll'].max():.2f}°")

                st.markdown("---")

                # First vs Last session comparison
                st.markdown("### First vs Last Session Comparison")

                improvement_data = []
                for participant in head_stab_df['Participant'].unique():
                    pdata = head_stab_df[head_stab_df['Participant'] == participant].sort_values('Session_Num')

                    if len(pdata) >= 2:
                        first = pdata.iloc[0]
                        last = pdata.iloc[-1]

                        improvement_data.append({
                            'Participant': participant,
                            'First Session Roll Std': first['Roll_Std'],
                            'Last Session Roll Std': last['Roll_Std'],
                            'Change': last['Roll_Std'] - first['Roll_Std'],
                            'Percent Change': ((last['Roll_Std'] - first['Roll_Std']) / first['Roll_Std'] * 100) if first['Roll_Std'] > 0 else 0
                        })

                if improvement_data:
                    imp_df = pd.DataFrame(improvement_data)

                    # Bar chart of changes
                    fig3 = go.Figure()

                    fig3.add_trace(go.Bar(
                        x=imp_df['Participant'],
                        y=imp_df['Change'],
                        marker_color=['green' if c < 0 else 'red' for c in imp_df['Change']],
                        text=[f"{c:+.2f}°" for c in imp_df['Change']],
                        textposition='outside'
                    ))

                    fig3.update_layout(
                        title="Change in Roll Stability (First → Last Session)",
                        xaxis_title="Participant",
                        yaxis_title="Change in Roll Std (°)",
                        height=400
                    )

                    fig3.add_hline(y=0, line_dash="dash", line_color="gray")

                    st.plotly_chart(fig3, use_container_width=True, key="head_stab_first_last_change")

                    # Statistics table
                    st.dataframe(imp_df.style.format({
                        'First Session Roll Std': '{:.2f}°',
                        'Last Session Roll Std': '{:.2f}°',
                        'Change': '{:+.2f}°',
                        'Percent Change': '{:+.1f}%'
                    }), use_container_width=True)

                    # Group summary
                    mean_change = imp_df['Change'].mean()
                    st.metric("Group Mean Change", f"{mean_change:+.2f}°",
                             delta=f"{abs(mean_change):.2f}° {'improvement' if mean_change < 0 else 'decline'}")

                    if mean_change < 0:
                        st.success(f"✅ On average, participants improved head stability by {abs(mean_change):.2f}° (lower is better)")
                    else:
                        st.warning(f"⚠️ On average, roll stability increased by {mean_change:.2f}° (may indicate less stable head orientation)")

            with tab_hs3:
                st.subheader("Individual Participant Trajectories")

                for participant in head_stab_df['Participant'].unique():
                    with st.expander(f"📊 {participant}"):
                        pdata = head_stab_df[head_stab_df['Participant'] == participant].sort_values('Session_Num')

                        # Metrics over sessions
                        fig = go.Figure()

                        fig.add_trace(go.Scatter(
                            x=pdata['Session_Num'],
                            y=pdata['Roll_Std'],
                            mode='lines+markers',
                            name='Roll Std',
                            line=dict(color='blue', width=2),
                            marker=dict(size=10)
                        ))

                        fig.add_trace(go.Scatter(
                            x=pdata['Session_Num'],
                            y=pdata['Mean_Abs_Roll'],
                            mode='lines+markers',
                            name='Mean Abs Roll',
                            line=dict(color='orange', width=2),
                            marker=dict(size=10)
                        ))

                        fig.update_layout(
                            title=f"{participant} - Head Stabilization Metrics",
                            xaxis_title="Session Number",
                            yaxis_title="Degrees (°)",
                            height=350,
                            hovermode='x unified'
                        )

                        st.plotly_chart(fig, use_container_width=True, key=f"head_stab_individual_{participant}")

                        # Data table
                        st.dataframe(pdata[['Session', 'Roll_Std', 'Mean_Abs_Roll', 'Max_Roll']].style.format({
                            'Roll_Std': '{:.2f}°',
                            'Mean_Abs_Roll': '{:.2f}°',
                            'Max_Roll': '{:.2f}°'
                        }), use_container_width=True, hide_index=True)

        else:
            st.warning("No head stabilization data available for selected participants")

else:
    st.info("👈 Select participants and click 'Generate Longitudinal Report' to begin analysis")

# ============================================================================
# INFO SECTION
# ============================================================================

with st.expander("ℹ️ About This Analysis"):
    st.markdown("""
    ## Longitudinal Movement Analysis

    This report tracks movement patterns across all sessions for selected participants.

    ### Metrics:
    - **HMD Path Length**: Total distance traveled by head-mounted display
    - **Controller Path Length**: Total distance traveled by hand controller
    - **Direct vs Inverted Control**: Comparison by control scheme type
    - **Time Per Task**: Average time spent per task completion

    ### Data Sources:
    - Type 9 Events (DeviceStats): Movement tracking at ~50Hz
    - Type 10 Events (TaskUpdate): Task configuration
    - Type 11/12 Events (Placements): Correct/incorrect task completions

    ### Analysis Pipeline:
    - Consolidated movement utilities from `utils.movement_analysis`
    - Standardized participant selection from `AnalysisRunner`
    - Automatic progress tracking and error handling
    - Shared visualization functions for consistency
    """)
