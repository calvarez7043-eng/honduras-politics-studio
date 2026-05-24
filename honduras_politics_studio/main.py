"""
╔══════════════════════════════════════════════════════════════╗
║          HONDURAS POLITICS AI STUDIO                         ║
║          Sistema de Automatización YouTube para              ║
║          Bloggers Políticos Hondureños                       ║
╚══════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import sqlite3
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime

# ── Agregar raíz del proyecto al path ─────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

# ── Cargar variables de entorno ───────────────────────────────
load_dotenv()

# ── Configuración de la página ────────────────────────────────
st.set_page_config(
    page_title="Honduras Politics AI Studio",
    page_icon="🇭🇳",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/tu-usuario/honduras-politics-ai",
        "Report a bug": "https://github.com/tu-usuario/honduras-politics-ai/issues",
        "About": "Honduras Politics AI Studio v2.0 — Automatización YouTube para bloggers políticos."
    }
)

# ── Importaciones internas ────────────────────────────────────
from database.db_manager import DatabaseManager
from utils.scheduler import start_scheduler
from utils.session_state import init_session_state
from components.sidebar import render_sidebar
from components.header import render_header

# ── CSS Global ────────────────────────────────────────────────
def load_global_css():
    st.markdown("""
    <style>
    /* ─── Google Fonts ─────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,600;0,9..40,700;1,9..40,400&family=JetBrains+Mono:wght@400;600&display=swap');

    /* ─── Variables de diseño ───────────────────────────── */
    :root {
        --bg-primary:    #0a0c10;
        --bg-secondary:  #111318;
        --bg-card:       #161a22;
        --bg-card-hover: #1c2130;
        --accent-blue:   #3b82f6;
        --accent-red:    #ef4444;
        --accent-gold:   #f59e0b;
        --accent-green:  #22c55e;
        --text-primary:  #f1f5f9;
        --text-secondary:#94a3b8;
        --text-muted:    #475569;
        --border:        rgba(255,255,255,0.07);
        --border-accent: rgba(59,130,246,0.4);
        --gradient-hero: linear-gradient(135deg, #1e3a5f 0%, #0f172a 50%, #1a1035 100%);
        --font-display:  'Bebas Neue', sans-serif;
        --font-body:     'DM Sans', sans-serif;
        --font-mono:     'JetBrains Mono', monospace;
        --shadow-card:   0 4px 24px rgba(0,0,0,0.4);
        --shadow-glow:   0 0 30px rgba(59,130,246,0.15);
        --radius:        12px;
        --radius-sm:     8px;
    }

    /* ─── Reset global ──────────────────────────────────── */
    html, body, .stApp {
        background-color: var(--bg-primary) !important;
        color: var(--text-primary) !important;
        font-family: var(--font-body) !important;
    }

    /* ─── Sidebar ───────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: var(--bg-secondary) !important;
        border-right: 1px solid var(--border) !important;
    }
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] label { color: var(--text-secondary) !important; }

    /* ─── Botones primarios ─────────────────────────────── */
    .stButton > button {
        background: var(--accent-blue) !important;
        color: white !important;
        border: none !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em !important;
        transition: all 0.2s ease !important;
        padding: 0.5rem 1.2rem !important;
    }
    .stButton > button:hover {
        background: #2563eb !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 20px rgba(59,130,246,0.35) !important;
    }

    /* ─── Inputs ────────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div > div {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        color: var(--text-primary) !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--accent-blue) !important;
        box-shadow: 0 0 0 2px rgba(59,130,246,0.2) !important;
    }

    /* ─── Métricas / KPI cards ──────────────────────────── */
    [data-testid="stMetric"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        padding: 1rem 1.25rem !important;
        box-shadow: var(--shadow-card) !important;
    }
    [data-testid="stMetricLabel"] { color: var(--text-secondary) !important; }
    [data-testid="stMetricValue"] { color: var(--text-primary) !important; font-weight: 700 !important; }

    /* ─── Expanders ─────────────────────────────────────── */
    details {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        padding: 0.25rem !important;
    }

    /* ─── Tabs ──────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--bg-secondary) !important;
        border-radius: var(--radius) !important;
        gap: 4px !important;
        padding: 4px !important;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: var(--text-secondary) !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
        font-weight: 600 !important;
    }
    .stTabs [aria-selected="true"] {
        background: var(--accent-blue) !important;
        color: white !important;
    }

    /* ─── Divisores ─────────────────────────────────────── */
    hr { border-color: var(--border) !important; margin: 1.5rem 0 !important; }

    /* ─── Scrollbar ─────────────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: var(--bg-primary); }
    ::-webkit-scrollbar-thumb { background: var(--text-muted); border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--accent-blue); }

    /* ─── Spinner / progress ────────────────────────────── */
    .stSpinner > div { border-top-color: var(--accent-blue) !important; }

    /* ─── Código ────────────────────────────────────────── */
    code, pre { font-family: var(--font-mono) !important; }

    /* ─── Badges de estado ──────────────────────────────── */
    .badge-live   { background:#ef4444; color:white; padding:2px 8px; border-radius:99px; font-size:0.7rem; font-weight:700; letter-spacing:0.1em; }
    .badge-new    { background:#22c55e; color:white; padding:2px 8px; border-radius:99px; font-size:0.7rem; font-weight:700; }
    .badge-trend  { background:#f59e0b; color:#0a0c10; padding:2px 8px; border-radius:99px; font-size:0.7rem; font-weight:700; }
    .badge-viral  { background:#8b5cf6; color:white; padding:2px 8px; border-radius:99px; font-size:0.7rem; font-weight:700; }

    /* ─── Card de noticia ───────────────────────────────── */
    .news-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.25rem 1.5rem;
        margin-bottom: 1rem;
        transition: all 0.2s ease;
        position: relative;
        overflow: hidden;
    }
    .news-card::before {
        content: '';
        position: absolute;
        left: 0; top: 0; bottom: 0;
        width: 3px;
        background: var(--accent-blue);
        border-radius: 3px 0 0 3px;
    }
    .news-card:hover {
        border-color: var(--border-accent);
        box-shadow: var(--shadow-glow);
        transform: translateY(-2px);
    }

    /* ─── Script card ───────────────────────────────────── */
    .script-box {
        background: #0d1117;
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.5rem;
        font-family: var(--font-mono);
        font-size: 0.85rem;
        line-height: 1.8;
        color: #c9d1d9;
        white-space: pre-wrap;
        max-height: 500px;
        overflow-y: auto;
    }

    /* ─── Ocultar elementos Streamlit genéricos ─────────── */
    #MainMenu, footer, [data-testid="stToolbar"] { display: none !important; }

    /* ─── Animación de entrada ──────────────────────────── */
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(16px); }
        to   { opacity: 1; transform: translateY(0); }
    }
    .main .block-container { animation: fadeInUp 0.4s ease forwards; }
    </style>
    """, unsafe_allow_html=True)


# ── Función principal ─────────────────────────────────────────
def main():
    load_global_css()
    init_session_state()

    # Inicializar base de datos
    db = DatabaseManager()
    db.initialize()

    # Iniciar scheduler (actualización automática cada 30 min)
    if "scheduler_started" not in st.session_state:
        start_scheduler()
        st.session_state.scheduler_started = True

    # Renderizar sidebar
    page = render_sidebar()

    # Renderizar header
    render_header()

    # ── Router de páginas ──────────────────────────────────
    if page == "dashboard":
        from pages.dashboard import render_dashboard
        render_dashboard(db)

    elif page == "noticias":
        from pages.news_feed import render_news_feed
        render_news_feed(db)

    elif page == "estudio":
        from pages.content_studio import render_content_studio
        render_content_studio(db)

    elif page == "proyectos":
        from pages.projects import render_projects
        render_projects(db)

    elif page == "shorts":
        from pages.shorts_generator import render_shorts
        render_shorts(db)

    elif page == "youtube":
        from pages.youtube_publisher import render_youtube
        render_youtube(db)

    elif page == "competencia":
        from pages.competition import render_competition
        render_competition(db)

    elif page == "configuracion":
        from pages.settings import render_settings
        render_settings()


if __name__ == "__main__":
    main()
