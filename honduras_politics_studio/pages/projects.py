"""
pages/projects.py — Gestión de proyectos de video multi-noticia.
"""
import json
import streamlit as st
from database.db_manager import DatabaseManager


STATUS_COLORS = {
    "draft":     "#f59e0b",
    "ready":     "#22c55e",
    "published": "#3b82f6",
}
STATUS_LABELS = {
    "draft": "📝 Borrador", "ready": "✅ Listo", "published": "▶️ Publicado",
}


def render_projects(db: DatabaseManager):
    col_list, col_detail = st.columns([2, 3])

    with col_list:
        st.markdown("""
        <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:1rem;">
        📁 MIS PROYECTOS
        </h3>""", unsafe_allow_html=True)

        # Crear nuevo proyecto
        with st.expander("➕ Nuevo Proyecto", expanded=False):
            proj_name  = st.text_input("Nombre del proyecto", placeholder="Investigación corrupcón CONATEL...")
            proj_desc  = st.text_area("Descripción", height=80)
            news_list  = db.get_news(limit=50)
            news_opts  = {f"[{n['source']}] {n['title'][:60]}": n["id"] for n in news_list}
            sel_news   = st.multiselect("Noticias para incluir", list(news_opts.keys()))
            if st.button("✓ Crear Proyecto", use_container_width=True):
                if proj_name:
                    sel_ids = [news_opts[k] for k in sel_news]
                    pid = db.create_project(proj_name, proj_desc, sel_ids)
                    db.log_activity("crear_proyecto", f"Proyecto '{proj_name}' ID {pid}")
                    st.success(f"✓ Proyecto creado (ID: {pid})")
                    st.rerun()
                else:
                    st.error("El nombre es obligatorio")

        # Lista de proyectos
        projects = db.get_projects()
        if not projects:
            st.info("No hay proyectos. Crea tu primero.")
        else:
            for proj in projects:
                status_color = STATUS_COLORS.get(proj["status"], "#475569")
                status_label = STATUS_LABELS.get(proj["status"], proj["status"])
                news_count   = len(json.loads(proj.get("news_ids") or "[]"))
                updated      = proj.get("updated_at", "")[:10]

                is_selected  = (st.session_state.get("selected_project_id") == proj["id"])
                border = "border: 1px solid #3b82f6 !important;" if is_selected else ""

                st.markdown(f"""
                <div class="news-card" style="{border}">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                        <div>
                            <div style="font-weight:700;color:#f1f5f9;margin-bottom:0.25rem;">
                                {proj['name'][:50]}
                            </div>
                            <div style="font-size:0.75rem;color:#475569;">{updated} · {news_count} noticias</div>
                        </div>
                        <span style="font-size:0.7rem;color:{status_color};font-weight:700;">{status_label}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    if st.button("📂 Abrir", key=f"open_proj_{proj['id']}", use_container_width=True):
                        st.session_state.selected_project_id = proj["id"]
                        st.rerun()
                with col_b:
                    status_opts = ["draft", "ready", "published"]
                    next_status = status_opts[(status_opts.index(proj["status"]) + 1) % 3]
                    if st.button(f"→ {STATUS_LABELS[next_status].split()[1]}", key=f"status_{proj['id']}", use_container_width=True):
                        db.update_project(proj["id"], status=next_status)
                        st.rerun()
                with col_c:
                    if st.button("🎬 Estudio", key=f"studio_{proj['id']}", use_container_width=True):
                        st.session_state.selected_project_id = proj["id"]
                        st.session_state.current_page = "estudio"
                        st.rerun()

    # ── Detalle del proyecto ──────────────────────────────────
    with col_detail:
        proj_id = st.session_state.get("selected_project_id")
        if not proj_id:
            st.markdown("""
            <div style="
                display:flex;flex-direction:column;align-items:center;justify-content:center;
                height:400px;color:#475569;text-align:center;
            ">
                <div style="font-size:3rem;margin-bottom:1rem;">📁</div>
                <div style="font-size:1rem;font-family:'Bebas Neue',sans-serif;letter-spacing:.1em;">
                    SELECCIONA UN PROYECTO
                </div>
                <div style="font-size:0.8rem;margin-top:.5rem;">
                    Crea un nuevo proyecto o abre uno existente
                </div>
            </div>
            """, unsafe_allow_html=True)
            return

        proj = db.get_project(proj_id)
        if not proj:
            st.error("Proyecto no encontrado")
            return

        st.markdown(f"""
        <h3 style="font-family:'Bebas Neue',sans-serif;letter-spacing:.05em;color:#f1f5f9;margin-bottom:.5rem;">
        {proj['name'].upper()}
        </h3>
        """, unsafe_allow_html=True)
        st.caption(proj.get("description") or "Sin descripción")

        # Noticias del proyecto
        news_ids = json.loads(proj.get("news_ids") or "[]")
        if news_ids:
            st.markdown("**📰 Noticias incluidas:**")
            for nid in news_ids:
                article = db.get_news_by_id(nid)
                if article:
                    st.markdown(f"""
                    <div class="news-card" style="padding:.75rem 1rem;margin-bottom:.5rem;">
                        <span style="font-size:.7rem;color:#3b82f6;">{article['source'].upper()}</span><br>
                        <span style="font-weight:600;color:#f1f5f9;">{article['title'][:80]}</span>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Este proyecto no tiene noticias asignadas.")

        # Contenido generado para el proyecto
        content_list = db.get_content_for_project(proj_id)
        if content_list:
            st.markdown("**🎬 Contenido generado:**")
            for c in content_list:
                with st.expander(f"[{c['type'].upper()}] {c.get('style','—')} — {c['created_at'][:16]}"):
                    st.text_area("", c["content"][:1000], height=150, key=f"cnt_{c['id']}")

        # Acciones del proyecto
        st.markdown("---")
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            if st.button("📝 Generar Guion del Proyecto", use_container_width=True, type="primary"):
                st.info("Abre el Estudio de Contenido para generar el guion completo")
        with col_g2:
            if st.button("📦 Exportar Proyecto ZIP", use_container_width=True):
                import io, zipfile
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w") as zf:
                    info = json.dumps(proj, indent=2, ensure_ascii=False, default=str)
                    zf.writestr("proyecto.json", info)
                    for c in content_list:
                        fname = f"{c['type']}_{c.get('style','')}.txt"
                        zf.writestr(fname, c["content"])
                buf.seek(0)
                st.download_button(
                    "📥 Descargar ZIP del Proyecto",
                    data=buf.getvalue(),
                    file_name=f"proyecto_{proj_id}.zip",
                    mime="application/zip",
                )
