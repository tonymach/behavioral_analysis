"""
Daily Symptom Logbook Page
Interactive visualization of daily symptom tracking data
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from core.logbook_loader import LogbookLoader


def show():
    """Display daily symptom logbook page"""

    st.markdown('<p class="main-header">📋 Daily Symptom Logbook</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Track daily symptom progression throughout intervention</p>', unsafe_allow_html=True)

    # Load data
    @st.cache_data
    def load_symptom_data():
        loader = LogbookLoader()
        return loader.load_all_participants()

    try:
        all_data = load_symptom_data()
    except Exception as e:
        st.error(f"Error loading symptom data: {e}")
        return

    # Participant selection
    participants = list(all_data.keys())

    tab1, tab2 = st.tabs(["📊 Individual View", "🔬 Group Comparison"])

    # ===== TAB 1: Individual View =====
    with tab1:
        col1, col2 = st.columns([1, 3])

        with col1:
            selected_participant = st.selectbox(
                "Select Participant:",
                participants,
                key='symptom_participant'
            )

            df = all_data[selected_participant]

            # Summary statistics
            st.markdown("### Summary Statistics")
            st.metric("Days Tracked", len(df))
            st.metric("Mean Symptom Score", f"{df['Sum'].mean():.1f}")

            baseline = df['Sum'].iloc[:7].mean()
            final = df['Sum'].iloc[-7:].mean()
            change = final - baseline
            pct_change = (change / baseline * 100) if baseline > 0 else 0

            st.metric(
                "Symptom Change",
                f"{change:+.1f}",
                f"{pct_change:+.1f}%"
            )

        with col2:
            # Total symptom burden over time
            st.markdown("### Total Symptom Burden")

            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=df['Day'],
                y=df['Sum'],
                mode='lines+markers',
                name='Total Symptoms',
                line=dict(color='#1f77b4', width=2),
                marker=dict(size=4),
                fill='tozeroy',
                fillcolor='rgba(31, 119, 180, 0.2)'
            ))

            # Add trend line
            z = np.polyfit(df['Day'], df['Sum'], 1)
            p = np.poly1d(z)
            fig.add_trace(go.Scatter(
                x=df['Day'],
                y=p(df['Day']),
                mode='lines',
                name=f'Trend ({z[0]:.2f} pts/day)',
                line=dict(color='red', width=2, dash='dash')
            ))

            fig.update_layout(
                xaxis_title="Day Since Intervention Start",
                yaxis_title="Total Symptom Score",
                height=400,
                hovermode='x unified'
            )

            st.plotly_chart(fig, use_container_width=True)

        # Symptom categories
        st.markdown("### Symptom Categories")

        # Group symptoms
        physical_symptoms = ['Headache', 'Nausea', 'Vomiting', 'BalanceProblems',
                            'Dizziness', 'Fatigue', 'Numbness/Tingling']
        cognitive_symptoms = ['FeelingMentallyFoggy', 'FeelingSlowedDown',
                             'DifficultyConcentrating', 'DifficultyRemembering']
        sensory_symptoms = ['SensitivityToLight', 'SensitivityToNoise']
        sleep_symptoms = ['Drowsiness', 'SleepingLessThanUsual',
                         'SleepingMoreThanUsual', 'TroubleFallingAsleep']
        emotional_symptoms = ['Irritability', 'Sadness', 'Nervousness',
                             'FeelingMoreEmotional']

        # Calculate category totals
        categories = {
            'Physical': df[[col for col in physical_symptoms if col in df.columns]].sum(axis=1),
            'Cognitive': df[[col for col in cognitive_symptoms if col in df.columns]].sum(axis=1),
            'Sensory': df[[col for col in sensory_symptoms if col in df.columns]].sum(axis=1),
            'Sleep': df[[col for col in sleep_symptoms if col in df.columns]].sum(axis=1),
            'Emotional': df[[col for col in emotional_symptoms if col in df.columns]].sum(axis=1)
        }

        fig = go.Figure()

        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
        for i, (category, values) in enumerate(categories.items()):
            fig.add_trace(go.Scatter(
                x=df['Day'],
                y=values,
                mode='lines+markers',
                name=category,
                line=dict(color=colors[i], width=2),
                marker=dict(size=4)
            ))

        fig.update_layout(
            xaxis_title="Day Since Intervention Start",
            yaxis_title="Category Score",
            height=400,
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )

        st.plotly_chart(fig, use_container_width=True)

        # Individual symptom heatmap
        st.markdown("### Individual Symptom Heatmap")

        symptom_cols = [col for col in LogbookLoader.SYMPTOM_COLUMNS if col in df.columns]

        # Select top varying symptoms
        symptom_variance = df[symptom_cols].var()
        top_symptoms = symptom_variance.nlargest(15).index.tolist()

        heatmap_data = df[top_symptoms].T

        fig = go.Figure(data=go.Heatmap(
            z=heatmap_data.values,
            x=df['Day'].values,
            y=top_symptoms,
            colorscale='YlOrRd',
            colorbar=dict(title="Severity"),
            hovertemplate='Day: %{x}<br>Symptom: %{y}<br>Severity: %{z}<extra></extra>'
        ))

        fig.update_layout(
            xaxis_title="Day Since Intervention Start",
            yaxis_title="Symptom",
            height=600
        )

        st.plotly_chart(fig, use_container_width=True)

    # ===== TAB 2: Group Comparison =====
    with tab2:
        st.markdown("### All Participants - Total Symptom Burden")

        # Calculate group-level statistics
        all_sum_scores = []
        participant_changes = []

        for participant, df in all_data.items():
            all_sum_scores.extend(df['Sum'].tolist())

            # Calculate pre-post change for this participant
            if len(df) >= 14:  # Need at least 2 weeks
                baseline = df['Sum'].iloc[:7].mean()
                final = df['Sum'].iloc[-7:].mean()
                change = final - baseline
                participant_changes.append(change)

        # Display group burden metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Group Mean Burden", f"{np.mean(all_sum_scores):.1f}")

        with col2:
            st.metric("Group Std Dev", f"{np.std(all_sum_scores):.1f}")

        with col3:
            if participant_changes:
                mean_change = np.mean(participant_changes)
                st.metric("Mean Pre-Post Change", f"{mean_change:+.1f}")
            else:
                st.metric("Mean Pre-Post Change", "N/A")

        with col4:
            st.metric("Participants Tracked", len(all_data))

        st.markdown("---")

        fig = go.Figure()

        # Add individual participant traces
        for participant, df in all_data.items():
            fig.add_trace(go.Scatter(
                x=df['Day'],
                y=df['Sum'],
                mode='lines',
                name=participant,
                line=dict(width=2),
                opacity=0.6,
                legendgroup='participants',
                legendgrouptitle_text='Participants'
            ))

        # Calculate and add group mean line
        max_days = max(df['Day'].max() for df in all_data.values())
        group_mean_data = []
        group_sem_data = []
        days = []

        for day in range(1, int(max_days) + 1):
            day_values = []
            for df in all_data.values():
                day_data = df[df['Day'] == day]
                if not day_data.empty:
                    day_values.append(day_data['Sum'].values[0])

            if day_values:
                days.append(day)
                group_mean_data.append(np.mean(day_values))
                group_sem_data.append(np.std(day_values) / np.sqrt(len(day_values)))

        # Add group mean line
        fig.add_trace(go.Scatter(
            x=days,
            y=group_mean_data,
            mode='lines',
            name='Group Mean',
            line=dict(color='black', width=4),
            legendgroup='group',
            legendgrouptitle_text='Group Statistics'
        ))

        # Add SEM shading
        upper_bound = [m + s for m, s in zip(group_mean_data, group_sem_data)]
        lower_bound = [m - s for m, s in zip(group_mean_data, group_sem_data)]

        fig.add_trace(go.Scatter(
            x=days + days[::-1],
            y=upper_bound + lower_bound[::-1],
            fill='toself',
            fillcolor='rgba(0,0,0,0.2)',
            line=dict(color='rgba(255,255,255,0)'),
            name='±SEM',
            showlegend=True,
            legendgroup='group'
        ))

        # Add trend line for group mean
        z = np.polyfit(days, group_mean_data, 1)
        p = np.poly1d(z)
        fig.add_trace(go.Scatter(
            x=days,
            y=p(days),
            mode='lines',
            name=f'Trend ({z[0]:.2f} pts/day)',
            line=dict(color='red', width=3, dash='dash'),
            legendgroup='group'
        ))

        fig.update_layout(
            xaxis_title="Day Since Intervention Start",
            yaxis_title="Total Symptom Score",
            height=500,
            hovermode='x unified'
        )

        st.plotly_chart(fig, use_container_width=True)

        # Baseline vs Final comparison
        st.markdown("### Baseline vs Final Week Comparison")

        col1, col2 = st.columns(2)

        with col1:
            # Bar chart
            baseline_scores = []
            final_scores = []
            labels = []

            for participant, df in all_data.items():
                baseline = df['Sum'].iloc[:7].mean()
                final = df['Sum'].iloc[-7:].mean()
                baseline_scores.append(baseline)
                final_scores.append(final)
                labels.append(participant)

            fig = go.Figure()

            fig.add_trace(go.Bar(
                x=labels,
                y=baseline_scores,
                name='Baseline (Week 1)',
                marker_color='lightblue'
            ))

            fig.add_trace(go.Bar(
                x=labels,
                y=final_scores,
                name='Final (Last Week)',
                marker_color='darkblue'
            ))

            fig.update_layout(
                xaxis_title="Participant",
                yaxis_title="Mean Symptom Score",
                height=400,
                barmode='group'
            )

            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Percent change
            pct_changes = []
            for i, participant in enumerate(labels):
                change = ((final_scores[i] - baseline_scores[i]) / baseline_scores[i] * 100) if baseline_scores[i] > 0 else 0
                pct_changes.append(change)

            colors_bar = ['green' if x < 0 else 'red' for x in pct_changes]

            fig = go.Figure()

            fig.add_trace(go.Bar(
                x=labels,
                y=pct_changes,
                marker_color=colors_bar,
                text=[f"{x:.1f}%" for x in pct_changes],
                textposition='outside'
            ))

            fig.update_layout(
                xaxis_title="Participant",
                yaxis_title="% Change in Symptoms",
                height=400
            )

            fig.add_hline(y=0, line_dash="dash", line_color="black")

            st.plotly_chart(fig, use_container_width=True)

        # Summary table
        st.markdown("### Summary Statistics")

        summary_data = []
        for participant, df in all_data.items():
            baseline = df['Sum'].iloc[:7].mean()
            final = df['Sum'].iloc[-7:].mean()

            summary_data.append({
                'Participant': participant,
                'Days Tracked': len(df),
                'Baseline Mean': f"{baseline:.1f}",
                'Final Mean': f"{final:.1f}",
                'Change': f"{final - baseline:+.1f}",
                '% Change': f"{((final - baseline) / baseline * 100) if baseline > 0 else 0:+.1f}%"
            })

        summary_df = pd.DataFrame(summary_data)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        # Group symptom heatmap
        st.markdown("### Group Symptom Heatmap")
        st.markdown("*Average symptom severity across all participants over time*")

        # Align all participants to common day grid
        max_days = max(df['Day'].max() for df in all_data.values())

        # Get all symptom columns
        all_symptom_cols = LogbookLoader.SYMPTOM_COLUMNS

        # Select which symptoms to show
        symptom_selection = st.multiselect(
            "Select symptoms to display (or leave blank for all 21 symptoms):",
            all_symptom_cols,
            default=[],
            key='group_symptom_select'
        )

        # Show all symptoms if no selection
        if not symptom_selection:
            symptom_selection = all_symptom_cols

        # Build heatmap data: symptoms x days, averaged across participants
        heatmap_data = []
        symptom_labels = []

        for symptom in symptom_selection:
            day_values = []
            for day in range(1, int(max_days) + 1):
                # Get all participant values for this day and symptom
                values = []
                for df in all_data.values():
                    if symptom in df.columns:
                        day_data = df[df['Day'] == day]
                        if not day_data.empty:
                            val = day_data[symptom].values[0]
                            if not pd.isna(val):
                                values.append(val)

                # Average across participants
                if values:
                    day_values.append(np.mean(values))
                else:
                    day_values.append(np.nan)

            heatmap_data.append(day_values)
            symptom_labels.append(symptom)

        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=heatmap_data,
            x=list(range(1, int(max_days) + 1)),
            y=symptom_labels,
            colorscale='YlOrRd',
            colorbar=dict(title="Mean<br>Severity"),
            hovertemplate='Day: %{x}<br>Symptom: %{y}<br>Mean Severity: %{z:.2f}<extra></extra>',
            zmin=0,
            zmax=6
        ))

        fig.update_layout(
            xaxis_title="Day Since Intervention Start",
            yaxis_title="Symptom",
            height=max(400, len(symptom_labels) * 25),
            xaxis=dict(side='bottom')
        )

        st.plotly_chart(fig, use_container_width=True)

        # Add note about data
        st.info(f"""
        **Heatmap Details:**
        - Shows average symptom severity across all {len(all_data)} participants
        - Each cell represents the mean severity for that symptom on that day
        - White/missing cells indicate no data available for that day
        - Color intensity: 0 (no symptom) to 6 (severe)
        """)

        # Category Heatmap
        st.markdown("### Symptom Category Heatmap")
        st.markdown("*Average category scores across all participants over time*")

        # Define symptom categories
        category_definitions = {
            'Physical': ['Headache', 'Nausea', 'Vomiting', 'BalanceProblems',
                        'Dizziness', 'Fatigue', 'Numbness/Tingling'],
            'Cognitive': ['FeelingMentallyFoggy', 'FeelingSlowedDown',
                         'DifficultyConcentrating', 'DifficultyRemembering'],
            'Sensory': ['SensitivityToLight', 'SensitivityToNoise'],
            'Sleep': ['Drowsiness', 'SleepingLessThanUsual',
                     'SleepingMoreThanUsual', 'TroubleFallingAsleep'],
            'Emotional': ['Irritability', 'Sadness', 'Nervousness',
                         'FeelingMoreEmotional']
        }

        # Build category heatmap data
        category_heatmap_data = []
        category_labels = []

        for category, symptoms in category_definitions.items():
            day_values = []
            for day in range(1, int(max_days) + 1):
                # Get all participant values for this day and category
                category_sums = []
                for df in all_data.values():
                    day_data = df[df['Day'] == day]
                    if not day_data.empty:
                        # Sum all symptoms in this category for this participant on this day
                        available_symptoms = [s for s in symptoms if s in df.columns]
                        if available_symptoms:
                            cat_sum = day_data[available_symptoms].sum(axis=1).values[0]
                            if not pd.isna(cat_sum):
                                category_sums.append(cat_sum)

                # Average across participants
                if category_sums:
                    day_values.append(np.mean(category_sums))
                else:
                    day_values.append(np.nan)

            category_heatmap_data.append(day_values)
            category_labels.append(category)

        # Create category heatmap
        fig_cat = go.Figure(data=go.Heatmap(
            z=category_heatmap_data,
            x=list(range(1, int(max_days) + 1)),
            y=category_labels,
            colorscale='RdYlGn_r',  # Reversed so red is high symptoms
            colorbar=dict(title="Mean<br>Category<br>Score"),
            hovertemplate='Day: %{x}<br>Category: %{y}<br>Mean Score: %{z:.2f}<extra></extra>'
        ))

        fig_cat.update_layout(
            xaxis_title="Day Since Intervention Start",
            yaxis_title="Symptom Category",
            height=350
        )

        st.plotly_chart(fig_cat, use_container_width=True)

        st.info("""
        **Category Heatmap Details:**
        - Shows sum of symptoms within each category, averaged across participants
        - Categories combine related symptoms (e.g., Physical = Headache + Nausea + Dizziness + etc.)
        - Provides a higher-level view of symptom patterns
        """)


if __name__ == '__main__':
    show()
