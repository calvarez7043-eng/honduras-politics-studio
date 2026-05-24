"""
components/header.py — Header superior de la aplicación.
"""
import streamlit as st
from datetime import datetime


PAGE_TITLES = {
    "dashboard":    ("📊 Dashboard",            "Resumen general del sistema"),
    "noticias":     ("📰 Feed de Noticias",      "Noticias en tiempo real de Honduras"),
    "estudio":      ("🎬 Estudio de Contenido",  "Genera guiones, títulos y descripciones"),
    "proyectos":    ("📁 Proyectos",             "Organiza tus videos multi-noticia"),
    "shorts":       ("⚡ Generador de Shorts",   "Crea Shorts automáticamente"),
    "youtube":      ("▶️  YouTube Publisher",     "Sube y programa tus videos"),
    "competencia":  ("🔍 Análisis de Competencia","Monitorea otros canales hondureños"),
    "configuracion":("⚙️  Configuración",         "API keys y preferencias"),
}


def render_header():
    page = st.session_state.get("current_page", "dashboard")
    title, subtitle = PAGE_TITLES.get(page, ("Honduras Politics AI Studio", ""))
    now = datetime.now().strftime("%d %b %Y — %H:%M")

    st.markdown(f"""
    <div style="
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.5rem 0 1.5rem;
        border-bottom: 1px solid rgba(255,255,255,0.07);
        margin-bottom: 1.5rem;
    ">
        <div>
            <h1 style="
                font-family: 'Bebas Neue', sans-serif;
                font-size: 2rem;
                letter-spacing: 0.05em;
                color: #f1f5f9;
                margin: 0;
                line-height: 1;
            ">{title}</h1>
            <p style="
                color: #475569;
                margin: 0.25rem 0 0;
                font-size: 0.85rem;
                font-family: 'DM Sans', sans-serif;
            ">{subtitle}</p>
        </div>
        <div style="text-align:right">
            <div style="
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.75rem;
                color: #475569;
            ">{now}</div>
            <div style="
                font-size: 0.7rem;
                color: #3b82f6;
                margin-top: 2px;
                font-family: 'JetBrains Mono', monospace;
            ">🟢 SISTEMA ACTIVO</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
