"""
Neuroimaging Summary - Quick overview of DTI and Cortical Thickness findings
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import config

def show():
    st.title("🧠 Neuroimaging Summary")
    st.markdown("**DTI White Matter Tracts & Cortical Thickness Changes**")

    # Participant filter
    participant_filter = st.sidebar.multiselect(
        "Filter by Participant",
        options=['FAR1', 'FAR3', 'FAR4'],
        default=['FAR1', 'FAR3'],
        help="Default: FAR1 & FAR3 (responders). FAR4 was non-responder."
    )

    st.sidebar.markdown("---")
    st.sidebar.info("💡 **Default excludes FAR4** (non-responder in DTI). She showed qualitative improvement but widespread white matter degradation.")

    # ========================================================================
    # DTI SECTION
    # ========================================================================
    st.header("📊 DTI White Matter Tract Changes")

    # Load DTI data
    dti_path = config.PROJECT_ROOT / 'data' / 'clinical' / 'dti_tracula_comprehensive_wide.csv'
    dti_df = pd.read_csv(dti_path)
    dti_df = dti_df[dti_df['participant_id'].isin(participant_filter)]

    if dti_df.empty:
        st.warning("No DTI data for selected participants")
    else:
        # Define network groupings
        tract_networks = {
            'CON (Cingulo-Opercular)': ['lh.cbd', 'rh.cbd', 'lh.cbv', 'rh.cbv', 'lh.atr', 'rh.atr', 'lh.uf', 'rh.uf'],
            'Motor Control': ['lh.cst', 'rh.cst', 'mcp'],
            'Attention (SLF)': ['lh.slf1', 'rh.slf1', 'lh.slf2', 'rh.slf2', 'lh.slf3', 'rh.slf3'],
            'Visual Processing': ['lh.ilf', 'rh.ilf', 'lh.or', 'rh.or'],
            'Memory (Limbic)': ['lh.fx', 'rh.fx', 'lh.emc', 'rh.emc'],
            'Language/Auditory': ['lh.af', 'rh.af', 'lh.ar', 'rh.ar', 'lh.fat', 'rh.fat', 'lh.mlf', 'rh.mlf'],
            'Corpus Callosum': ['cc.genu', 'cc.rostrum', 'cc.bodyc', 'cc.bodypf', 'cc.bodypm', 'cc.bodyp', 'cc.bodyt', 'cc.splenium']
        }

        # Calculate network averages
        network_data = []
        for network, tracts in tract_networks.items():
            network_tracts = dti_df[dti_df['tract'].isin(tracts)]
            if not network_tracts.empty:
                network_data.append({
                    'Network': network,
                    'FA % Change': network_tracts['FA_percent_change'].mean(),
                    'MD % Change': network_tracts['MD_percent_change'].mean(),
                    'n_tracts': len(network_tracts)
                })

        network_df = pd.DataFrame(network_data).sort_values('FA % Change', ascending=False)

        # Create bar chart
        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=network_df['Network'],
            y=network_df['FA % Change'],
            name='FA Change',
            marker_color='steelblue',
            text=network_df['FA % Change'].apply(lambda x: f"{x:+.1f}%"),
            textposition='outside'
        ))

        fig.update_layout(
            title=f"Network-Level FA Changes ({', '.join(participant_filter)})",
            xaxis_title="Network",
            yaxis_title="% Change",
            height=500,
            showlegend=False
        )

        fig.add_hline(y=0, line_dash="dash", line_color="gray")

        st.plotly_chart(fig, use_container_width=True)

        # Network summary table
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("✅ Top Improved Networks")
            top_improved = network_df.nlargest(3, 'FA % Change')[['Network', 'FA % Change', 'MD % Change']]
            for _, row in top_improved.iterrows():
                st.metric(
                    row['Network'],
                    f"{row['FA % Change']:+.1f}% FA",
                    f"{row['MD % Change']:+.1f}% MD"
                )

        with col2:
            st.subheader("⚠️ Top Degraded Networks")
            top_degraded = network_df.nsmallest(3, 'FA % Change')[['Network', 'FA % Change', 'MD % Change']]
            for _, row in top_degraded.iterrows():
                st.metric(
                    row['Network'],
                    f"{row['FA % Change']:+.1f}% FA",
                    f"{row['MD % Change']:+.1f}% MD",
                    delta_color="inverse"
                )

        # CON Network Detail
        with st.expander("🔍 CON Network Tract Details"):
            con_tracts = dti_df[dti_df['tract'].isin(tract_networks['CON (Cingulo-Opercular)'])]

            st.markdown("**Individual CON Network Tracts:**")
            for _, row in con_tracts.iterrows():
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.text(row['tract'])
                with col2:
                    st.text(row['participant_id'])
                with col3:
                    st.metric("FA", f"{row['FA_percent_change']:+.1f}%", label_visibility="collapsed")
                with col4:
                    st.metric("MD", f"{row['MD_percent_change']:+.1f}%", label_visibility="collapsed")

    # ========================================================================
    # CORTICAL THICKNESS SECTION
    # ========================================================================
    st.header("🧠 Cortical Thickness Changes")

    # Load cortical thickness data
    ct_path = config.PROJECT_ROOT / 'data' / 'clinical' / 'cortical_thickness_all_wide.csv'
    ct_df = pd.read_csv(ct_path)
    ct_df = ct_df[ct_df['participant_id'].isin(participant_filter)]

    if ct_df.empty:
        st.warning("No cortical thickness data for selected participants")
    else:
        # Focus on cingulate regions
        cingulate_regions = ct_df[ct_df['region'].str.contains('cingulate', case=False)]

        if not cingulate_regions.empty:
            st.subheader("Cingulate Cortex (ACC, PCC, MCC)")

            # Calculate averages by region
            region_summary = cingulate_regions.groupby('region').agg({
                'thickness_change_mm': 'mean',
                'thickness_percent_change': 'mean'
            }).reset_index()

            region_summary = region_summary.sort_values('thickness_percent_change', ascending=False)

            # Map to readable names
            region_map = {
                'rostralanteriorcingulate': 'ACC (Rostral)',
                'caudalanteriorcingulate': 'ACC (Caudal/Dorsal)',
                'posteriorcingulate': 'PCC (Posterior)',
                'isthmuscingulate': 'Isthmus Cingulate'
            }

            region_summary['Region'] = region_summary['region'].map(region_map)

            # Create visualization
            fig2 = go.Figure()

            fig2.add_trace(go.Bar(
                x=region_summary['Region'],
                y=region_summary['thickness_percent_change'],
                marker_color=['green' if x > 0 else 'red' for x in region_summary['thickness_percent_change']],
                text=region_summary['thickness_percent_change'].apply(lambda x: f"{x:+.1f}%"),
                textposition='outside'
            ))

            fig2.update_layout(
                title=f"Cingulate Cortex Thickness Changes ({', '.join(participant_filter)})",
                xaxis_title="Region",
                yaxis_title="% Change",
                height=400,
                showlegend=False
            )

            fig2.add_hline(y=0, line_dash="dash", line_color="gray")

            st.plotly_chart(fig2, use_container_width=True)

            # Summary metrics
            col1, col2 = st.columns(2)

            with col1:
                acc_data = region_summary[region_summary['region'].str.contains('anterior')]
                avg_acc_change = acc_data['thickness_percent_change'].mean()
                st.metric(
                    "ACC Average Change",
                    f"{avg_acc_change:+.1f}%",
                    help="Anterior Cingulate Cortex - error monitoring, cognitive control"
                )

            with col2:
                pcc_data = region_summary[region_summary['region'].str.contains('posterior')]
                avg_pcc_change = pcc_data['thickness_percent_change'].mean()
                st.metric(
                    "PCC Average Change",
                    f"{avg_pcc_change:+.1f}%",
                    help="Posterior Cingulate Cortex - self-referential processing"
                )

        # All regions table
        with st.expander("📋 View All Cortical Regions"):
            # Summary by lobe
            lobe_summary = ct_df.groupby('lobe').agg({
                'thickness_change_mm': 'mean',
                'thickness_percent_change': 'mean'
            }).reset_index().sort_values('thickness_percent_change', ascending=False)

            st.markdown("**Average Changes by Lobe:**")
            st.dataframe(lobe_summary, use_container_width=True, hide_index=True)

    # ========================================================================
    # fNIRS SECTION
    # ========================================================================
    st.header("🔬 fNIRS dlPFC Activation")

    # Load fNIRS pre/post data
    fnirs_path = config.PROJECT_ROOT / 'data' / 'clinical' / 'fnirs_dlpfc_prepost.csv'
    fnirs_df = pd.read_csv(fnirs_path)
    fnirs_df = fnirs_df[fnirs_df['participant'].isin(participant_filter)]

    if fnirs_df.empty:
        st.warning("No fNIRS data for selected participants")
    else:
        st.markdown("""
        **HbO2 (oxygenated hemoglobin)** measures prefrontal cortex activation during tasks.
        - **Intervention:** intervention_01 (PRE) → intervention_final (POST)
        - **Assessment:** assessment_01 (PRE) → assessment_final (POST)
        - **Baseline:** Separate task (reference)
        """)

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Intervention Training Effect")

            # Create bar chart for intervention changes
            fig_int = go.Figure()

            fig_int.add_trace(go.Bar(
                x=fnirs_df['participant'],
                y=fnirs_df['intervention_dlpfc_hbo2_change'],
                marker_color=['green' if x > 0 else 'red' for x in fnirs_df['intervention_dlpfc_hbo2_change']],
                text=fnirs_df['intervention_dlpfc_hbo2_change'].apply(lambda x: f"{x:+.2f} μM" if pd.notna(x) else "N/A"),
                textposition='outside'
            ))

            fig_int.update_layout(
                title="dlPFC HbO2 Change (Intervention PRE→POST)",
                xaxis_title="Participant",
                yaxis_title="HbO2 Change (μM)",
                height=400,
                showlegend=False
            )

            fig_int.add_hline(y=0, line_dash="dash", line_color="gray")

            st.plotly_chart(fig_int, use_container_width=True)

            # Summary metric
            avg_int_change = fnirs_df['intervention_dlpfc_hbo2_change'].mean()
            st.metric(
                "Average Intervention Effect",
                f"{avg_int_change:+.2f} μM",
                help="Positive = increased dlPFC activation after training"
            )

        with col2:
            st.subheader("Assessment Task Effect")

            # Create bar chart for assessment changes
            fig_assess = go.Figure()

            fig_assess.add_trace(go.Bar(
                x=fnirs_df['participant'],
                y=fnirs_df['assessment_dlpfc_hbo2_change'],
                marker_color=['green' if x > 0 else 'red' for x in fnirs_df['assessment_dlpfc_hbo2_change']],
                text=fnirs_df['assessment_dlpfc_hbo2_change'].apply(lambda x: f"{x:+.2f} μM" if pd.notna(x) else "N/A"),
                textposition='outside'
            ))

            fig_assess.update_layout(
                title="dlPFC HbO2 Change (Assessment PRE→POST)",
                xaxis_title="Participant",
                yaxis_title="HbO2 Change (μM)",
                height=400,
                showlegend=False
            )

            fig_assess.add_hline(y=0, line_dash="dash", line_color="gray")

            st.plotly_chart(fig_assess, use_container_width=True)

            # Summary metric
            avg_assess_change = fnirs_df['assessment_dlpfc_hbo2_change'].mean()
            st.metric(
                "Average Assessment Effect",
                f"{avg_assess_change:+.2f} μM",
                help="Change in dlPFC activation from PRE to POST assessment"
            )

        # Lateralization analysis
        st.subheader("Hemispheric Lateralization")

        # Create scatter plot: intervention change vs lateralization
        fig_lat = go.Figure()

        fig_lat.add_trace(go.Scatter(
            x=fnirs_df['intervention_dlpfc_hbo2_change'],
            y=fnirs_df['intervention_post_lateralization'],
            mode='markers+text',
            marker=dict(size=12, color=fnirs_df['intervention_dlpfc_hbo2_change'],
                       colorscale='RdYlGn', showscale=True,
                       colorbar=dict(title="HbO2 Change (μM)")),
            text=fnirs_df['participant'],
            textposition='top center'
        ))

        fig_lat.update_layout(
            title="Intervention Effect vs Lateralization (POST)",
            xaxis_title="dlPFC HbO2 Change (μM)",
            yaxis_title="Lateralization Index (Side2-Side1)/(|Side2|+|Side1|)",
            height=400
        )

        fig_lat.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        fig_lat.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)

        st.plotly_chart(fig_lat, use_container_width=True)

        st.caption("**Lateralization Index:** Positive = Side2 dominant, Negative = Side1 dominant")

    # ========================================================================
    # KEY FINDINGS
    # ========================================================================
    st.header("💡 Key Findings")

    st.markdown(f"""
    **For selected participants: {', '.join(participant_filter)}**

    **fNIRS dlPFC Activation:**
    - 🔬 FAR1 & FAR3 show strong intervention training effects (+3.45, +1.72 μM)
    - 📊 Functional activation changes measurable across training
    - 🧠 dlPFC engagement varies by task context (baseline vs intervention vs assessment)

    **DTI White Matter:**
    - ✅ Motor Control networks show improvement (task-relevant)
    - ⚠️ CON network shows variable changes
    - 🔄 Other networks show mixed neuroplastic responses

    **Cortical Thickness:**
    - ✅ ACC (both rostral & caudal) shows thickening
    - ⚠️ PCC shows slight thinning
    - 🔄 Mixed patterns across other lobes

    **Clinical Interpretation:**
    The intervention produces **multi-modal neuroplastic effects**:
    - **Functional:** Increased dlPFC activation (fNIRS) during training
    - **Structural - White Matter:** Task-specific pathways strengthen (motor control)
    - **Structural - Gray Matter:** Cognitive control hubs adapt (ACC thickening)
    - **Individual variation:** Some networks show stress/reorganization

    **Note:** FAR4 showed qualitative clinical improvement despite widespread
    white matter degradation, suggesting alternative neural compensation strategies.
    """)


if __name__ == '__main__':
    show()
