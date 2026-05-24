"""
thumbnail_generator.py
───────────────────────
Generación y búsqueda de imágenes para thumbnails y visuales del video.
Soporta: DALL-E 3, búsqueda en Pexels, Unsplash y Pixabay.
Además genera thumbnails profesionales con PIL.
"""

import os
import io
import json
import base64
import requests
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from loguru import logger

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    logger.warning("Pillow no instalado. Generación de thumbnails limitada.")

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


# ── Configuración ─────────────────────────────────────────────────────────────

EXPORTS_DIR = Path("exports/thumbnails")
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Paletas de colores para thumbnails políticos
COLOR_PALETTES = {
    "power_red": {
        "bg": (15, 10, 20),
        "accent1": (220, 30, 30),
        "accent2": (255, 80, 0),
        "text": (255, 255, 255),
        "shadow": (180, 0, 0),
    },
    "authority_blue": {
        "bg": (5, 15, 40),
        "accent1": (30, 100, 220),
        "accent2": (0, 200, 255),
        "text": (255, 255, 255),
        "shadow": (0, 50, 150),
    },
    "corruption_gold": {
        "bg": (20, 15, 5),
        "accent1": (200, 150, 0),
        "accent2": (255, 200, 0),
        "text": (255, 255, 255),
        "shadow": (100, 70, 0),
    },
    "danger_dark": {
        "bg": (10, 10, 10),
        "accent1": (180, 0, 0),
        "accent2": (255, 50, 50),
        "text": (255, 240, 0),
        "shadow": (100, 0, 0),
    },
}

# Emojis/iconos para tipos de noticia
NEWS_ICONS = {
    "corrupción": "💰",
    "política": "🏛️",
    "seguridad": "🚨",
    "economía": "📉",
    "elecciones": "🗳️",
    "internacional": "🌎",
    "escándalo": "⚡",
    "urgente": "🔴",
}


class ThumbnailGenerator:
    """
    Generador de thumbnails y recursos visuales para YouTube.
    """

    def __init__(
        self,
        openai_key: Optional[str] = None,
        pexels_key: Optional[str] = None,
        unsplash_key: Optional[str] = None,
        pixabay_key: Optional[str] = None,
    ):
        self.openai_key   = openai_key   or os.getenv("OPENAI_API_KEY", "")
        self.pexels_key   = pexels_key   or os.getenv("PEXELS_API_KEY", "")
        self.unsplash_key = unsplash_key or os.getenv("UNSPLASH_ACCESS_KEY", "")
        self.pixabay_key  = pixabay_key  or os.getenv("PIXABAY_API_KEY", "")

        if self.openai_key and HAS_OPENAI:
            self.openai = OpenAI(api_key=self.openai_key)
        else:
            self.openai = None

    # ── Búsqueda de imágenes de stock ──────────────────────────────────────────

    def search_pexels(self, query: str, count: int = 6) -> List[Dict]:
        """Buscar imágenes en Pexels."""
        if not self.pexels_key:
            return []
        try:
            resp = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": self.pexels_key},
                params={"query": query, "per_page": count, "orientation": "landscape"},
                timeout=10,
            )
            data = resp.json()
            return [
                {
                    "source": "Pexels",
                    "url": p["src"]["large"],
                    "thumb": p["src"]["medium"],
                    "photographer": p["photographer"],
                    "width": p["width"],
                    "height": p["height"],
                    "alt": p.get("alt", query),
                }
                for p in data.get("photos", [])
            ]
        except Exception as e:
            logger.error(f"Error Pexels: {e}")
            return []

    def search_unsplash(self, query: str, count: int = 6) -> List[Dict]:
        """Buscar imágenes en Unsplash."""
        if not self.unsplash_key:
            return []
        try:
            resp = requests.get(
                "https://api.unsplash.com/search/photos",
                headers={"Authorization": f"Client-ID {self.unsplash_key}"},
                params={"query": query, "per_page": count, "orientation": "landscape"},
                timeout=10,
            )
            data = resp.json()
            return [
                {
                    "source": "Unsplash",
                    "url": p["urls"]["regular"],
                    "thumb": p["urls"]["small"],
                    "photographer": p["user"]["name"],
                    "width": p["width"],
                    "height": p["height"],
                    "alt": p.get("alt_description", query) or query,
                }
                for p in data.get("results", [])
            ]
        except Exception as e:
            logger.error(f"Error Unsplash: {e}")
            return []

    def search_pixabay(self, query: str, count: int = 6) -> List[Dict]:
        """Buscar imágenes en Pixabay."""
        if not self.pixabay_key:
            return []
        try:
            resp = requests.get(
                "https://pixabay.com/api/",
                params={
                    "key": self.pixabay_key,
                    "q": query,
                    "per_page": count,
                    "image_type": "photo",
                    "orientation": "horizontal",
                    "lang": "es",
                },
                timeout=10,
            )
            data = resp.json()
            return [
                {
                    "source": "Pixabay",
                    "url": p["largeImageURL"],
                    "thumb": p["webformatURL"],
                    "photographer": p["user"],
                    "width": p["imageWidth"],
                    "height": p["imageHeight"],
                    "alt": query,
                }
                for p in data.get("hits", [])
            ]
        except Exception as e:
            logger.error(f"Error Pixabay: {e}")
            return []

    def search_all_sources(self, query: str, count_per_source: int = 4) -> List[Dict]:
        """Buscar imágenes en todas las fuentes disponibles."""
        results = []
        results.extend(self.search_pexels(query, count_per_source))
        results.extend(self.search_unsplash(query, count_per_source))
        results.extend(self.search_pixabay(query, count_per_source))
        logger.info(f"Encontradas {len(results)} imágenes para '{query}'")
        return results

    # ── Generación con DALL-E ─────────────────────────────────────────────────

    def generate_with_dalle(
        self,
        prompt: str,
        size: str = "1792x1024",
        quality: str = "hd",
    ) -> Optional[Dict]:
        """
        Generar imagen con DALL-E 3.
        
        Args:
            prompt: Descripción de la imagen en inglés
            size: 1024x1024 | 1792x1024 | 1024x1792
            quality: standard | hd
        
        Returns:
            Dict con url, b64 y metadatos
        """
        if not self.openai:
            logger.warning("OpenAI no configurado para generación de imágenes")
            return None
        try:
            resp = self.openai.images.generate(
                model="dall-e-3",
                prompt=prompt[:4000],
                size=size,
                quality=quality,
                n=1,
                response_format="url",
            )
            image_url = resp.data[0].url
            revised   = resp.data[0].revised_prompt

            # Descargar imagen
            img_data = requests.get(image_url, timeout=30).content
            filename = f"dalle_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = EXPORTS_DIR / filename
            filepath.write_bytes(img_data)

            logger.info(f"Imagen DALL-E generada: {filepath}")
            return {
                "source":         "DALL-E 3",
                "url":            image_url,
                "local_path":     str(filepath),
                "revised_prompt": revised,
                "size":           size,
            }
        except Exception as e:
            logger.error(f"Error generando con DALL-E: {e}")
            return None

    # ── Composición de thumbnails con PIL ─────────────────────────────────────

    def create_thumbnail(
        self,
        background_path: Optional[str],
        main_text: str,
        subtitle: str = "",
        palette_name: str = "power_red",
        news_category: str = "política",
        output_path: Optional[str] = None,
        emoji: str = "",
    ) -> Optional[str]:
        """
        Crear thumbnail profesional de YouTube (1280x720).
        
        Args:
            background_path: Imagen de fondo (None = fondo sólido con gradiente)
            main_text:       Texto principal grande
            subtitle:        Subtítulo opcional
            palette_name:    Nombre de la paleta de colores
            news_category:   Categoría de la noticia (para emoji automático)
            output_path:     Ruta de salida (None = auto)
            emoji:           Emoji a mostrar (None = automático)
        
        Returns:
            Ruta al thumbnail generado
        """
        if not HAS_PIL:
            logger.error("PIL no disponible para generación de thumbnails")
            return None

        WIDTH, HEIGHT = 1280, 720
        palette = COLOR_PALETTES.get(palette_name, COLOR_PALETTES["power_red"])

        # ── Base: imagen de fondo o gradiente ───────────────────────
        if background_path and Path(background_path).exists():
            bg = Image.open(background_path).convert("RGB")
            bg = bg.resize((WIDTH, HEIGHT), Image.LANCZOS)
            # Oscurecer para que el texto sea legible
            enhancer = ImageEnhance.Brightness(bg)
            bg = enhancer.enhance(0.4)
            # Tinte de color
            overlay = Image.new("RGB", (WIDTH, HEIGHT), palette["accent1"])
            bg = Image.blend(bg, overlay, alpha=0.3)
        else:
            # Gradiente programático
            bg = self._create_gradient(WIDTH, HEIGHT, palette)

        # ── Overlay de gradiente negro en la parte inferior ─────────
        overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        draw_ov = ImageDraw.Draw(overlay)
        for y in range(HEIGHT // 2, HEIGHT):
            alpha = int(200 * (y - HEIGHT // 2) / (HEIGHT // 2))
            draw_ov.line([(0, y), (WIDTH, y)], fill=(0, 0, 0, alpha))
        bg = bg.convert("RGBA")
        bg = Image.alpha_composite(bg, overlay)
        bg = bg.convert("RGB")

        draw = ImageDraw.Draw(bg)

        # ── Barra lateral de acento ──────────────────────────────────
        draw.rectangle([(0, 0), (8, HEIGHT)], fill=palette["accent1"])

        # ── Emoji / icono ────────────────────────────────────────────
        if not emoji:
            emoji = NEWS_ICONS.get(news_category, "🔴")

        # ── Fuentes ──────────────────────────────────────────────────
        font_xl   = self._load_font(80)
        font_lg   = self._load_font(56)
        font_md   = self._load_font(36)
        font_sm   = self._load_font(28)

        # ── Texto principal con sombra ───────────────────────────────
        main_lines = self._wrap_text(main_text.upper(), font_lg, WIDTH - 120)
        y_pos = HEIGHT - 80 - (len(main_lines) * 65) - (50 if subtitle else 0)

        for line in main_lines:
            # Sombra
            draw.text((62, y_pos + 3), line, font=font_lg, fill=palette["shadow"])
            # Texto
            draw.text((60, y_pos), line, font=font_lg, fill=palette["text"])
            y_pos += 68

        # ── Subtítulo ────────────────────────────────────────────────
        if subtitle:
            draw.text(
                (62, y_pos + 5),
                subtitle[:80],
                font=font_md,
                fill=(200, 200, 200),
            )

        # ── Badge "EXCLUSIVO" o categoría ────────────────────────────
        badge_text = news_category.upper()
        badge_w = len(badge_text) * 14 + 30
        draw.rounded_rectangle(
            [(20, 20), (20 + badge_w, 60)],
            radius=6,
            fill=palette["accent1"],
        )
        draw.text(
            (20 + 15, 25),
            badge_text,
            font=font_sm,
            fill=palette["text"],
        )

        # ── Emoji grande decorativo ──────────────────────────────────
        try:
            draw.text((WIDTH - 150, 20), emoji, font=font_xl, fill=palette["text"])
        except Exception:
            pass  # Algunos sistemas no soportan emojis en PIL

        # ── Guardar ──────────────────────────────────────────────────
        if not output_path:
            filename  = f"thumbnail_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            output_path = str(EXPORTS_DIR / filename)

        bg.save(output_path, "JPEG", quality=95, optimize=True)
        logger.info(f"Thumbnail guardado en: {output_path}")
        return output_path

    def _create_gradient(self, width: int, height: int, palette: Dict) -> Image.Image:
        """Crear imagen con gradiente de colores."""
        img  = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)
        bg   = palette["bg"]
        acc  = palette["accent1"]
        for x in range(width):
            ratio = x / width
            r = int(bg[0] * (1 - ratio) + acc[0] * ratio * 0.3)
            g = int(bg[1] * (1 - ratio) + acc[1] * ratio * 0.3)
            b = int(bg[2] * (1 - ratio) + acc[2] * ratio * 0.3)
            draw.line([(x, 0), (x, height)], fill=(r, g, b))
        return img

    def _load_font(self, size: int) -> "ImageFont":
        """Cargar fuente del sistema con fallback."""
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        for fp in font_paths:
            if Path(fp).exists():
                try:
                    return ImageFont.truetype(fp, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    def _wrap_text(self, text: str, font, max_width: int) -> List[str]:
        """Dividir texto en líneas que caben en el ancho dado."""
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            # Estimación simple del ancho (8px por char * size)
            if len(test) * 12 <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines[:3]  # Máximo 3 líneas

    # ── Secuencia visual para el video ────────────────────────────────────────

    def generate_visual_sequence(self, script: str, count: int = 8) -> List[Dict]:
        """
        Generar lista de búsquedas de imágenes para cada sección del guion.
        Útil para armar la secuencia de B-roll del video.
        """
        sections = [
            {"timestamp": "00:00", "type": "intro",     "query": "political news honduras"},
            {"timestamp": "00:30", "type": "context",   "query": "honduras government parliament"},
            {"timestamp": "02:00", "type": "evidence",  "query": "corruption documents investigation"},
            {"timestamp": "04:00", "type": "interview", "query": "press conference microphone"},
            {"timestamp": "06:00", "type": "data",      "query": "financial data charts economics"},
            {"timestamp": "08:00", "type": "reaction",  "query": "protest crowd people reaction"},
            {"timestamp": "09:30", "type": "conclusion","query": "honduras flag justice"},
            {"timestamp": "10:00", "type": "outro",     "query": "honduras nature tegucigalpa"},
        ]
        return sections[:count]

    def download_image(self, url: str, filename: Optional[str] = None) -> Optional[str]:
        """Descargar imagen desde URL y guardar localmente."""
        try:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
            if not filename:
                ext      = url.split(".")[-1].split("?")[0] or "jpg"
                filename = f"img_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
            filepath = EXPORTS_DIR / filename
            filepath.write_bytes(resp.content)
            return str(filepath)
        except Exception as e:
            logger.error(f"Error descargando imagen {url}: {e}")
            return None
