"""
youtube_manager.py
──────────────────
Integración completa con YouTube Data API v3.
Maneja autenticación OAuth2, subida de videos, thumbnails,
programación y análisis de estadísticas.
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone
from loguru import logger

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
    import pickle
    HAS_YOUTUBE = True
except ImportError:
    HAS_YOUTUBE = False
    logger.warning("google-api-python-client no instalado. YouTube API deshabilitada.")


# ── Configuración OAuth ────────────────────────────────────────────────────────

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtubepartner",
]

TOKEN_PATH   = Path("data/youtube_token.pickle")
SECRETS_PATH = Path("data/client_secrets.json")

# Categorías de YouTube (IDs)
YOUTUBE_CATEGORIES = {
    "Noticias y política": "25",
    "Entretenimiento":     "24",
    "Educación":           "27",
    "Personas y blogs":    "22",
    "Ciencia y tecnología":"28",
}

# Privacidad
PRIVACY_OPTIONS = ["public", "private", "unlisted"]


class YouTubeManager:
    """
    Gestor completo de YouTube API.
    Requiere credenciales OAuth2 de Google Cloud Console.
    """

    def __init__(self):
        self.service      = None
        self.credentials  = None
        self._authenticated = False

    # ── Autenticación ──────────────────────────────────────────────────────────

    def authenticate(self, client_secrets_path: Optional[str] = None) -> bool:
        """
        Autenticar con YouTube API usando OAuth2.
        Abre navegador para login si no hay token guardado.
        """
        if not HAS_YOUTUBE:
            logger.error("Librería Google API no instalada")
            return False

        secrets_file = Path(client_secrets_path or SECRETS_PATH)
        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)

        creds = None

        # Cargar token existente
        if TOKEN_PATH.exists():
            try:
                with open(TOKEN_PATH, "rb") as f:
                    creds = pickle.load(f)
                logger.info("Token de YouTube cargado desde caché")
            except Exception as e:
                logger.warning(f"Error cargando token: {e}")

        # Refrescar o autenticar
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    logger.info("Token de YouTube refrescado")
                except Exception as e:
                    logger.warning(f"Error refrescando token: {e}")
                    creds = None

            if not creds:
                if not secrets_file.exists():
                    logger.error(
                        f"No se encontró client_secrets.json en {secrets_file}. "
                        "Descárgalo de Google Cloud Console."
                    )
                    return False
                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(secrets_file), SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                    logger.info("Autenticación YouTube completada")
                except Exception as e:
                    logger.error(f"Error en autenticación OAuth: {e}")
                    return False

            # Guardar token
            with open(TOKEN_PATH, "wb") as f:
                pickle.dump(creds, f)

        self.credentials   = creds
        self.service       = build("youtube", "v3", credentials=creds)
        self._authenticated = True
        logger.info("YouTube API conectada exitosamente")
        return True

    def is_authenticated(self) -> bool:
        return self._authenticated and self.service is not None

    def get_channel_info(self) -> Optional[Dict]:
        """Obtener información del canal autenticado."""
        if not self.is_authenticated():
            return None
        try:
            resp = self.service.channels().list(
                part="snippet,statistics,contentDetails",
                mine=True
            ).execute()
            if resp.get("items"):
                ch = resp["items"][0]
                stats = ch.get("statistics", {})
                return {
                    "id":          ch["id"],
                    "name":        ch["snippet"]["title"],
                    "description": ch["snippet"]["description"],
                    "subscribers": int(stats.get("subscriberCount", 0)),
                    "views":       int(stats.get("viewCount", 0)),
                    "videos":      int(stats.get("videoCount", 0)),
                    "thumbnail":   ch["snippet"]["thumbnails"]["default"]["url"],
                    "created_at":  ch["snippet"]["publishedAt"],
                }
        except Exception as e:
            logger.error(f"Error obteniendo info del canal: {e}")
        return None

    # ── Subida de videos ───────────────────────────────────────────────────────

    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        category_id: str = "25",
        privacy: str = "private",
        scheduled_at: Optional[datetime] = None,
        thumbnail_path: Optional[str] = None,
        notify_subscribers: bool = True,
        made_for_kids: bool = False,
    ) -> Dict:
        """
        Subir video a YouTube.
        
        Args:
            video_path:   Ruta al archivo de video
            title:        Título del video (máx 100 chars)
            description:  Descripción (máx 5000 chars)
            tags:         Lista de tags (máx 500 chars total)
            category_id:  ID de categoría YouTube (25 = Noticias y política)
            privacy:      public|private|unlisted
            scheduled_at: Si se indica, el video se programa para esa fecha
            thumbnail_path: Ruta al thumbnail personalizado
            notify_subscribers: Notificar a suscriptores
            made_for_kids: Contenido para niños (normalmente False)
        
        Returns:
            Dict con video_id, url y estado
        """
        if not self.is_authenticated():
            return {"error": "No autenticado con YouTube"}
        if not Path(video_path).exists():
            return {"error": f"Video no encontrado: {video_path}"}

        # Configurar programación
        status_body = {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
        }
        if scheduled_at and privacy != "public":
            status_body["publishAt"] = scheduled_at.isoformat()
            status_body["privacyStatus"] = "private"

        body = {
            "snippet": {
                "title":       title[:100],
                "description": description[:5000],
                "tags":        tags[:500],
                "categoryId":  category_id,
                "defaultLanguage": "es",
                "defaultAudioLanguage": "es",
            },
            "status": status_body,
        }

        media = MediaFileUpload(
            video_path,
            chunksize=5 * 1024 * 1024,  # 5 MB chunks
            resumable=True,
            mimetype="video/*",
        )

        try:
            request = self.service.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media,
                notifySubscribers=notify_subscribers,
            )

            response   = None
            error_cnt  = 0
            retry_excs = (Exception,)

            logger.info(f"Iniciando subida: {title}")
            while response is None:
                try:
                    status, response = request.next_chunk()
                    if status:
                        pct = int(status.progress() * 100)
                        logger.info(f"Subida: {pct}%")
                except Exception as e:
                    error_cnt += 1
                    if error_cnt > 5:
                        raise
                    logger.warning(f"Error temporal, reintentando: {e}")
                    time.sleep(2 ** error_cnt)

            video_id = response["id"]
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            logger.info(f"Video subido exitosamente: {video_url}")

            # Subir thumbnail si se proporciona
            if thumbnail_path and Path(thumbnail_path).exists():
                self.set_thumbnail(video_id, thumbnail_path)

            return {
                "video_id":  video_id,
                "url":       video_url,
                "title":     title,
                "status":    "uploaded",
                "privacy":   privacy,
                "scheduled": scheduled_at.isoformat() if scheduled_at else None,
            }

        except HttpError as e:
            logger.error(f"Error HTTP YouTube: {e}")
            return {"error": str(e), "status": "failed"}

    def set_thumbnail(self, video_id: str, thumbnail_path: str) -> bool:
        """Establecer thumbnail personalizado para un video."""
        if not self.is_authenticated():
            return False
        try:
            self.service.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path),
            ).execute()
            logger.info(f"Thumbnail establecido para video {video_id}")
            return True
        except Exception as e:
            logger.error(f"Error estableciendo thumbnail: {e}")
            return False

    def update_video(self, video_id: str, **updates) -> bool:
        """Actualizar metadatos de un video existente."""
        if not self.is_authenticated():
            return False
        try:
            # Primero obtener el video actual
            resp = self.service.videos().list(
                part="snippet,status", id=video_id
            ).execute()
            if not resp.get("items"):
                logger.error(f"Video {video_id} no encontrado")
                return False

            video = resp["items"][0]

            # Aplicar actualizaciones al snippet
            for key, val in updates.items():
                if key in video["snippet"]:
                    video["snippet"][key] = val

            self.service.videos().update(
                part="snippet,status",
                body={"id": video_id, "snippet": video["snippet"], "status": video["status"]},
            ).execute()
            logger.info(f"Video {video_id} actualizado")
            return True
        except Exception as e:
            logger.error(f"Error actualizando video: {e}")
            return False

    # ── Estadísticas ───────────────────────────────────────────────────────────

    def get_video_stats(self, video_ids: List[str]) -> List[Dict]:
        """Obtener estadísticas de múltiples videos."""
        if not self.is_authenticated() or not video_ids:
            return []
        try:
            resp = self.service.videos().list(
                part="statistics,snippet",
                id=",".join(video_ids[:50]),
            ).execute()
            stats = []
            for item in resp.get("items", []):
                s = item.get("statistics", {})
                stats.append({
                    "video_id":   item["id"],
                    "title":      item["snippet"]["title"],
                    "views":      int(s.get("viewCount", 0)),
                    "likes":      int(s.get("likeCount", 0)),
                    "comments":   int(s.get("commentCount", 0)),
                    "favorites":  int(s.get("favoriteCount", 0)),
                    "published":  item["snippet"]["publishedAt"],
                })
            return stats
        except Exception as e:
            logger.error(f"Error obteniendo stats: {e}")
            return []

    def get_channel_videos(self, max_results: int = 20) -> List[Dict]:
        """Obtener videos recientes del canal."""
        if not self.is_authenticated():
            return []
        try:
            # Buscar videos del canal
            search_resp = self.service.search().list(
                part="snippet",
                forMine=True,
                maxResults=max_results,
                type="video",
                order="date",
            ).execute()

            video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
            return self.get_video_stats(video_ids)
        except Exception as e:
            logger.error(f"Error obteniendo videos del canal: {e}")
            return []

    # ── Búsqueda de competencia ────────────────────────────────────────────────

    def search_competition(
        self,
        query: str = "Honduras política",
        max_results: int = 20,
        order: str = "viewCount",
    ) -> List[Dict]:
        """Buscar videos de la competencia en YouTube."""
        if not self.is_authenticated():
            return []
        try:
            resp = self.service.search().list(
                part="snippet",
                q=query,
                maxResults=max_results,
                type="video",
                order=order,
                relevanceLanguage="es",
                regionCode="HN",
            ).execute()

            results = []
            for item in resp.get("items", []):
                s = item["snippet"]
                results.append({
                    "video_id":    item["id"]["videoId"],
                    "title":       s.get("title", ""),
                    "channel":     s.get("channelTitle", ""),
                    "channel_id":  s.get("channelId", ""),
                    "description": s.get("description", "")[:200],
                    "thumbnail":   s["thumbnails"]["medium"]["url"],
                    "published":   s.get("publishedAt", ""),
                    "url":         f"https://www.youtube.com/watch?v={item['id']['videoId']}",
                })
            return results
        except Exception as e:
            logger.error(f"Error buscando competencia: {e}")
            return []

    def get_tags_suggestions(self, keyword: str) -> List[str]:
        """
        Generar lista de tags sugeridos para un video.
        (Combinación de variantes del keyword principal)
        """
        base_tags = [
            keyword,
            f"Honduras {keyword}",
            f"{keyword} Honduras 2024",
            f"política Honduras",
            "Honduras noticias hoy",
            "Honduras política 2024",
            "noticias Honduras",
            "Honduras gobierno",
            "Honduras congreso",
            "Tegucigalpa",
            "Honduras actualidad",
            f"Honduras {keyword} hoy",
        ]
        return list(dict.fromkeys(base_tags))[:30]  # Deduplicar, max 30


def create_client_secrets_template() -> Dict:
    """Template del archivo client_secrets.json para Google Cloud."""
    return {
        "installed": {
            "client_id": "TU_CLIENT_ID.apps.googleusercontent.com",
            "project_id": "tu-proyecto-id",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": "TU_CLIENT_SECRET",
            "redirect_uris": ["http://localhost"]
        }
    }
