"""
pages/youtube_publisher.py — Publicación y gestión de YouTube.
"""
import os
import json
import streamlit as st
from datetime import datetime, timedelta
from database.db_manager import DatabaseManager


def render_youtube(db: DatabaseManager):
    yt_connected = st.session_state.get("youtube_connected", False)

    # ── Panel de conexión ──────────────────────────────────────
    if not yt_connected:
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #0f1f3d 0%, #0a0c10 100%);
            border: 1px solid rgba(255,0,0,.2);
            border-radius: 12px;
            padding: 2rem;
            text-align: center;
            margin-bottom: 1.5rem;
        ">
            <div style="font-size:3rem;margin-bottom:1rem;">▶️</div>
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.5rem;letter-spacing:.1em;color:#f1f5f9;">
                CONECTAR CON YOUTUBE
            </div>
            <div style="color:#64748b;margin:.5rem 0 1.5rem;font-size:.85rem;">
                Requiere credenciales OAuth2 de Google Cloud Console
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("📋 Cómo configurar YouTube API", expanded=True):
            st.markdown("""
**Paso 1:** Ve a [Google Cloud Console](https://console.cloud.google.com)

**Paso 2:** Crea un proyecto → habilita **YouTube Data API v3**

**Paso 3:** Crea credenciales OAuth2 (tipo: Desktop App)

**Paso 4:** Descarga el `client_secrets.json` y colócalo en la carpeta `data/`

**Paso 5:** Haz clic en "Conectar con YouTube" abajo ↓
            """)

        secrets_path = st.text_input("Ruta a client_secrets.json", value="data/client_secrets.json")

        if st.button("▶️ Conectar con YouTube", use_container_width=True, type="primary"):
            try:
                from youtube_manager import YouTubeManager
                yt = YouTubeManager()
                if yt.authenticate(secrets_path):
                    channel = yt.get_channel_info()
                    st.session_state.youtube_connected = True
                    st.session_state.youtube_channel   = channel
                    st.session_state.youtube_manager   = yt
                    st.success(f"✓ Conectado como: {channel.get('name', 'Canal') if channel else 'Canal'}")
                    st.rerun()
                else:
                    st.error("Error de autenticación. Verifica client_secrets.json")
            except ImportError:
                st.error("Librería google-api-python-client no instalada.")
        return

    # ── Panel principal YouTube ────────────────────────────────
    channel = st.session_state.get("youtube_channel", {})
    if channel:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("📺 Canal", channel.get("name", "—")[:15])
        col2.metric("👥 Suscriptores", f"{channel.get('subscribers', 0):,}")
        col3.metric("👁️ Vistas totales", f"{channel.get('views', 0):,}")
        col4.metric("🎬 Videos", channel.get("videos", 0))
        st.markdown("---")

    tabs = st.tabs(["📤 Subir Video", "📅 Programados", "📊 Estadísticas", "🔧 Gestionar"])

    with tabs[0]:
        st.markdown("### 📤 Subir Nuevo Video")
        col_meta, col_cfg = st.columns([3, 2])

        with col_meta:
            video_file = st.file_uploader("Selecciona el video", type=["mp4", "mov", "avi", "mkv"])
            title  = st.text_input("Título del video (máx 100 chars)", max_chars=100)
            description = st.text_area("Descripción", height=200, placeholder="Pega la descripción generada...")
            tags_input  = st.text_input("Tags (separados por coma)", placeholder="Honduras, política, corrupción...")

        with col_cfg:
            from youtube_manager import YOUTUBE_CATEGORIES, PRIVACY_OPTIONS
            category = st.selectbox(
                "Categoría",
                list(YOUTUBE_CATEGORIES.keys()),
                index=list(YOUTUBE_CATEGORIES.keys()).index("Noticias y política"),
            )
            privacy = st.selectbox("Privacidad inicial", PRIVACY_OPTIONS)
            schedule_video = st.checkbox("Programar publicación")
            if schedule_video:
                sched_date = st.date_input("Fecha", value=datetime.now().date() + timedelta(days=1))
                sched_time = st.time_input("Hora")
                scheduled_at = datetime.combine(sched_date, sched_time)
            else:
                scheduled_at = None

            notify_subs = st.checkbox("Notificar a suscriptores", value=True)
            thumb_path  = st.text_input("Ruta al thumbnail (opcional)", placeholder="exports/thumbnails/thumbnail.jpg")

        if st.button("📤 Subir a YouTube", use_container_width=True, type="primary"):
            if not video_file:
                st.error("Selecciona un archivo de video")
            elif not title:
                st.error("El título es obligatorio")
            else:
                # Guardar video temporalmente
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                    tmp.write(video_file.read())
                    tmp_path = tmp.name

                with st.progress(0, "Subiendo video...") as prog:
                    yt = st.session_state.get("youtube_manager")
                    if yt:
                        tags = [t.strip() for t in tags_input.split(",") if t.strip()]
                        result = yt.upload_video(
                            video_path=tmp_path,
                            title=title,
                            description=description,
                            tags=tags,
                            category_id=YOUTUBE_CATEGORIES.get(category, "25"),
                            privacy=privacy,
                            scheduled_at=scheduled_at,
                            thumbnail_path=thumb_path if thumb_path else None,
                            notify_subscribers=notify_subs,
                        )
                        prog.progress(100)
                        if "error" in result:
                            st.error(f"Error: {result['error']}")
                        else:
                            st.success(f"✓ Video subido: {result['url']}")
                            db.save_upload(result)
                            db.log_activity("subir_video", f"Video ID: {result.get('video_id')}")
                    else:
                        st.error("YouTube no está conectado")

    with tabs[1]:
        st.markdown("### 📅 Videos Programados")
        uploads = db.get_uploads(limit=20)
        scheduled = [u for u in uploads if u.get("status") == "scheduled"]
        if not scheduled:
            st.info("No hay videos programados")
        else:
            for u in scheduled:
                st.markdown(f"""
                <div class="news-card">
                    <div style="font-weight:600;color:#f1f5f9;">{u['title'][:80]}</div>
                    <div style="font-size:.75rem;color:#94a3b8;margin-top:.25rem;">
                        📅 Programado: {u.get('scheduled_at','')[:16]}
                    </div>
                </div>
                """, unsafe_allow_html=True)

    with tabs[2]:
        st.markdown("### 📊 Estadísticas del Canal")
        yt = st.session_state.get("youtube_manager")
        if st.button("🔄 Actualizar estadísticas") and yt:
            with st.spinner("Cargando datos..."):
                videos = yt.get_channel_videos(max_results=20)
                st.session_state.channel_videos = videos

        videos = st.session_state.get("channel_videos", [])
        if videos:
            import pandas as pd
            df = pd.DataFrame(videos)[["title", "views", "likes", "comments", "published"]]
            df.columns = ["Título", "Vistas", "Likes", "Comentarios", "Publicado"]
            df["Publicado"] = df["Publicado"].str[:10]
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Haz clic en 'Actualizar estadísticas' para cargar datos del canal.")

    with tabs[3]:
        st.markdown("### 🔧 Historial de Subidas")
        uploads = db.get_uploads(limit=15)
        for u in uploads:
            st.markdown(f"""
            <div class="news-card">
                <div style="display:flex;justify-content:space-between;">
                    <span style="font-weight:600;color:#f1f5f9;">{(u.get('title') or 'Sin título')[:70]}</span>
                    <span style="font-size:.7rem;color:#22c55e;">{u.get('status','')}</span>
                </div>
                <div style="font-size:.7rem;color:#475569;margin-top:.3rem;">
                    ID: {u.get('video_id','—')} | {u.get('uploaded_at','')[:16]}
                </div>
            </div>
            """, unsafe_allow_html=True)

        if st.button("🔌 Desconectar YouTube", use_container_width=True):
            st.session_state.youtube_connected = False
            st.session_state.youtube_channel   = None
            st.session_state.youtube_manager   = None
            st.rerun()
