"""
Cache management utilities for Streamlit app
Provides consistent caching controls across all analysis pages
"""
import streamlit as st
from datetime import datetime


def add_cache_controls():
    """
    Add cache control UI to sidebar
    Shows cache status and clear button
    """
    with st.sidebar:
        st.markdown("---")
        st.subheader("⚡ Cache Controls")

        # Cache info
        st.caption("📦 Analysis results are cached for 1 hour")
        st.caption("🔄 Cache clears automatically after TTL expires")

        # Clear cache button
        if st.button("🗑️ Clear All Caches", help="Clear cached analysis results and force re-computation"):
            st.cache_data.clear()
            st.success("✅ Cache cleared!")
            st.info("Results will be recomputed on next analysis")

        # Optional: Show last cache clear time
        if 'last_cache_clear' not in st.session_state:
            st.session_state['last_cache_clear'] = None

        if st.session_state['last_cache_clear']:
            st.caption(f"Last cleared: {st.session_state['last_cache_clear']}")


def get_cache_decorator():
    """
    Returns the standard cache decorator with consistent settings
    Use this for all analysis functions

    Example:
        @get_cache_decorator()
        def my_analysis_function(participant, session):
            # ... expensive computation
            return results
    """
    return st.cache_data(ttl=3600)  # 1 hour TTL


# Cache configuration constants
CACHE_TTL_SECONDS = 3600  # 1 hour
CACHE_TTL_DESCRIPTION = "1 hour"
