"""
utils/session_state.py — Inicialización del estado de sesión Streamlit
"""
import streamlit as st


def init_session_state():
    defaults = {
        "selected_news":       None,
        "selected_project":    None,
        "analysis_cache":      {},
        "generated_scripts":   {},
        "generated_titles":    {},
        "news_list":           [],
        "last_scrape":         None,
        "ai_provider":         "openai",
        "script_style":        "aggressive",
        "youtube_connected":   False,
        "dark_mode":           True,
        "auto_refresh":        True,
        "current_view":        "dashboard",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val
