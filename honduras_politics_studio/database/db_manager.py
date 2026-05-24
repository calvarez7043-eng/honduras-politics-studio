"""
database/db_manager.py
──────────────────────
Gestión de base de datos SQLite para Honduras Politics AI Studio.
Almacena noticias, proyectos, guiones generados e historial de publicaciones.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from loguru import logger


DB_PATH = Path(__file__).parent.parent / "data" / "studio.db"


class DatabaseManager:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def initialize(self):
        """Crear todas las tablas si no existen."""
        with self._get_conn() as conn:
            conn.executescript("""
            -- ── Noticias scrapeadas ──────────────────────────────
            CREATE TABLE IF NOT EXISTS news (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source      TEXT NOT NULL,
                title       TEXT NOT NULL,
                url         TEXT UNIQUE,
                content     TEXT,
                summary     TEXT,
                image_url   TEXT,
                published   TEXT,
                scraped_at  TEXT DEFAULT (datetime('now')),
                category    TEXT,
                tags        TEXT,        -- JSON array
                bias_score  REAL,        -- -1 (izq) a 1 (der)
                viral_score REAL,        -- 0 a 10
                is_processed INTEGER DEFAULT 0,
                is_starred   INTEGER DEFAULT 0
            );

            -- ── Proyectos de video ───────────────────────────────
            CREATE TABLE IF NOT EXISTS projects (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                description TEXT,
                status      TEXT DEFAULT 'draft', -- draft|ready|published
                news_ids    TEXT,   -- JSON array de IDs de noticias
                created_at  TEXT DEFAULT (datetime('now')),
                updated_at  TEXT DEFAULT (datetime('now'))
            );

            -- ── Contenido generado ───────────────────────────────
            CREATE TABLE IF NOT EXISTS generated_content (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id     INTEGER,
                project_id  INTEGER,
                type        TEXT NOT NULL, -- script|title|description|thumbnail_prompt|short
                style       TEXT,          -- aggressive|investigative|neutral|sarcastic
                content     TEXT NOT NULL,
                model_used  TEXT,
                created_at  TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (news_id) REFERENCES news(id),
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            -- ── Publicaciones YouTube ────────────────────────────
            CREATE TABLE IF NOT EXISTS youtube_uploads (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id   INTEGER,
                video_id     TEXT,        -- YouTube video ID
                title        TEXT,
                description  TEXT,
                tags         TEXT,        -- JSON
                thumbnail_url TEXT,
                status       TEXT,        -- uploaded|scheduled|published
                scheduled_at TEXT,
                uploaded_at  TEXT DEFAULT (datetime('now')),
                views        INTEGER DEFAULT 0,
                likes        INTEGER DEFAULT 0,
                comments     INTEGER DEFAULT 0,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            -- ── Caché de fuentes RSS ─────────────────────────────
            CREATE TABLE IF NOT EXISTS rss_cache (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source_key  TEXT NOT NULL,
                last_fetched TEXT,
                item_count  INTEGER DEFAULT 0
            );

            -- ── Log de actividad ─────────────────────────────────
            CREATE TABLE IF NOT EXISTS activity_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                action      TEXT NOT NULL,
                details     TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            );
            """)
        logger.info(f"Base de datos inicializada en: {self.db_path}")

    # ── NOTICIAS ───────────────────────────────────────────────

    def save_news(self, articles: List[Dict]) -> int:
        """Guardar lista de noticias. Devuelve cantidad insertada."""
        inserted = 0
        with self._get_conn() as conn:
            for a in articles:
                try:
                    conn.execute("""
                        INSERT OR IGNORE INTO news
                            (source, title, url, content, summary, image_url,
                             published, category, tags, bias_score, viral_score)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """, (
                        a.get("source", ""),
                        a.get("title", ""),
                        a.get("url", ""),
                        a.get("content", ""),
                        a.get("summary", ""),
                        a.get("image_url", ""),
                        a.get("published", datetime.now().isoformat()),
                        a.get("category", ""),
                        json.dumps(a.get("tags", []), ensure_ascii=False),
                        a.get("bias_score"),
                        a.get("viral_score"),
                    ))
                    if conn.execute("SELECT changes()").fetchone()[0]:
                        inserted += 1
                except Exception as e:
                    logger.error(f"Error guardando noticia '{a.get('title')}': {e}")
        return inserted

    def get_news(
        self,
        limit: int = 50,
        offset: int = 0,
        source: Optional[str] = None,
        starred_only: bool = False,
        search: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Dict]:
        query = "SELECT * FROM news WHERE 1=1"
        params: List[Any] = []
        if source:
            query += " AND source = ?"
            params.append(source)
        if starred_only:
            query += " AND is_starred = 1"
        if search:
            query += " AND (title LIKE ? OR content LIKE ?)"
            params += [f"%{search}%", f"%{search}%"]
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY scraped_at DESC LIMIT ? OFFSET ?"
        params += [limit, offset]
        with self._get_conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_news_by_id(self, news_id: int) -> Optional[Dict]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM news WHERE id=?", (news_id,)).fetchone()
        return dict(row) if row else None

    def update_news(self, news_id: int, **fields):
        sets = ", ".join(f"{k}=?" for k in fields)
        vals = list(fields.values()) + [news_id]
        with self._get_conn() as conn:
            conn.execute(f"UPDATE news SET {sets} WHERE id=?", vals)

    def star_news(self, news_id: int, starred: bool = True):
        self.update_news(news_id, is_starred=int(starred))

    def count_news(self) -> Dict[str, int]:
        with self._get_conn() as conn:
            total  = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
            today  = conn.execute(
                "SELECT COUNT(*) FROM news WHERE date(scraped_at)=date('now')"
            ).fetchone()[0]
            viral  = conn.execute(
                "SELECT COUNT(*) FROM news WHERE viral_score>=7"
            ).fetchone()[0]
        return {"total": total, "today": today, "viral": viral}

    # ── PROYECTOS ──────────────────────────────────────────────

    def create_project(self, name: str, description: str = "", news_ids: List[int] = None) -> int:
        with self._get_conn() as conn:
            cur = conn.execute("""
                INSERT INTO projects (name, description, news_ids)
                VALUES (?, ?, ?)
            """, (name, description, json.dumps(news_ids or [])))
        return cur.lastrowid

    def get_projects(self, status: Optional[str] = None) -> List[Dict]:
        query = "SELECT * FROM projects"
        params = []
        if status:
            query += " WHERE status=?"
            params.append(status)
        query += " ORDER BY updated_at DESC"
        with self._get_conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_project(self, project_id: int) -> Optional[Dict]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        return dict(row) if row else None

    def update_project(self, project_id: int, **fields):
        fields["updated_at"] = datetime.now().isoformat()
        sets = ", ".join(f"{k}=?" for k in fields)
        vals = list(fields.values()) + [project_id]
        with self._get_conn() as conn:
            conn.execute(f"UPDATE projects SET {sets} WHERE id=?", vals)

    # ── CONTENIDO GENERADO ─────────────────────────────────────

    def save_content(
        self,
        content_type: str,
        content: str,
        news_id: Optional[int] = None,
        project_id: Optional[int] = None,
        style: Optional[str] = None,
        model: Optional[str] = None,
    ) -> int:
        with self._get_conn() as conn:
            cur = conn.execute("""
                INSERT INTO generated_content
                    (news_id, project_id, type, style, content, model_used)
                VALUES (?,?,?,?,?,?)
            """, (news_id, project_id, content_type, style, content, model))
        return cur.lastrowid

    def get_content_for_news(self, news_id: int) -> List[Dict]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM generated_content WHERE news_id=? ORDER BY created_at DESC",
                (news_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_content_for_project(self, project_id: int) -> List[Dict]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM generated_content WHERE project_id=? ORDER BY created_at DESC",
                (project_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ── YOUTUBE ────────────────────────────────────────────────

    def save_upload(self, data: Dict) -> int:
        with self._get_conn() as conn:
            cur = conn.execute("""
                INSERT INTO youtube_uploads
                    (project_id, video_id, title, description, tags,
                     thumbnail_url, status, scheduled_at)
                VALUES (?,?,?,?,?,?,?,?)
            """, (
                data.get("project_id"),
                data.get("video_id"),
                data.get("title"),
                data.get("description"),
                json.dumps(data.get("tags", [])),
                data.get("thumbnail_url"),
                data.get("status", "uploaded"),
                data.get("scheduled_at"),
            ))
        return cur.lastrowid

    def get_uploads(self, limit: int = 20) -> List[Dict]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM youtube_uploads ORDER BY uploaded_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ── ACTIVIDAD ──────────────────────────────────────────────

    def log_activity(self, action: str, details: str = ""):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO activity_log (action, details) VALUES (?,?)",
                (action, details)
            )

    def get_recent_activity(self, limit: int = 20) -> List[Dict]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ── ESTADÍSTICAS ───────────────────────────────────────────

    def get_stats(self) -> Dict:
        with self._get_conn() as conn:
            news_count    = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
            project_count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
            content_count = conn.execute("SELECT COUNT(*) FROM generated_content").fetchone()[0]
            upload_count  = conn.execute("SELECT COUNT(*) FROM youtube_uploads").fetchone()[0]
            sources       = conn.execute(
                "SELECT source, COUNT(*) as cnt FROM news GROUP BY source ORDER BY cnt DESC LIMIT 10"
            ).fetchall()
        return {
            "news":     news_count,
            "projects": project_count,
            "content":  content_count,
            "uploads":  upload_count,
            "top_sources": [dict(r) for r in sources],
        }
