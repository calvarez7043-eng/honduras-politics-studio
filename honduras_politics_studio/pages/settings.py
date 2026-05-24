"""
pages/settings.py — Configuración de API keys y preferencias.
"""
import os
import streamlit as st
from pathlib import Path


def render_settings():
    st.markdown("""
    <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:1rem;">
    🔑 API KEYS Y CONFIGURACIÓN
    </h3>""", unsafe_allow_html=True)

    st.info(
        "Las API keys se guardan en el archivo `.env` en la raíz del proyecto. "
        "Nunca las compartas públicamente."
    )

    env_path = Path(".env")
    existing_env = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, _, v = line.partition("=")
                existing_env[k.strip()] = v.strip()

    # ── IA ──────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🤖 Inteligencia Artificial")

    ai_provider = st.radio(
        "Proveedor de IA principal",
        ["openai", "anthropic", "gemini"],
        format_func=lambda x: {"openai": "OpenAI GPT-4o", "anthropic": "Anthropic Claude", "gemini": "Google Gemini"}[x],
        horizontal=True,
        index=["openai", "anthropic", "gemini"].index(
            st.session_state.get("ai_provider", "openai")
        ),
    )
    if ai_provider != st.session_state.get("ai_provider"):
        st.session_state.ai_provider = ai_provider

    col1, col2 = st.columns(2)
    with col1:
        openai_key = st.text_input(
            "🔑 OpenAI API Key",
            value=existing_env.get("OPENAI_API_KEY", ""),
            type="password",
            help="Obtener en: platform.openai.com/api-keys",
        )
        gemini_key = st.text_input(
            "🔑 Google Gemini API Key",
            value=existing_env.get("GEMINI_API_KEY", ""),
            type="password",
            help="Obtener en: aistudio.google.com",
        )
    with col2:
        anthropic_key = st.text_input(
            "🔑 Anthropic API Key",
            value=existing_env.get("ANTHROPIC_API_KEY", ""),
            type="password",
            help="Obtener en: console.anthropic.com",
        )

    # ── Noticias ─────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📰 Fuentes de Noticias")
    newsapi_key = st.text_input(
        "🔑 NewsAPI Key",
        value=existing_env.get("NEWSAPI_KEY", ""),
        type="password",
        help="Obtener en: newsapi.org (plan gratuito disponible)",
    )

    # ── Imágenes ─────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🖼️ Imágenes de Stock")
    col3, col4, col5 = st.columns(3)
    with col3:
        pexels_key = st.text_input(
            "🔑 Pexels API Key",
            value=existing_env.get("PEXELS_API_KEY", ""),
            type="password",
            help="Gratis en: pexels.com/api",
        )
    with col4:
        unsplash_key = st.text_input(
            "🔑 Unsplash Access Key",
            value=existing_env.get("UNSPLASH_ACCESS_KEY", ""),
            type="password",
            help="Gratis en: unsplash.com/developers",
        )
    with col5:
        pixabay_key = st.text_input(
            "🔑 Pixabay API Key",
            value=existing_env.get("PIXABAY_API_KEY", ""),
            type="password",
            help="Gratis en: pixabay.com/api/docs",
        )

    # ── YouTube ──────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### ▶️ YouTube API")
    col6, col7 = st.columns(2)
    with col6:
        yt_client_id = st.text_input(
            "YouTube Client ID",
            value=existing_env.get("YOUTUBE_CLIENT_ID", ""),
            type="password",
        )
    with col7:
        yt_client_secret = st.text_input(
            "YouTube Client Secret",
            value=existing_env.get("YOUTUBE_CLIENT_SECRET", ""),
            type="password",
        )

    # ── Preferencias ─────────────────────────────────────────
    st.markdown("---")
    st.markdown("### ⚙️ Preferencias del Sistema")
    col_pref1, col_pref2 = st.columns(2)
    with col_pref1:
        auto_refresh = st.checkbox(
            "Actualización automática cada 30 min",
            value=st.session_state.get("auto_refresh", True),
        )
        st.session_state.auto_refresh = auto_refresh

        scrape_interval = st.slider(
            "Intervalo de scraping (minutos)",
            min_value=15, max_value=120, value=30, step=15,
        )
    with col_pref2:
        default_script_style = st.selectbox(
            "Estilo de guion por defecto",
            ["aggressive", "investigative", "neutral", "sarcastic"],
            format_func=lambda x: {
                "aggressive": "🔥 Agresivo",
                "investigative": "🔍 Investigativo",
                "neutral": "📋 Neutral",
                "sarcastic": "😏 Sarcástico",
            }[x],
        )
        st.session_state.script_style = default_script_style

        default_duration = st.slider("Duración de guion por defecto (min)", 5, 30, 10)

    # ── Guardar ──────────────────────────────────────────────
    st.markdown("---")
    if st.button("💾 Guardar Configuración", use_container_width=True, type="primary"):
        env_content = f"""# Honduras Politics AI Studio — Configuración
# Generado automáticamente — NO compartir este archivo

# IA
OPENAI_API_KEY={openai_key}
ANTHROPIC_API_KEY={anthropic_key}
GEMINI_API_KEY={gemini_key}

# Noticias
NEWSAPI_KEY={newsapi_key}

# Imágenes
PEXELS_API_KEY={pexels_key}
UNSPLASH_ACCESS_KEY={unsplash_key}
PIXABAY_API_KEY={pixabay_key}

# YouTube
YOUTUBE_CLIENT_ID={yt_client_id}
YOUTUBE_CLIENT_SECRET={yt_client_secret}

# Scheduler
SCRAPE_INTERVAL_MINUTES={scrape_interval}
DEFAULT_SCRIPT_STYLE={default_script_style}
DEFAULT_VIDEO_DURATION={default_duration}
"""
        env_path.write_text(env_content)

        # Recargar variables de entorno
        from dotenv import load_dotenv
        load_dotenv(override=True)

        st.success("✓ Configuración guardada en .env")
        st.balloons()

    # ── Status de APIs ────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🟢 Estado de Conexiones")
    apis = [
        ("OpenAI",    openai_key,    "GPT-4o listo"),
        ("Anthropic", anthropic_key, "Claude listo"),
        ("Gemini",    gemini_key,    "Gemini listo"),
        ("NewsAPI",   newsapi_key,   "Feeds activados"),
        ("Pexels",    pexels_key,    "Imágenes disponibles"),
        ("Unsplash",  unsplash_key,  "Imágenes disponibles"),
        ("Pixabay",   pixabay_key,   "Imágenes disponibles"),
    ]
    cols = st.columns(4)
    for i, (name, key, ok_msg) in enumerate(apis):
        with cols[i % 4]:
            if key and len(key) > 5:
                st.success(f"✓ {name}")
            else:
                st.error(f"✗ {name}")

    # ── Instrucciones ────────────────────────────────────────
    st.markdown("---")
    with st.expander("📖 Guía de obtención de API Keys"):
        st.markdown("""
| API | Precio | Link |
|-----|--------|------|
| OpenAI GPT-4o | ~$5-20/mes | [platform.openai.com](https://platform.openai.com) |
| Anthropic Claude | ~$5-15/mes | [console.anthropic.com](https://console.anthropic.com) |
| Google Gemini | Gratis/Pro | [aistudio.google.com](https://aistudio.google.com) |
| NewsAPI | Gratis (100/day) | [newsapi.org](https://newsapi.org) |
| Pexels | Gratis | [pexels.com/api](https://pexels.com/api) |
| Unsplash | Gratis | [unsplash.com/developers](https://unsplash.com/developers) |
| Pixabay | Gratis | [pixabay.com/api/docs](https://pixabay.com/api/docs) |
| YouTube API | Gratis (quota) | [console.cloud.google.com](https://console.cloud.google.com) |

**Recomendación mínima para comenzar:** OpenAI + Pexels (ambos fáciles de obtener)
        """)
