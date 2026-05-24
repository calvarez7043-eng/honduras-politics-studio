"""
pages/competition.py — Análisis de competencia en YouTube Honduras.
"""
import os
import streamlit as st
from database.db_manager import DatabaseManager
from ai_processor import AIProcessor

KNOWN_CHANNELS = [
    {"name": "Proceso Digital",     "query": "Proceso Digital Honduras"},
    {"name": "El Heraldo Honduras", "query": "El Heraldo Honduras noticias"},
    {"name": "Criterio Honduras",   "query": "Criterio Honduras política"},
    {"name": "HCH Honduras",        "query": "HCH Honduras televisión"},
    {"name": "Canal 10 Honduras",   "query": "Canal 10 Honduras noticias"},
    {"name": "Televicentro HN",     "query": "Televicentro Honduras noticias"},
]


def render_competition(db: DatabaseManager):
    st.markdown("""
    <div style="
        background:linear-gradient(135deg,#1a2535 0%,#0a0c10 100%);
        border:1px solid rgba(59,130,246,.2);
        border-radius:12px;padding:1.25rem 1.5rem;margin-bottom:1.5rem;
    ">
        <div style="font-family:'Bebas Neue',sans-serif;font-size:1.2rem;letter-spacing:.1em;color:#60a5fa;">
            🔍 ANÁLISIS DE COMPETENCIA — YOUTUBE HONDURAS
        </div>
        <div style="color:#64748b;font-size:.85rem;margin-top:.25rem;">
            Monitorea qué están publicando otros canales políticos hondureños
        </div>
    </div>
    """, unsafe_allow_html=True)

    yt = st.session_state.get("youtube_manager")

    col_search, col_opts = st.columns([3, 2])
    with col_search:
        search_query = st.text_input(
            "Buscar en YouTube", value="Honduras política gobierno",
            placeholder="Honduras corrupción, Tegucigalpa noticias..."
        )
    with col_opts:
        order = st.selectbox("Ordenar por", ["viewCount", "date", "relevance", "rating"])
        max_results = st.slider("Resultados", 5, 25, 15)

    if st.button("🔍 Buscar Videos de Competencia", use_container_width=True, type="primary"):
        if not yt:
            st.warning("Conecta YouTube API para ver resultados reales. Mostrando datos de muestra.")
            # Datos de muestra
            st.session_state.competition_results = [
                {
                    "title": f"ESCÁNDALO: Gobierno Honduras — Noticia {i}",
                    "channel": f"Canal Honduras {i}",
                    "description": "Video sobre política hondureña...",
                    "thumbnail": "",
                    "url": "https://youtube.com",
                    "published": "2024-01-01T00:00:00Z",
                }
                for i in range(1, 8)
            ]
        else:
            with st.spinner("Buscando en YouTube..."):
                results = yt.search_competition(search_query, max_results, order)
                st.session_state.competition_results = results

    results = st.session_state.get("competition_results", [])
    if results:
        st.markdown(f"""
        <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin:1rem 0;">
        {len(results)} VIDEOS ENCONTRADOS
        </h3>""", unsafe_allow_html=True)

        for i, vid in enumerate(results):
            st.markdown(f"""
            <div class="news-card">
                <div style="display:flex;gap:1rem;align-items:flex-start;">
                    <div style="flex:1;">
                        <div style="font-size:.65rem;color:#3b82f6;font-weight:700;letter-spacing:.05em;margin-bottom:.3rem;">
                            {vid.get('channel','').upper()}
                        </div>
                        <div style="font-weight:600;color:#f1f5f9;margin-bottom:.3rem;">
                            {vid.get('title','')[:100]}
                        </div>
                        <div style="font-size:.75rem;color:#64748b;">
                            {vid.get('description','')[:150]}
                        </div>
                    </div>
                    <div style="font-size:.65rem;color:#475569;text-align:right;min-width:80px;">
                        {vid.get('published','')[:10]}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            col_a, col_b, col_c = st.columns(3)
            with col_a:
                if vid.get("url"):
                    st.link_button("▶️ Ver Video", vid["url"], use_container_width=True)
            with col_b:
                if st.button("🎬 Crear mi versión", key=f"comp_{i}", use_container_width=True):
                    st.session_state.competition_inspiration = vid
                    st.info("Usa esta idea en el Estudio de Contenido")
            with col_c:
                if st.button("📊 Analizar", key=f"comp_analyze_{i}", use_container_width=True):
                    with st.spinner("Analizando..."):
                        ai = AIProcessor(
                            provider=st.session_state.get("ai_provider", "openai"),
                            api_key=os.getenv("OPENAI_API_KEY", ""),
                        )
                        fake_article = {
                            "title": vid["title"],
                            "source": vid["channel"],
                            "content": vid["description"],
                            "summary": vid["description"],
                        }
                        analysis = ai.analyze_news(fake_article)
                        with st.expander("📊 Análisis del video de la competencia"):
                            st.json(analysis)

        # Análisis estratégico
        st.markdown("---")
        if st.button("🧠 Análisis Estratégico de la Competencia", use_container_width=True):
            with st.spinner("Analizando estrategia de la competencia..."):
                ai = AIProcessor(
                    provider=st.session_state.get("ai_provider", "openai"),
                    api_key=os.getenv("OPENAI_API_KEY", ""),
                )
                channel_data = [
                    {"name": v.get("channel"), "latest_video": v.get("title"), "subscribers": "N/A"}
                    for v in results[:10]
                ]
                strategy = ai.analyze_competition(channel_data)
                with st.expander("📊 Análisis estratégico completo", expanded=True):
                    if "gaps_contenido" in strategy:
                        st.markdown("**🎯 Oportunidades de contenido (gaps):**")
                        for gap in strategy.get("gaps_contenido", []):
                            st.markdown(f"• {gap}")
                        st.markdown("**🔥 Formatos populares:**")
                        for fmt in strategy.get("formatos_populares", []):
                            st.markdown(f"• {fmt}")
                        st.markdown("**⚡ Diferenciadores:**")
                        for d in strategy.get("diferenciadores", []):
                            st.markdown(f"• {d}")
                        st.markdown("**📅 Estrategia recomendada:**")
                        st.info(strategy.get("estrategia_recomendada", "—"))
                    else:
                        st.json(strategy)
