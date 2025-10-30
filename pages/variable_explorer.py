"""
Variable Explorer - Interactive multi-level data exploration interface

This is the main hypothesis generation workspace where you can:
- View all variables at any aggregation level
- See distributions and correlations
- Build custom visualizations dynamically
- Drill down from participant → session → sequence → task → event
- Export filtered data
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.multi_level_aggregator import MultiLevelAggregator, AggregationLevel
import config


def show():
    """Main Variable Explorer page"""
    st.title("🔬 Variable Explorer")
    st.markdown("**Interactive multi-level data exploration and hypothesis generation workspace**")

    # Initialize aggregator
    if 'aggregator' not in st.session_state:
        st.session_state.aggregator = MultiLevelAggregator()

    aggregator = st.session_state.aggregator

    # Sidebar controls
    st.sidebar.header("📊 Aggregation Controls")

    # Level selector
    level = st.sidebar.selectbox(
        "Aggregation Level",
        options=[
            AggregationLevel.PARTICIPANT,
            AggregationLevel.SESSION,
            AggregationLevel.SEQUENCE,
            AggregationLevel.TASK,
            AggregationLevel.EVENT
        ],
        format_func=lambda x: {
            AggregationLevel.PARTICIPANT: "👤 Participant (one row per person)",
            AggregationLevel.SESSION: "📅 Session (one row per session)",
            AggregationLevel.SEQUENCE: "🎯 Sequence (task configurations)",
            AggregationLevel.TASK: "✅ Task (individual placements)",
            AggregationLevel.EVENT: "⚡ Event (microsecond data)"
        }[x]
    )

    st.sidebar.markdown("---")

    # Participant selector
    all_participants = aggregator.get_available_participants()
    selected_participants = st.sidebar.multiselect(
        "Select Participants",
        options=all_participants,
        default=all_participants[:3] if len(all_participants) >= 3 else all_participants
    )

    # Session selector (only if not participant level)
    selected_sessions = None
    if level != AggregationLevel.PARTICIPANT:
        if selected_participants:
            # Get sessions for first selected participant
            available_sessions = aggregator.get_available_sessions(selected_participants[0])
            selected_sessions = st.sidebar.multiselect(
                "Select Sessions (from first participant)",
                options=available_sessions,
                default=available_sessions[:5] if len(available_sessions) >= 5 else available_sessions
            )

    # Clinical data toggle
    include_clinical = st.sidebar.checkbox(
        "Include Clinical/Neuroimaging Data",
        value=level == AggregationLevel.PARTICIPANT,
        help="Merge questionnaire, DTI, and cortical thickness data"
    )

    st.sidebar.markdown("---")

    # Load data button
    if st.sidebar.button("🔄 Load Data", type="primary"):
        with st.spinner(f"Loading {level.value} level data..."):
            try:
                # Debug: Show what we're passing
                st.write(f"DEBUG: level type = {type(level)}")
                st.write(f"DEBUG: level value = {level}")
                st.write(f"DEBUG: level == AggregationLevel.PARTICIPANT = {level == AggregationLevel.PARTICIPANT}")

                df = aggregator.aggregate(
                    level=level,
                    participants=selected_participants,
                    sessions=selected_sessions,
                    include_clinical=include_clinical
                )
                st.session_state.current_df = df
                st.session_state.current_level = level
                st.success(f"✅ Loaded {len(df)} rows at {level.value} level")
            except Exception as e:
                import traceback
                st.error(f"Error loading data: {e}")
                with st.expander("Show full traceback"):
                    st.code(traceback.format_exc())
                return

    # Main content
    if 'current_df' not in st.session_state or st.session_state.current_df.empty:
        st.info("👆 Select aggregation level and participants, then click **Load Data** to begin exploration")
        return

    df = st.session_state.current_df
    current_level = st.session_state.current_level

    # Tabs for different exploration modes
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Variable Overview",
        "🔗 Correlations",
        "📈 Custom Plots",
        "💾 Export Data"
    ])

    # ========================================================================
    # TAB 1: Variable Overview
    # ========================================================================
    with tab1:
        st.subheader("Variable Distributions")

        # Summary statistics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Rows", len(df))
        with col2:
            st.metric("Total Variables", len(df.columns))
        with col3:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            st.metric("Numeric Variables", len(numeric_cols))

        st.markdown("---")

        # Variable grid - show mini histograms
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if numeric_cols:
            # User selects which variables to display
            display_vars = st.multiselect(
                "Select variables to display",
                options=numeric_cols,
                default=numeric_cols[:6] if len(numeric_cols) >= 6 else numeric_cols
            )

            if display_vars:
                # Create grid of histograms
                n_cols = 3
                n_rows = (len(display_vars) + n_cols - 1) // n_cols

                # Calculate safe vertical spacing (must be < 1/(rows-1))
                if n_rows > 1:
                    max_vertical_spacing = 1 / (n_rows - 1)
                    vertical_spacing = min(0.15, max_vertical_spacing * 0.8)  # Use 80% of max
                else:
                    vertical_spacing = 0.15

                fig = make_subplots(
                    rows=n_rows,
                    cols=n_cols,
                    subplot_titles=display_vars,
                    vertical_spacing=vertical_spacing,
                    horizontal_spacing=0.1
                )

                for idx, var in enumerate(display_vars):
                    row = idx // n_cols + 1
                    col = idx % n_cols + 1

                    data = df[var].dropna()

                    fig.add_trace(
                        go.Histogram(
                            x=data,
                            name=var,
                            showlegend=False,
                            marker_color='steelblue',
                            nbinsx=20  # Limit number of bins for cleaner visualization
                        ),
                        row=row, col=col
                    )

                    # Add mean line
                    mean_val = data.mean()
                    fig.add_vline(
                        x=mean_val,
                        line_dash="dash",
                        line_color="red",
                        row=row, col=col
                    )

                # Update all y-axes to start from 0 and have consistent scaling
                fig.update_yaxes(rangemode='tozero')

                fig.update_layout(
                    height=250 * n_rows,  # Reduced height per row
                    showlegend=False,
                    margin=dict(t=50, b=20, l=40, r=20)
                )
                st.plotly_chart(fig, use_container_width=True)

        # Summary statistics table
        if st.checkbox("Show detailed statistics"):
            st.dataframe(df.describe(), use_container_width=True)

    # ========================================================================
    # TAB 2: Correlations
    # ========================================================================
    with tab2:
        st.subheader("Correlation Analysis")

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_cols) < 2:
            st.warning("Need at least 2 numeric variables for correlation analysis")
        else:
            # Filter for participants with DTI data (only at participant level)
            df_filtered = df.copy()
            if current_level == AggregationLevel.PARTICIPANT and 'participant' in df.columns:
                filter_dti = st.checkbox(
                    "🧠 Filter to participants with DTI data only (FAR1, FAR3, FAR4)",
                    value=False,
                    help="Show correlations only for participants with pre/post DTI scans"
                )
                if filter_dti:
                    dti_participants = ['FAR1', 'FAR3', 'FAR4']
                    df_filtered = df[df['participant'].isin(dti_participants)]
                    st.info(f"Filtered to {len(df_filtered)} participants with DTI: {', '.join(dti_participants)}")
                    if df_filtered.empty:
                        st.warning("No data available for DTI participants")
                        return

            # Recalculate numeric columns after filtering
            numeric_cols = df_filtered.select_dtypes(include=[np.number]).columns.tolist()

            # Option to show all variables
            show_all = st.checkbox("🔥 SHOW ALL VARIABLES (huge matrix)", value=False)

            if show_all:
                corr_vars = numeric_cols
                st.info(f"Showing correlation matrix for ALL {len(numeric_cols)} numeric variables")
            else:
                # Select variables for correlation
                corr_vars = st.multiselect(
                    "Select variables for correlation matrix",
                    options=numeric_cols,
                    default=numeric_cols[:8] if len(numeric_cols) >= 8 else numeric_cols
                )

            if len(corr_vars) >= 2:
                # Calculate correlation matrix
                corr_matrix = df_filtered[corr_vars].corr()

                # Dynamic height based on number of variables
                n_vars = len(corr_vars)
                height = max(600, min(2000, n_vars * 30))  # Scale height, cap at 2000

                # For large matrices, hide text annotations
                show_text = n_vars <= 20

                # Create heatmap
                fig = go.Figure(data=go.Heatmap(
                    z=corr_matrix.values,
                    x=corr_matrix.columns,
                    y=corr_matrix.columns,
                    colorscale='RdBu',
                    zmid=0,
                    text=corr_matrix.values if show_text else None,
                    texttemplate='%{text:.2f}' if show_text else None,
                    textfont={"size": 10} if show_text else None,
                    colorbar=dict(title="Correlation"),
                    hovertemplate='%{x}<br>%{y}<br>Correlation: %{z:.3f}<extra></extra>'
                ))

                fig.update_layout(
                    title=f"Correlation Matrix ({n_vars} variables)",
                    height=height,
                    xaxis_title="",
                    yaxis_title="",
                    xaxis={'tickangle': -45, 'side': 'bottom'},
                    yaxis={'tickangle': 0}
                )

                st.plotly_chart(fig, use_container_width=True)

                # For huge matrices, show summary stats
                if n_vars > 20:
                    st.caption("💡 Text annotations hidden for large matrices - hover over cells to see values")

                # Show strongest correlations
                if n_vars >= 5:
                    st.markdown("**🔥 Strongest Correlations**")

                    # Extract upper triangle (avoid duplicates and self-correlations)
                    mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
                    corr_pairs = []

                    for i in range(len(corr_matrix)):
                        for j in range(i+1, len(corr_matrix)):
                            corr_pairs.append({
                                'Variable 1': corr_matrix.columns[i],
                                'Variable 2': corr_matrix.columns[j],
                                'Correlation': corr_matrix.iloc[i, j]
                            })

                    corr_df = pd.DataFrame(corr_pairs)
                    corr_df = corr_df.dropna()
                    corr_df['Abs_Correlation'] = corr_df['Correlation'].abs()
                    corr_df = corr_df.sort_values('Abs_Correlation', ascending=False)

                    # Show top 10
                    top_corr = corr_df.head(10)[['Variable 1', 'Variable 2', 'Correlation']].copy()
                    top_corr['Correlation'] = top_corr['Correlation'].round(3)

                    st.dataframe(top_corr, use_container_width=True, hide_index=True)

                # Click to see scatter plot
                st.markdown("**Scatter Plot Explorer**")
                col1, col2 = st.columns(2)
                with col1:
                    x_var = st.selectbox("X variable", options=corr_vars, key='scatter_x')
                with col2:
                    y_var = st.selectbox("Y variable", options=corr_vars, index=1 if len(corr_vars) > 1 else 0, key='scatter_y')

                if x_var and y_var:
                    # Color by categorical variable if available
                    categorical_cols = df_filtered.select_dtypes(include=['object']).columns.tolist()
                    color_var = None
                    if categorical_cols:
                        color_var = st.selectbox(
                            "Color by (optional)",
                            options=['None'] + categorical_cols,
                            key='scatter_color'
                        )
                        if color_var == 'None':
                            color_var = None

                    # Create scatter plot
                    fig = px.scatter(
                        df_filtered,
                        x=x_var,
                        y=y_var,
                        color=color_var,
                        trendline="ols",
                        title=f"{y_var} vs {x_var}",
                        hover_data=df_filtered.columns
                    )

                    fig.update_layout(height=500)
                    st.plotly_chart(fig, use_container_width=True)

                    # Show correlation coefficient
                    corr_coef = df_filtered[[x_var, y_var]].corr().iloc[0, 1]
                    st.metric(f"Correlation: {x_var} vs {y_var}", f"{corr_coef:.3f}")

    # ========================================================================
    # TAB 3: Custom Plots
    # ========================================================================
    with tab3:
        st.subheader("Dynamic Plot Builder")
        st.markdown("Build custom visualizations by selecting axes, colors, and facets")

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()

        # Plot type selector
        plot_type = st.selectbox(
            "Plot Type",
            options=['Scatter', 'Line', 'Bar', 'Box', 'Violin', 'Histogram']
        )

        col1, col2 = st.columns(2)

        with col1:
            x_axis = st.selectbox("X-axis", options=numeric_cols + categorical_cols, key='custom_x')

        with col2:
            if plot_type != 'Histogram':
                y_axis = st.selectbox("Y-axis", options=numeric_cols, key='custom_y')
            else:
                y_axis = None

        col3, col4 = st.columns(2)

        with col3:
            color_by = st.selectbox(
                "Color by",
                options=['None'] + categorical_cols + numeric_cols,
                key='custom_color'
            )
            if color_by == 'None':
                color_by = None

        with col4:
            facet_by = st.selectbox(
                "Facet by (split into subplots)",
                options=['None'] + categorical_cols,
                key='custom_facet'
            )
            if facet_by == 'None':
                facet_by = None

        # Validate selections
        if plot_type != 'Histogram' and x_axis and y_axis:
            if x_axis == y_axis:
                st.warning("⚠️ X-axis and Y-axis cannot be the same variable. Please select different variables.")
                return

        # Generate plot
        try:
            if plot_type == 'Scatter' and x_axis and y_axis:
                fig = px.scatter(df, x=x_axis, y=y_axis, color=color_by, facet_col=facet_by, trendline="ols")
            elif plot_type == 'Line' and x_axis and y_axis:
                fig = px.line(df, x=x_axis, y=y_axis, color=color_by, facet_col=facet_by)
            elif plot_type == 'Bar' and x_axis and y_axis:
                fig = px.bar(df, x=x_axis, y=y_axis, color=color_by, facet_col=facet_by)
            elif plot_type == 'Box' and x_axis and y_axis:
                fig = px.box(df, x=x_axis, y=y_axis, color=color_by, facet_col=facet_by)
            elif plot_type == 'Violin' and x_axis and y_axis:
                fig = px.violin(df, x=x_axis, y=y_axis, color=color_by, facet_col=facet_by)
            elif plot_type == 'Histogram' and x_axis:
                fig = px.histogram(df, x=x_axis, color=color_by, facet_col=facet_by)
            else:
                st.warning("Please select required axes for this plot type")
                return

            fig.update_layout(height=600)
            st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.error(f"Error creating plot: {e}")

    # ========================================================================
    # TAB 4: Export Data
    # ========================================================================
    with tab4:
        st.subheader("Export Data")

        # Show current data
        st.markdown(f"**Current dataset:** {len(df)} rows × {len(df.columns)} columns at **{current_level.value}** level")

        # Filter data before export
        if st.checkbox("Apply filters before export"):
            filter_col = st.selectbox("Filter by column", options=df.columns.tolist())

            if df[filter_col].dtype == 'object':
                # Categorical filter
                unique_vals = df[filter_col].unique().tolist()
                filter_vals = st.multiselect(f"Select {filter_col} values", options=unique_vals)
                if filter_vals:
                    df = df[df[filter_col].isin(filter_vals)]
            else:
                # Numeric filter
                min_val = float(df[filter_col].min())
                max_val = float(df[filter_col].max())
                filter_range = st.slider(
                    f"Select {filter_col} range",
                    min_value=min_val,
                    max_value=max_val,
                    value=(min_val, max_val)
                )
                df = df[(df[filter_col] >= filter_range[0]) & (df[filter_col] <= filter_range[1])]

            st.success(f"Filtered to {len(df)} rows")

        # Preview
        st.markdown("**Preview:**")
        st.dataframe(df.head(20), use_container_width=True)

        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label=f"📥 Download {current_level.value}_data.csv",
            data=csv,
            file_name=f"{current_level.value}_data.csv",
            mime="text/csv"
        )

    # ========================================================================
    # Drill-down navigation (shown at bottom)
    # ========================================================================
    st.markdown("---")
    st.subheader("🔍 Drill Down Navigation")

    if current_level == AggregationLevel.PARTICIPANT:
        st.markdown("Click on a participant to see their sessions")

        participant_to_drill = st.selectbox(
            "Select participant to drill down",
            options=df['participant'].unique().tolist()
        )

        if st.button("🔎 View Sessions"):
            # Load session-level data for this participant
            with st.spinner("Loading session-level data..."):
                session_df = aggregator.aggregate(
                    level=AggregationLevel.SESSION,
                    participants=[participant_to_drill],
                    include_clinical=False
                )
                st.session_state.current_df = session_df
                st.session_state.current_level = AggregationLevel.SESSION
                st.rerun()

    elif current_level == AggregationLevel.SESSION:
        st.markdown("Click on a session to see sequences or tasks")

        if 'participant' in df.columns and 'session' in df.columns:
            col1, col2 = st.columns(2)
            with col1:
                drill_participant = st.selectbox("Participant", df['participant'].unique())
            with col2:
                session_opts = df[df['participant'] == drill_participant]['session'].unique().tolist()
                drill_session = st.selectbox("Session", session_opts)

            drill_level = st.radio("Drill down to:", [AggregationLevel.SEQUENCE, AggregationLevel.TASK])

            if st.button("🔎 Drill Down"):
                with st.spinner(f"Loading {drill_level.value} data..."):
                    detail_df = aggregator.aggregate(
                        level=drill_level,
                        participants=[drill_participant],
                        sessions=[drill_session]
                    )
                    st.session_state.current_df = detail_df
                    st.session_state.current_level = drill_level
                    st.rerun()


if __name__ == '__main__':
    show()
