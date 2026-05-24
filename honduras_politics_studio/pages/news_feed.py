"""
pages/news_feed.py — Feed de noticias con filtros y análisis IA.
"""
import streamlit as st
from database.db_manager import DatabaseManager
from scraper import HONDURAS_SOURCES


def render_news_feed(db: DatabaseManager):
    # ── Controles de filtro ────────────────────────────────────
    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
    with col1:
        search = st.text_input("🔍 Buscar noticias...", placeholder="keyword, persona, tema...")
    with col2:
        source_opts = ["Todas las fuentes"] + list(HONDURAS_SOURCES.keys())
        source_filter = st.selectbox("Fuente", source_opts)
    with col3:
        category_opts = ["Todas", "politica", "nacional", "internacional", "investigacion", "economia", "seguridad"]
        cat_filter = st.selectbox("Categoría", category_opts)
    with col4:
        starred_only = st.checkbox("⭐ Solo destacadas")

    # ── Parámetros de consulta ────────────────────────────────
    source  = None if source_filter == "Todas las fuentes" else source_filter
    category = None if cat_filter == "Todas" else cat_filter

    articles = db.get_news(
        limit=30,
        source=source,
        starred_only=starred_only,
        search=search or None,
        category=category,
    )

    # ── Contador ──────────────────────────────────────────────
    counts = db.count_news()
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("📰 Total", counts["total"])
    col_b.metric("🆕 Hoy", counts["today"])
    col_c.metric("🔥 Virales", counts["viral"])

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Lista de noticias ─────────────────────────────────────
    if not articles:
        st.warning("No se encontraron noticias. Usa el botón 'Actualizar Noticias' en el sidebar.")
        return

    for article in articles:
        viral     = article.get("viral_score") or 5.0
        is_star   = article.get("is_starred", 0)
        pub_time  = article.get("published", "")[:16].replace("T", " ")
        star_icon = "⭐" if is_star else "☆"

        viral_badge = ""
        if viral >= 8:
            viral_badge = '<span class="badge-viral">🔥 VIRAL</span>'
        elif viral >= 7:
            viral_badge = '<span class="badge-trend">📈 TRENDING</span>'

        st.markdown(f"""
        <div class="news-card" style="{'border-left-color:#f59e0b' if is_star else ''}">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:1rem;">
                <div style="flex:1;">
                    <div style="display:flex; gap:0.5rem; align-items:center; margin-bottom:0.4rem; flex-wrap:wrap;">
                        <span style="font-size:0.7rem; color:#3b82f6; font-weight:700; letter-spacing:0.08em;">
                            {article.get('source','').upper()}
                        </span>
                        <span style="font-size:0.65rem; color:#475569;">{pub_time}</span>
                        {viral_badge}
                        <span style="font-size:0.65rem; color:#475569; text-transform:uppercase;">
                            {article.get('category','')}
                        </span>
                    </div>
                    <div style="font-size:1rem; font-weight:600; color:#f1f5f9; line-height:1.4; margin-bottom:0.5rem;">
                        {article.get('title','')[:150]}
                    </div>
                    <div style="font-size:0.8rem; color:#64748b; line-height:1.5;">
                        {article.get('summary','')[:200]}...
                    </div>
                </div>
                <div style="text-align:right; min-width:80px;">
                    <div style="font-size:1.2rem; font-weight:700; color:{'#ef4444' if viral>=8 else '#f59e0b' if viral>=6 else '#22c55e'};">
                        {viral:.1f}
                    </div>
                    <div style="font-size:0.6rem; color:#475569;">VIRAL SCORE</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Botones de acción
        b1, b2, b3, b4, b5 = st.columns(5)
        with b1:
            if st.button("🎬 Generar", key=f"gen_{article['id']}", use_container_width=True):
                st.session_state.selected_news = article
                st.session_state.current_page  = "estudio"
                st.rerun()
        with b2:
            if st.button("🔍 Analizar", key=f"analyze_{article['id']}", use_container_width=True):
                with st.spinner("Analizando con IA..."):
                    import os
                    from ai_processor import AIProcessor
                    ai = AIProcessor(
                        provider=st.session_state.get("ai_provider", "openai"),
                        api_key=os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
                    )
                    analysis = ai.analyze_news(article)
                    st.session_state.analysis_cache[article["id"]] = analysis
                    db.update_news(article["id"],
                                   viral_score=analysis.get("viral_score", viral),
                                   is_processed=1)
                st.rerun()
        with b3:
            if st.button("⚡ Shorts", key=f"short_{article['id']}", use_container_width=True):
                st.session_state.selected_news = article
                st.session_state.current_page  = "shorts"
                st.rerun()
        with b4:
            label = "⭐" if not is_star else "★ Quitar"
            if st.button(label, key=f"star_{article['id']}", use_container_width=True):
                db.star_news(article["id"], not bool(is_star))
                st.rerun()
        with b5:
            if article.get("url"):
                st.link_button("🔗 Ver", article["url"], use_container_width=True)

        # Mostrar análisis si existe
        if article["id"] in st.session_state.analysis_cache:
            ana = st.session_state.analysis_cache[article["id"]]
            with st.expander(f"📊 Análisis IA — Viral Score: {ana.get('viral_score', '?')}/10"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**📝 Resumen ejecutivo**")
                    st.write(ana.get("resumen_ejecutivo", "—"))
                    st.markdown("**👥 Actores principales**")
                    for a in ana.get("actores_principales", []):
                        st.markdown(f"• {a}")
                with c2:
                    st.markdown("**🔥 Ángulos virales**")
                    for av in ana.get("angulos_virales", []):
                        potencial = av.get("potencial", "?")
                        st.markdown(f"• **[{potencial}/10]** {av.get('angulo','')}")
                    st.markdown("**⚠️ Controversias**")
                    for con in ana.get("controversias_detectadas", []):
                        st.markdown(f"• {con}")

        st.markdown("---")
