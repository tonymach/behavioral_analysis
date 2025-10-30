"""
3D Movement Tracking page - Spatial visualization of HMD and controller paths
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.unified_loader import UnifiedDataLoader
from utils.cache_manager import add_cache_controls


def extract_positions(events, position_key='HMDPos'):
    """
    Extract position data from Type 9 (DeviceStats) events.
    Returns list of (x, y, z, time) tuples.
    """
    positions = []

    for event in events:
        if event.get('Type') == 9:  # DEVICE_STATS
            data = event.get('Data', {})
            pos = data.get(position_key)

            if pos and isinstance(pos, dict):
                x = pos.get('x', 0)
                y = pos.get('y', 0)
                z = pos.get('z', 0)
                time = event.get('RelativeTime', 0)

                positions.append((x, y, z, time))

    return positions


def show():
    """Display 3D movement tracking page"""

    try:
        st.markdown('<p class="main-header">🎮 3D Movement Tracking</p>', unsafe_allow_html=True)
        st.markdown('<p class="sub-header">Spatial visualization of HMD and controller paths</p>', unsafe_allow_html=True)

        # Add cache controls
        add_cache_controls()

        st.info("""
        **Visualize participant movement in 3D space:**
        - Track headset (HMD) position throughout sessions
        - Track controller position for hand movements
        - Overlay multiple sessions to see pattern evolution
        - Color-coded by time progression
        """)

        # Participant and session selection
        participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']

    except Exception as e:
        st.error(f"Error initializing page: {e}")
        import traceback
        st.code(traceback.format_exc())
        return

    col1, col2 = st.columns([2, 2])

    with col1:
        selected_participant = st.selectbox(
            "Select Participant:",
            participants,
            key='movement_participant_selector'
        )

    loader = UnifiedDataLoader()
    sessions = loader.get_sessions(selected_participant)

    with col2:
        session_mode = st.radio(
            "Display Mode:",
            ["Single Session", "Multiple Sessions (Overlay)"],
            key='session_mode'
        )

    # Session selection based on mode
    if session_mode == "Single Session":
        selected_sessions = [st.selectbox(
            "Select Session:",
            sessions,
            key='single_session_selector'
        )]
    else:
        selected_sessions = st.multiselect(
            "Select Sessions to Overlay:",
            sessions,
            default=sessions[:3] if len(sessions) >= 3 else sessions,
            key='multi_session_selector'
        )

    if not selected_sessions:
        st.warning("Please select at least one session")
        return

    # Device selection
    device_type = st.radio(
        "Device to Track:",
        ["HMD (Headset)", "Controller", "Both (Side-by-Side)", "Both (Same Space)"],
        horizontal=True,
        key='device_selector'
    )

    st.markdown("---")

    # Load and visualize data
    with st.spinner('Loading movement data...'):

        # Create 3D plots
        if device_type == "Both (Side-by-Side)":
            fig = make_subplots(
                rows=1, cols=2,
                specs=[[{'type': 'scatter3d'}, {'type': 'scatter3d'}]],
                subplot_titles=('HMD Movement', 'Controller Movement')
            )
            plot_side_by_side = True
            plot_same_space = False
        elif device_type == "Both (Same Space)":
            fig = go.Figure()
            plot_side_by_side = False
            plot_same_space = True
        else:
            fig = go.Figure()
            plot_side_by_side = False
            plot_same_space = False

        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2']

        for idx, session in enumerate(selected_sessions):
            events = loader.load_events(selected_participant, session)

            if not events:
                st.warning(f"No data for {session}")
                continue

            # Extract positions
            if device_type in ["HMD (Headset)", "Both (Side-by-Side)", "Both (Same Space)"]:
                hmd_positions = extract_positions(events, 'HMDPos')

                if hmd_positions:
                    x, y, z, times = zip(*hmd_positions)

                    # Subsample for performance (every 10th point)
                    step = max(1, len(x) // 5000)
                    x = x[::step]
                    y = y[::step]
                    z = z[::step]
                    times = times[::step]

                    trace = go.Scatter3d(
                        x=x,
                        y=y,
                        z=z,
                        mode='lines+markers',
                        name=f'{session} (HMD)',
                        line=dict(color=colors[idx % len(colors)], width=2),
                        marker=dict(
                            size=2,
                            color=times,
                            colorscale='Viridis',
                            showscale=(idx == 0 and not plot_same_space),
                            colorbar=dict(title='Time (s)', x=1.15) if idx == 0 and not plot_same_space else None
                        ),
                        hovertemplate='<b>%{text}</b><br>X: %{x:.2f}m<br>Y: %{y:.2f}m<br>Z: %{z:.2f}m<br>Time: %{marker.color:.1f}s',
                        text=[session] * len(x)
                    )

                    if plot_side_by_side:
                        fig.add_trace(trace, row=1, col=1)
                    else:
                        fig.add_trace(trace)

            if device_type in ["Controller", "Both (Side-by-Side)", "Both (Same Space)"]:
                controller_positions = extract_positions(events, 'DevicePos')

                if controller_positions:
                    x, y, z, times = zip(*controller_positions)

                    # Subsample for performance
                    step = max(1, len(x) // 5000)
                    x = x[::step]
                    y = y[::step]
                    z = z[::step]
                    times = times[::step]

                    trace = go.Scatter3d(
                        x=x,
                        y=y,
                        z=z,
                        mode='lines+markers',
                        name=f'{session} (Controller)',
                        line=dict(color=colors[idx % len(colors)], width=2, dash='dash'),
                        marker=dict(
                            size=2,
                            color=times,
                            colorscale='Plasma',
                            showscale=(idx == 0 and not plot_side_by_side and not plot_same_space),
                            colorbar=dict(title='Time (s)', x=1.15) if idx == 0 and not plot_side_by_side and not plot_same_space else None
                        ),
                        hovertemplate='<b>%{text}</b><br>X: %{x:.2f}m<br>Y: %{y:.2f}m<br>Z: %{z:.2f}m<br>Time: %{marker.color:.1f}s',
                        text=[session] * len(x)
                    )

                    if plot_side_by_side:
                        fig.add_trace(trace, row=1, col=2)
                    else:
                        fig.add_trace(trace)

        # Update layout
        camera = dict(
            eye=dict(x=1.5, y=1.5, z=1.5)
        )

        if plot_side_by_side:
            fig.update_scenes(
                xaxis_title="X (meters)",
                yaxis_title="Y (meters)",
                zaxis_title="Z (meters)",
                camera=camera
            )
            fig.update_layout(height=700)
        else:
            fig.update_layout(
                scene=dict(
                    xaxis_title="X (meters)",
                    yaxis_title="Y (meters)",
                    zaxis_title="Z (meters)",
                    camera=camera
                ),
                height=700
            )

        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Movement statistics
    st.subheader("📊 Movement Statistics")

    if len(selected_sessions) == 1:
        session = selected_sessions[0]
        events = loader.load_events(selected_participant, session)

        col1, col2, col3 = st.columns(3)

        # HMD stats
        hmd_positions = extract_positions(events, 'HMDPos')
        if hmd_positions:
            x, y, z, times = zip(*hmd_positions)

            # Calculate total distance traveled
            total_dist = sum(
                ((x[i+1]-x[i])**2 + (y[i+1]-y[i])**2 + (z[i+1]-z[i])**2)**0.5
                for i in range(len(x)-1)
            )

            with col1:
                st.metric("HMD Total Distance", f"{total_dist:.2f} m")
                st.metric("HMD Avg Height", f"{sum(y)/len(y):.2f} m")

        # Controller stats
        controller_positions = extract_positions(events, 'DevicePos')
        if controller_positions:
            x, y, z, times = zip(*controller_positions)

            total_dist = sum(
                ((x[i+1]-x[i])**2 + (y[i+1]-y[i])**2 + (z[i+1]-z[i])**2)**0.5
                for i in range(len(x)-1)
            )

            with col2:
                st.metric("Controller Total Distance", f"{total_dist:.2f} m")
                st.metric("Controller Avg Height", f"{sum(y)/len(y):.2f} m")

        with col3:
            st.metric("Session Duration", f"{times[-1]:.1f} s")
            st.metric("Position Samples", len(hmd_positions))

    # Tips
    with st.expander("💡 Interaction Tips"):
        st.markdown("""
        **How to interact with 3D plots:**
        - **Rotate:** Click and drag
        - **Zoom:** Scroll or pinch
        - **Pan:** Right-click and drag (or Shift + drag)
        - **Reset view:** Double-click
        - **Hover:** See exact coordinates and time

        **What to look for:**
        - **Circular patterns:** Walking around the play area
        - **Height changes:** Bending/reaching for tasks
        - **Clustering:** Time spent in specific locations
        - **Path evolution:** Compare early vs late sessions for efficiency
        """)
