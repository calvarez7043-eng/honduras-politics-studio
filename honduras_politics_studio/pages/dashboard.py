"""
pages/dashboard.py — Dashboard principal con KPIs y vista rápida.
"""
import streamlit as st
from datetime import datetime
from database.db_manager import DatabaseManager


def render_dashboard(db: DatabaseManager):
    stats = db.get_stats()
    recent_news   = db.get_news(limit=8)
    recent_activity = db.get_recent_activity(limit=10)

    # ── KPIs ──────────────────────────────────────────────────
    col1, col2, col3, col4, col5 = st.columns(5)
    kpis = [
        (col1, "📰", "Noticias Totales",   stats["news"],     None),
        (col2, "📁", "Proyectos",           stats["projects"], None),
        (col3, "🎬", "Contenidos Generados",stats["content"],  None),
        (col4, "▶️",  "Videos Subidos",     stats["uploads"],  None),
        (col5, "🔥", "Fuentes Activas",
         len(stats.get("top_sources", [])), None),
    ]
    for col, icon, label, value, delta in kpis:
        with col:
            st.metric(label=f"{icon} {label}", value=f"{value:,}", delta=delta)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ── Fila principal ────────────────────────────────────────
    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.markdown("""
        <h3 style="font-family:'Bebas Neue',sans-serif; letter-spacing:0.05em; color:#f1f5f9; margin-bottom:1rem;">
        🔥 NOTICIAS RECIENTES
        </h3>
        """, unsafe_allow_html=True)

        if not recent_news:
            st.info("No hay noticias aún. Haz clic en **Actualizar Noticias** en el sidebar.")
        else:
            for article in recent_news:
                viral = article.get("viral_score") or 0
                viral_color = "#ef4444" if viral >= 8 else "#f59e0b" if viral >= 6 else "#22c55e"
                pub_time = article.get("published", "")[:10]

                st.markdown(f"""
                <div class="news-card">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.4rem;">
                        <span style="font-size:0.7rem; color:#3b82f6; font-weight:600; letter-spacing:0.05em;">
                            {article.get('source','').upper()}
                        </span>
                        <span style="font-size:0.7rem; color:#475569;">{pub_time}</span>
                    </div>
                    <div style="font-weight:600; color:#f1f5f9; margin-bottom:0.5rem; line-height:1.4;">
                        {article.get('title','')[:120]}
                    </div>
                    <div style="display:flex; gap:0.5rem; align-items:center;">
                        <span style="font-size:0.7rem; color:{viral_color}; font-weight:700;">
                            🔥 VIRAL {viral:.1f}/10
                        </span>
                        <span style="font-size:0.7rem; color:#475569;">
                            {article.get('category','').upper()}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_a, col_b = st.columns([1, 1])
                with col_a:
                    if st.button("🎬 Generar Contenido", key=f"dash_gen_{article['id']}", use_container_width=True):
                        st.session_state.selected_news = article
                        st.session_state.current_page = "estudio"
                        st.rerun()
                with col_b:
                    if st.button("⭐ Destacar", key=f"dash_star_{article['id']}", use_container_width=True):
                        db.star_news(article["id"], not article.get("is_starred", False))
                        st.rerun()

    with right_col:
        # ── Top fuentes ────────────────────────────────────────
        st.markdown("""
        <h3 style="font-family:'Bebas Neue',sans-serif; letter-spacing:0.05em; color:#f1f5f9; margin-bottom:1rem;">
        📊 TOP FUENTES
        </h3>
        """, unsafe_allow_html=True)

        total_news = max(stats["news"], 1)
        for src in stats.get("top_sources", [])[:8]:
            pct = src["cnt"] / total_news * 100
            st.markdown(f"""
            <div style="margin-bottom:0.6rem;">
                <div style="display:flex; justify-content:space-between; margin-bottom:2px;">
                    <span style="font-size:0.78rem; color:#94a3b8;">{src['source'][:20]}</span>
                    <span style="font-size:0.78rem; color:#475569; font-family:monospace;">{src['cnt']}</span>
                </div>
                <div style="background:rgba(255,255,255,0.05); border-radius:99px; height:4px;">
                    <div style="background:#3b82f6; width:{pct:.0f}%; height:4px; border-radius:99px;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

        # ── Actividad reciente ─────────────────────────────────
        st.markdown("""
        <h3 style="font-family:'Bebas Neue',sans-serif; letter-spacing:0.05em; color:#f1f5f9; margin-bottom:1rem;">
        ⚡ ACTIVIDAD
        </h3>
        """, unsafe_allow_html=True)

        if not recent_activity:
            st.markdown("<p style='color:#475569; font-size:0.8rem;'>Sin actividad reciente</p>", unsafe_allow_html=True)
        else:
            for act in recent_activity[:8]:
                ts = act.get("created_at", "")[:16].replace("T", " ")
                st.markdown(f"""
                <div style="
                    padding: 0.4rem 0;
                    border-bottom: 1px solid rgba(255,255,255,0.04);
                    font-size: 0.75rem;
                ">
                    <span style="color:#3b82f6;">●</span>
                    <span style="color:#94a3b8; margin-left:0.4rem;">{act.get('action','')}</span><br>
                    <span style="color:#475569; margin-left:1rem; font-family:monospace; font-size:0.65rem;">{ts}</span>
                </div>
                """, unsafe_allow_html=True)

        # ── Acciones rápidas ───────────────────────────────────
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
        st.markdown("""
        <h3 style="font-family:'Bebas Neue',sans-serif; letter-spacing:0.05em; color:#f1f5f9; margin-bottom:0.75rem;">
        🚀 ACCIONES RÁPIDAS
        </h3>
        """, unsafe_allow_html=True)

        if st.button("📰 Ver Todas las Noticias", use_container_width=True):
            st.session_state.current_page = "noticias"
            st.rerun()
        if st.button("🎬 Crear Nuevo Proyecto", use_container_width=True):
            st.session_state.current_page = "proyectos"
            st.rerun()
        if st.button("⚡ Generar Shorts", use_container_width=True):
            st.session_state.current_page = "shorts"
            st.rerun()
