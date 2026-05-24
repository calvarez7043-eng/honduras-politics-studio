"""
pages/content_studio.py — El corazón del sistema: generación completa de contenido YouTube.
"""
import os
import json
import streamlit as st
from database.db_manager import DatabaseManager
from ai_processor import AIProcessor, ScriptStyle
from thumbnail_generator import ThumbnailGenerator, COLOR_PALETTES


STYLE_LABELS = {
    "aggressive":    "🔥 Agresivo / Confrontacional",
    "investigative": "🔍 Investigativo / Periodístico",
    "neutral":       "📋 Neutral / Profesional",
    "sarcastic":     "😏 Sarcástico / Humor Político",
}

PALETTE_LABELS = {
    "power_red":       "🔴 Power Red — Impacto máximo",
    "authority_blue":  "🔵 Authority Blue — Profesional",
    "corruption_gold": "🟡 Corruption Gold — Denuncia",
    "danger_dark":     "⚫ Danger Dark — Urgencia",
}


def _get_ai() -> AIProcessor:
    provider = st.session_state.get("ai_provider", "openai")
    keys = {
        "openai":    os.getenv("OPENAI_API_KEY", ""),
        "anthropic": os.getenv("ANTHROPIC_API_KEY", ""),
        "gemini":    os.getenv("GEMINI_API_KEY", ""),
    }
    return AIProcessor(provider=provider, api_key=keys.get(provider, ""))


def _get_thumb() -> ThumbnailGenerator:
    return ThumbnailGenerator(
        openai_key   = os.getenv("OPENAI_API_KEY", ""),
        pexels_key   = os.getenv("PEXELS_API_KEY", ""),
        unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY", ""),
        pixabay_key  = os.getenv("PIXABAY_API_KEY", ""),
    )


def render_content_studio(db: DatabaseManager):
    # ── Selector de noticia ───────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    SELECCIONAR NOTICIA FUENTE
    </h3>""", unsafe_allow_html=True)

    # Si ya hay una noticia seleccionada desde el feed
    preselected = st.session_state.get("selected_news")
    news_list   = db.get_news(limit=50)

    if not news_list:
        st.warning("Sin noticias. Actualiza primero desde el sidebar.")
        return

    news_options = {
        f"[{n['source']}] {n['title'][:80]}": n
        for n in news_list
    }
    news_labels = list(news_options.keys())

    # Pre-seleccionar si viene del feed
    default_idx = 0
    if preselected:
        for i, n in enumerate(news_list):
            if n["id"] == preselected.get("id"):
                default_idx = i
                break

    selected_label = st.selectbox("Noticia", news_labels, index=default_idx)
    article = news_options[selected_label]

    # Mostrar preview de la noticia
    with st.expander("👁️ Vista previa de la noticia", expanded=bool(preselected)):
        col_info, col_meta = st.columns([3, 1])
        with col_info:
            st.markdown(f"**{article['title']}**")
            st.caption(f"Fuente: {article['source']} | {article.get('published','')[:10]}")
            st.write(article.get("summary") or article.get("content", "")[:400])
        with col_meta:
            st.metric("Viral Score", f"{article.get('viral_score') or 5:.1f}/10")
            if article.get("url"):
                st.link_button("🔗 Artículo original", article["url"])

    st.markdown("---")

    # ── Análisis IA ───────────────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    🔍 ANÁLISIS INTELIGENTE
    </h3>""", unsafe_allow_html=True)

    # Usar caché si existe
    article_id = article["id"]
    cached_analysis = st.session_state.analysis_cache.get(article_id)

    col_btn_analyze, col_btn_compare = st.columns([1, 1])
    with col_btn_analyze:
        if st.button("🧠 Analizar con IA", use_container_width=True, type="primary"):
            with st.spinner("Analizando con IA... (puede tomar 15-30s)"):
                ai = _get_ai()
                analysis = ai.analyze_news(article)
                st.session_state.analysis_cache[article_id] = analysis
                db.update_news(article_id,
                               viral_score=analysis.get("viral_score", 5),
                               is_processed=1)
                db.save_content("analysis", json.dumps(analysis, ensure_ascii=False),
                                news_id=article_id, model=st.session_state.get("ai_provider"))
                db.log_activity("analisis_ia", f"Noticia ID {article_id}")
                cached_analysis = analysis
                st.success("✓ Análisis completado")

    with col_btn_compare:
        if st.button("📊 Comparar Entre Medios", use_container_width=True):
            with st.spinner("Buscando artículos similares..."):
                # Buscar artículos con título similar en otras fuentes
                similar = db.get_news(search=article["title"].split()[:3][0], limit=5)
                if len(similar) >= 2:
                    ai = _get_ai()
                    comparison = ai.compare_news_sources(similar)
                    with st.expander("📊 Comparación entre medios", expanded=True):
                        st.json(comparison)
                else:
                    st.info("No hay suficientes fuentes para comparar esta noticia.")

    if cached_analysis:
        tabs = st.tabs(["📋 Resumen", "🔥 Ángulos Virales", "📊 Datos", "🔑 Keywords"])
        with tabs[0]:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Resumen ejecutivo**")
                st.info(cached_analysis.get("resumen_ejecutivo", "—"))
                st.markdown("**Contexto histórico**")
                st.write(cached_analysis.get("contexto_historico", "—"))
            with col2:
                st.markdown("**Puntos clave**")
                for p in cached_analysis.get("puntos_clave", []):
                    st.markdown(f"✓ {p}")
                st.markdown("**Actores principales**")
                for a in cached_analysis.get("actores_principales", []):
                    st.markdown(f"👤 {a}")

        with tabs[1]:
            st.metric("🔥 Viral Score", f"{cached_analysis.get('viral_score',5):.1f}/10")
            for av in cached_analysis.get("angulos_virales", []):
                with st.container():
                    col_pot, col_ang = st.columns([1, 5])
                    col_pot.metric("", f"{av.get('potencial','?')}/10")
                    col_ang.markdown(f"**{av.get('angulo','')}**")

        with tabs[2]:
            col_bias, col_sent = st.columns(2)
            bias = cached_analysis.get("sesgo_politico", {})
            with col_bias:
                st.markdown("**Sesgo político**")
                st.write(f"Tendencia: `{bias.get('leaning','?')}`")
                st.write(bias.get("descripcion", "—"))
            with col_sent:
                st.markdown("**Sentimiento**")
                st.write(f"`{cached_analysis.get('sentimiento','?').upper()}`")
                st.markdown("**Tipo de video recomendado**")
                st.write(cached_analysis.get("recomendacion_tipo_video", "—"))

        with tabs[3]:
            kwds = cached_analysis.get("palabras_clave_seo", [])
            if kwds:
                st.markdown(" ".join(f"`{k}`" for k in kwds))

    st.markdown("---")

    # ── Generación de Títulos ─────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    ✍️ TÍTULOS YOUTUBE
    </h3>""", unsafe_allow_html=True)

    cached_titles = st.session_state.generated_titles.get(article_id)

    if st.button("🎯 Generar 12 Títulos", use_container_width=True):
        with st.spinner("Generando títulos optimizados..."):
            ai = _get_ai()
            titles = ai.generate_titles(article, cached_analysis)
            st.session_state.generated_titles[article_id] = titles
            db.save_content("titles", json.dumps(titles, ensure_ascii=False),
                            news_id=article_id)
            cached_titles = titles
            st.success("✓ Títulos generados")

    if cached_titles:
        title_tabs = st.tabs(["🔥 Clickbait", "🔍 SEO", "📋 Neutrales", "⚡ Shorts"])
        for tab, key, label in zip(
            title_tabs,
            ["clickbait", "seo", "neutrales", "shorts"],
            ["Clickbait", "SEO", "Neutrales", "Shorts"],
        ):
            with tab:
                for i, title in enumerate(cached_titles.get(key, [])):
                    col_t, col_copy = st.columns([5, 1])
                    with col_t:
                        st.markdown(f"`{title}`")
                    with col_copy:
                        if st.button("📋", key=f"copy_title_{key}_{i}", help="Copiar"):
                            st.session_state[f"copied_title_{key}"] = title

        if cached_titles.get("mejor_recomendado"):
            st.success(f"⭐ **Recomendado:** {cached_titles['mejor_recomendado']}")

    st.markdown("---")

    # ── Generación de Guion ───────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    🎬 GUION COMPLETO
    </h3>""", unsafe_allow_html=True)

    col_style, col_duration = st.columns([2, 1])
    with col_style:
        style_choice = st.selectbox(
            "Estilo del guion",
            options=list(STYLE_LABELS.keys()),
            format_func=lambda x: STYLE_LABELS[x],
        )
    with col_duration:
        duration = st.slider("Duración (min)", 5, 30, 10)

    if st.button("📝 Generar Guion Completo", use_container_width=True, type="primary"):
        with st.spinner(f"Escribiendo guion {STYLE_LABELS[style_choice]}... (30-60s)"):
            ai       = _get_ai()
            script   = ai.generate_script(
                article,
                style=style_choice,
                analysis=cached_analysis,
                duration_minutes=duration,
            )
            cache_key = f"{article_id}_{style_choice}"
            st.session_state.generated_scripts[cache_key] = script
            db.save_content(
                "script", script["full_script"],
                news_id=article_id, style=style_choice,
                model=script.get("model_used"),
            )
            db.log_activity("generar_guion", f"Noticia {article_id} — Estilo {style_choice}")
            st.success("✓ Guion generado")

    # Mostrar guion si existe
    cache_key = f"{article_id}_{style_choice}"
    script_data = st.session_state.generated_scripts.get(cache_key)
    if script_data:
        script_tabs = st.tabs(["📝 Guion Completo", "⚡ Hook 15s", "📢 CTAs", "🎙️ Para Voz en Off"])

        with script_tabs[0]:
            col_meta1, col_meta2, col_meta3 = st.columns(3)
            col_meta1.metric("Palabras", script_data.get("word_count", "—"))
            col_meta2.metric("Duración est.", script_data.get("estimated_duration", "—"))
            col_meta3.metric("Modelo", script_data.get("model_used", "—").split("/")[-1])

            st.markdown(f"""
            <div class="script-box">{script_data.get('full_script','')}</div>
            """, unsafe_allow_html=True)

            # Botón de descarga
            st.download_button(
                "📥 Descargar Guion (.txt)",
                data=script_data.get("full_script", ""),
                file_name=f"guion_{article_id}_{style_choice}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        with script_tabs[1]:
            st.markdown("### Hook de 15 segundos")
            st.info(script_data.get("hook_15s", "—"))
            st.caption("Copia y usa este hook al inicio del video para capturar atención inmediatamente.")

        with script_tabs[2]:
            st.markdown("### Llamados a la Acción (CTAs)")
            for i, cta in enumerate(script_data.get("ctas", []), 1):
                with st.container():
                    st.markdown(f"**Opción {i}:**")
                    st.info(cta)

        with script_tabs[3]:
            st.markdown("### Versión para Voz en Off (ElevenLabs / Play.ht)")
            if st.button("🎙️ Adaptar para síntesis de voz"):
                with st.spinner("Adaptando para TTS..."):
                    ai  = _get_ai()
                    tts = ai.generate_voiceover_script(script_data.get("full_script", ""))
                    st.markdown(f"""<div class="script-box">{tts}</div>""", unsafe_allow_html=True)
                    st.download_button(
                        "📥 Descargar versión TTS",
                        data=tts,
                        file_name=f"tts_{article_id}.txt",
                        mime="text/plain",
                    )

    st.markdown("---")

    # ── Descripción YouTube ───────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    📄 DESCRIPCIÓN YOUTUBE
    </h3>""", unsafe_allow_html=True)

    if st.button("📄 Generar Descripción Completa", use_container_width=True):
        with st.spinner("Generando descripción con timestamps y CTAs..."):
            ai          = _get_ai()
            best_title  = (cached_titles or {}).get("mejor_recomendado", article["title"])
            tags        = (cached_analysis or {}).get("palabras_clave_seo", [])
            description = ai.generate_description(article, {"mejor_recomendado": best_title}, tags)
            st.session_state[f"description_{article_id}"] = description
            db.save_content("description", description, news_id=article_id)
            st.success("✓ Descripción generada")

    desc = st.session_state.get(f"description_{article_id}")
    if desc:
        st.text_area("Descripción completa (listo para copiar a YouTube)", desc, height=350)
        st.download_button(
            "📥 Descargar Descripción",
            data=desc,
            file_name=f"descripcion_{article_id}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.markdown("---")

    # ── Visuales e Imágenes ───────────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    🖼️ IMÁGENES Y THUMBNAILS
    </h3>""", unsafe_allow_html=True)

    thumb_tabs = st.tabs(["🔍 Buscar Imágenes", "🤖 Generar con IA", "🖼️ Crear Thumbnail"])

    with thumb_tabs[0]:
        search_query = st.text_input(
            "Búsqueda de imágenes",
            value=f"Honduras politics {article['title'].split()[0]}",
        )
        col_search, col_count = st.columns([3, 1])
        with col_count:
            per_src = st.number_input("Por fuente", 2, 8, 4)
        with col_search:
            if st.button("🔍 Buscar en Pexels, Unsplash, Pixabay", use_container_width=True):
                with st.spinner("Buscando imágenes..."):
                    thumb = _get_thumb()
                    images = thumb.search_all_sources(search_query, count_per_source=per_src)
                    st.session_state[f"images_{article_id}"] = images

        images = st.session_state.get(f"images_{article_id}", [])
        if images:
            st.caption(f"Encontradas {len(images)} imágenes")
            cols = st.columns(4)
            for i, img in enumerate(images[:12]):
                with cols[i % 4]:
                    st.image(img["thumb"], caption=f"{img['source']} — {img['photographer']}", use_container_width=True)
                    if st.button("📋 Usar", key=f"use_img_{i}", use_container_width=True):
                        st.session_state[f"selected_image_{article_id}"] = img["url"]
                        st.success("Imagen seleccionada como fondo de thumbnail")

    with thumb_tabs[1]:
        st.markdown("**Generar imagen con DALL-E 3**")
        if st.button("✨ Auto-generar prompt para thumbnail"):
            with st.spinner("Generando prompt..."):
                ai     = _get_ai()
                prompt = ai.generate_thumbnail_prompt(
                    article,
                    (cached_titles or {}).get("mejor_recomendado", article["title"]),
                )
                st.session_state[f"dalle_prompt_{article_id}"] = prompt

        dalle_prompt = st.text_area(
            "Prompt para DALL-E (en inglés)",
            value=st.session_state.get(f"dalle_prompt_{article_id}", ""),
            height=120,
        )
        col_size, col_quality = st.columns(2)
        with col_size:
            img_size = st.selectbox("Tamaño", ["1792x1024", "1024x1024", "1024x1792"])
        with col_quality:
            img_quality = st.selectbox("Calidad", ["hd", "standard"])

        if st.button("🤖 Generar con DALL-E 3", use_container_width=True, type="primary"):
            if not os.getenv("OPENAI_API_KEY"):
                st.error("Necesitas configurar OPENAI_API_KEY en .env")
            elif dalle_prompt:
                with st.spinner("Generando imagen con DALL-E 3... (puede tardar 30s)"):
                    thumb = _get_thumb()
                    result = thumb.generate_with_dalle(dalle_prompt, img_size, img_quality)
                    if result:
                        st.image(result["url"], caption="Imagen generada con DALL-E 3")
                        st.success(f"✓ Imagen guardada en: {result['local_path']}")
                        st.session_state[f"selected_image_{article_id}"] = result["local_path"]
                    else:
                        st.error("Error generando imagen. Verifica tu API key de OpenAI.")

    with thumb_tabs[2]:
        st.markdown("**Crear thumbnail profesional 1280x720**")
        col_th1, col_th2 = st.columns(2)
        with col_th1:
            main_text = st.text_input(
                "Texto principal",
                value=article["title"].split(":")[0][:40].upper(),
            )
            subtitle = st.text_input("Subtítulo", value=article.get("source", ""))
        with col_th2:
            palette_choice = st.selectbox(
                "Paleta de colores",
                options=list(PALETTE_LABELS.keys()),
                format_func=lambda x: PALETTE_LABELS[x],
            )
            category_choice = st.selectbox(
                "Categoría",
                ["política", "corrupción", "economía", "seguridad", "elecciones", "escándalo"],
            )

        if st.button("🖼️ Crear Thumbnail", use_container_width=True, type="primary"):
            try:
                thumb = _get_thumb()
                bg_image = st.session_state.get(f"selected_image_{article_id}")
                output = thumb.create_thumbnail(
                    background_path=bg_image,
                    main_text=main_text,
                    subtitle=subtitle,
                    palette_name=palette_choice,
                    news_category=category_choice,
                )
                if output:
                    st.image(output, caption="Thumbnail generado (1280x720)")
                    with open(output, "rb") as f:
                        st.download_button(
                            "📥 Descargar Thumbnail",
                            data=f.read(),
                            file_name="thumbnail.jpg",
                            mime="image/jpeg",
                            use_container_width=True,
                        )
                    st.session_state[f"thumbnail_{article_id}"] = output
            except Exception as e:
                st.error(f"Error creando thumbnail: {e}")
                st.info("Instala Pillow: pip install Pillow")

    st.markdown("---")

    # ── Exportar paquete completo ─────────────────────────────
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.75rem;">
    📦 EXPORTAR PAQUETE COMPLETO
    </h3>""", unsafe_allow_html=True)

    if st.button("📦 Generar Paquete ZIP (Guion + Descripción + Titles)", use_container_width=True):
        import zipfile, io, time

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # Guion
            script_content = st.session_state.generated_scripts.get(
                f"{article_id}_{style_choice}", {}
            ).get("full_script", "")
            if script_content:
                zf.writestr("guion.txt", script_content)

            # Descripción
            desc_content = st.session_state.get(f"description_{article_id}", "")
            if desc_content:
                zf.writestr("descripcion_youtube.txt", desc_content)

            # Títulos
            titles_content = cached_titles or {}
            if titles_content:
                titles_text = json.dumps(titles_content, indent=2, ensure_ascii=False)
                zf.writestr("titulos.json", titles_text)

            # Análisis
            analysis_content = cached_analysis or {}
            if analysis_content:
                analysis_text = json.dumps(analysis_content, indent=2, ensure_ascii=False)
                zf.writestr("analisis_ia.json", analysis_text)

            # README del paquete
            readme = f"""# Paquete de Video — Honduras Politics AI Studio
            
Noticia: {article.get('title','')}
Fuente: {article.get('source','')}
Generado: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}

## Archivos incluidos:
- guion.txt            → Guion completo (estilo: {style_choice})
- descripcion_youtube.txt → Descripción lista para YouTube
- titulos.json         → 12 opciones de título optimizadas
- analisis_ia.json     → Análisis completo de la noticia

## Próximos pasos:
1. Grabar el video siguiendo el guion
2. Editar con CapCut o tu editor favorito
3. Usar la descripción y el mejor título en YouTube
4. Subir el thumbnail generado
"""
            zf.writestr("README.md", readme)

        zip_buffer.seek(0)
        st.download_button(
            "📥 Descargar ZIP",
            data=zip_buffer.getvalue(),
            file_name=f"video_paquete_{article_id}.zip",
            mime="application/zip",
            use_container_width=True,
        )
