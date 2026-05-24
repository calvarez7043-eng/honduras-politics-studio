"""
components/sidebar.py — Sidebar de navegación principal.
"""
import streamlit as st
from datetime import datetime


NAV_ITEMS = [
    ("dashboard",    "📊", "Dashboard"),
    ("noticias",     "📰", "Noticias"),
    ("estudio",      "🎬", "Estudio de Contenido"),
    ("proyectos",    "📁", "Proyectos"),
    ("shorts",       "⚡", "Shorts Automático"),
    ("youtube",      "▶️",  "Publicar en YouTube"),
    ("competencia",  "🔍", "Análisis Competencia"),
    ("configuracion","⚙️",  "Configuración"),
]


def render_sidebar() -> str:
    """Renderizar sidebar y retornar página seleccionada."""
    with st.sidebar:
        # ── Logo / Branding ───────────────────────────────────
        st.markdown("""
        <div style="
            text-align: center;
            padding: 1.5rem 0 1rem;
            border-bottom: 1px solid rgba(255,255,255,0.07);
            margin-bottom: 1.5rem;
        ">
            <div style="font-size:2.5rem; margin-bottom:0.25rem;">🇭🇳</div>
            <div style="
                font-family: 'Bebas Neue', sans-serif;
                font-size: 1.1rem;
                letter-spacing: 0.15em;
                color: #f1f5f9;
                line-height: 1.2;
            ">HONDURAS POLITICS</div>
            <div style="
                font-family: 'Bebas Neue', sans-serif;
                font-size: 0.85rem;
                letter-spacing: 0.2em;
                color: #3b82f6;
            ">AI STUDIO</div>
            <div style="
                font-size:0.65rem;
                color:#475569;
                margin-top:0.5rem;
                font-family: 'JetBrains Mono', monospace;
            ">v2.0 — PRO</div>
        </div>
        """, unsafe_allow_html=True)

        # ── Navegación ────────────────────────────────────────
        if "current_page" not in st.session_state:
            st.session_state.current_page = "dashboard"

        for page_id, icon, label in NAV_ITEMS:
            is_active = st.session_state.current_page == page_id
            btn_style = """
                background: rgba(59,130,246,0.15) !important;
                border-left: 3px solid #3b82f6 !important;
                color: #f1f5f9 !important;
            """ if is_active else ""

            col1, col2 = st.columns([1, 4])
            with col1:
                st.markdown(f"<span style='font-size:1.2rem'>{icon}</span>", unsafe_allow_html=True)
            with col2:
                if st.button(
                    label,
                    key=f"nav_{page_id}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state.current_page = page_id
                    st.rerun()

        # ── Estado del sistema ────────────────────────────────
        st.markdown("<hr style='margin:1.5rem 0 1rem'>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.75rem; color:#475569; font-family:'JetBrains Mono',monospace;">
            ESTADO DEL SISTEMA
        </div>
        """, unsafe_allow_html=True)

        import os
        # Indicadores de API keys
        apis = [
            ("OpenAI",   bool(os.getenv("OPENAI_API_KEY"))),
            ("Anthropic",bool(os.getenv("ANTHROPIC_API_KEY"))),
            ("NewsAPI",  bool(os.getenv("NEWSAPI_KEY"))),
            ("YouTube",  bool(os.getenv("YOUTUBE_CLIENT_ID"))),
            ("Pexels",   bool(os.getenv("PEXELS_API_KEY"))),
        ]
        for name, connected in apis:
            color  = "#22c55e" if connected else "#ef4444"
            status = "●" if connected else "○"
            st.markdown(
                f"<div style='font-size:0.72rem; color:#94a3b8; margin:2px 0'>"
                f"<span style='color:{color}'>{status}</span> {name}</div>",
                unsafe_allow_html=True,
            )

        # ── Hora de actualización ────────────────────────────
        now = datetime.now().strftime("%H:%M:%S")
        last = st.session_state.get("last_scrape", "Nunca")
        if isinstance(last, datetime):
            last = last.strftime("%H:%M")

        st.markdown(f"""
        <div style="
            font-size:0.65rem;
            color:#475569;
            margin-top:1rem;
            font-family:'JetBrains Mono',monospace;
        ">
            Ahora: {now}<br>
            Último scrape: {last}
        </div>
        """, unsafe_allow_html=True)

        # ── Botón de actualización manual ────────────────────
        st.markdown("<div style='margin-top:0.75rem'>", unsafe_allow_html=True)
        if st.button("🔄 Actualizar Noticias", use_container_width=True):
            with st.spinner("Scrapeando fuentes..."):
                try:
                    from scraper import HondurasScraper
                    from database.db_manager import DatabaseManager
                    scraper = HondurasScraper(newsapi_key=os.getenv("NEWSAPI_KEY", ""))
                    articles = scraper.scrape_all()
                    db = DatabaseManager()
                    inserted = db.save_news(articles)
                    st.session_state.last_scrape = datetime.now()
                    st.success(f"✓ {inserted} noticias nuevas")
                except Exception as e:
                    st.error(f"Error: {e}")
        st.markdown("</div>", unsafe_allow_html=True)

    return st.session_state.get("current_page", "dashboard")
