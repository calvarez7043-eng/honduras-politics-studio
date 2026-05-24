"""
pages/shorts_generator.py — Generador automático de YouTube Shorts.
"""
import os
import json
import streamlit as st
from database.db_manager import DatabaseManager
from ai_processor import AIProcessor


def _get_ai() -> AIProcessor:
    provider = st.session_state.get("ai_provider", "openai")
    keys = {
        "openai": os.getenv("OPENAI_API_KEY", ""),
        "anthropic": os.getenv("ANTHROPIC_API_KEY", ""),
        "gemini": os.getenv("GEMINI_API_KEY", ""),
    }
    return AIProcessor(provider=provider, api_key=keys.get(provider, ""))


SHORTS_TYPE_COLORS = {
    "dato_impactante": "#ef4444",
    "pregunta":        "#f59e0b",
    "revelacion":      "#8b5cf6",
    "reaccion":        "#22c55e",
    "contexto":        "#3b82f6",
}


def render_shorts(db: DatabaseManager):
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #1a0533 0%, #0f172a 100%);
        border: 1px solid rgba(139,92,246,0.3);
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.5rem;
    ">
        <div style="font-family:'Bebas Neue',sans-serif;font-size:1.3rem;letter-spacing:.1em;color:#a78bfa;">
            ⚡ MODO SHORTS AUTOMÁTICO
        </div>
        <div style="color:#64748b;font-size:.85rem;margin-top:.25rem;">
            Genera 5–8 YouTube Shorts por noticia, listos para publicar
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Selector de noticia ────────────────────────────────────
    news_list = db.get_news(limit=50)
    if not news_list:
        st.warning("Sin noticias disponibles. Actualiza desde el sidebar.")
        return

    # Pre-selección desde el feed
    preselected = st.session_state.get("selected_news")
    default_idx = 0
    if preselected:
        for i, n in enumerate(news_list):
            if n["id"] == preselected.get("id"):
                default_idx = i
                break

    news_opts = {f"[{n['source']}] {n['title'][:70]}": n for n in news_list}
    selected_label = st.selectbox("Selecciona la noticia fuente", list(news_opts.keys()), index=default_idx)
    article = news_opts[selected_label]

    col_count, col_viral = st.columns([1, 3])
    with col_count:
        shorts_count = st.slider("Cantidad de Shorts", 3, 8, 5)
    with col_viral:
        st.metric("Viral Score", f"{article.get('viral_score', 5):.1f}/10", help="Score de potencial viral")

    st.markdown(f"""
    <div class="news-card">
        <span style="font-size:.7rem;color:#3b82f6;">{article.get('source','').upper()}</span><br>
        <strong>{article.get('title','')[:120]}</strong>
    </div>
    """, unsafe_allow_html=True)

    # ── Botón de generación ────────────────────────────────────
    if st.button(f"⚡ Generar {shorts_count} Shorts Automáticamente", use_container_width=True, type="primary"):
        with st.spinner(f"Generando {shorts_count} YouTube Shorts... (30-60s)"):
            ai     = _get_ai()
            shorts = ai.generate_shorts(article, count=shorts_count)
            st.session_state[f"shorts_{article['id']}"] = shorts
            # Guardar en DB
            for sh in shorts:
                db.save_content(
                    "short",
                    json.dumps(sh, ensure_ascii=False),
                    news_id=article["id"],
                )
            db.log_activity("generar_shorts", f"{len(shorts)} Shorts para noticia {article['id']}")
            st.success(f"✓ {len(shorts)} Shorts generados")

    # ── Mostrar Shorts ────────────────────────────────────────
    shorts = st.session_state.get(f"shorts_{article['id']}", [])
    if not shorts:
        st.info("Haz clic en 'Generar Shorts' para crear el contenido.")
        return

    st.markdown(f"""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin:1.5rem 0 1rem;">
    📱 {len(shorts)} SHORTS LISTOS
    </h3>""", unsafe_allow_html=True)

    # Cards en columnas 2x
    for i in range(0, len(shorts), 2):
        cols = st.columns(2)
        for j, col in enumerate(cols):
            if i + j >= len(shorts):
                break
            sh = shorts[i + j]
            tipo = sh.get("tipo", "dato_impactante")
            color = SHORTS_TYPE_COLORS.get(tipo, "#3b82f6")

            with col:
                with st.container():
                    st.markdown(f"""
                    <div style="
                        background: var(--bg-card);
                        border: 1px solid rgba(255,255,255,.07);
                        border-top: 3px solid {color};
                        border-radius: 12px;
                        padding: 1.25rem;
                        margin-bottom: .5rem;
                        height: 100%;
                    ">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.75rem;">
                            <span style="
                                font-family:'Bebas Neue',sans-serif;
                                letter-spacing:.1em;
                                color:{color};
                                font-size:.9rem;
                            ">SHORT #{sh.get('numero',i+j+1)}</span>
                            <span style="
                                background:{color}22;
                                color:{color};
                                border-radius:99px;
                                padding:2px 8px;
                                font-size:.65rem;
                                font-weight:700;
                                text-transform:uppercase;
                            ">{tipo.replace('_',' ')}</span>
                        </div>
                        <div style="font-weight:700;color:#f1f5f9;font-size:.95rem;margin-bottom:.5rem;">
                            {sh.get('titulo','')[:70]}
                        </div>
                        <div style="
                            background:#0d1117;
                            border-radius:8px;
                            padding:.75rem;
                            font-size:.78rem;
                            color:#94a3b8;
                            line-height:1.6;
                            margin-bottom:.75rem;
                            font-style:italic;
                        ">
                            "{sh.get('hook','')[:150]}"
                        </div>
                        <div style="font-size:.7rem;color:#475569;">
                            {' '.join(sh.get('hashtags',[])[:5])}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    with st.expander(f"📝 Guion completo del Short #{sh.get('numero','')}"):
                        st.write(sh.get("guion", ""))
                        if sh.get("texto_pantalla"):
                            st.info(f"📺 Texto en pantalla: {sh['texto_pantalla']}")

                    col_d, col_copy = st.columns(2)
                    with col_d:
                        st.download_button(
                            "📥 .txt",
                            data=f"TÍTULO: {sh.get('titulo','')}\n\n"
                                 f"HOOK: {sh.get('hook','')}\n\n"
                                 f"GUION:\n{sh.get('guion','')}\n\n"
                                 f"HASHTAGS: {' '.join(sh.get('hashtags',[]))}",
                            file_name=f"short_{sh.get('numero','')}.txt",
                            mime="text/plain",
                            use_container_width=True,
                        )

    # ── Exportar todos los Shorts ─────────────────────────────
    st.markdown("---")
    if st.button("📦 Exportar Todos los Shorts (.zip)", use_container_width=True):
        import io, zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for sh in shorts:
                content = (
                    f"TÍTULO: {sh.get('titulo','')}\n\n"
                    f"TIPO: {sh.get('tipo','')}\n\n"
                    f"HOOK:\n{sh.get('hook','')}\n\n"
                    f"GUION COMPLETO:\n{sh.get('guion','')}\n\n"
                    f"TEXTO EN PANTALLA: {sh.get('texto_pantalla','')}\n\n"
                    f"HASHTAGS: {' '.join(sh.get('hashtags',[]))}"
                )
                zf.writestr(f"short_{sh.get('numero','?')}.txt", content)
            # JSON con todos los datos
            zf.writestr("todos_shorts.json", json.dumps(shorts, indent=2, ensure_ascii=False))
        buf.seek(0)
        st.download_button(
            "📥 Descargar ZIP con todos los Shorts",
            data=buf.getvalue(),
            file_name=f"shorts_paquete_{article['id']}.zip",
            mime="application/zip",
            use_container_width=True,
        )
