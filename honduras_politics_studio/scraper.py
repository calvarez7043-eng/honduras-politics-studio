"""
scraper.py
──────────
Motor de scraping multi-fuente para medios hondureños y fuentes internacionales.
Soporta: RSS feeds, scraping HTML, NewsAPI y Google News.
"""

import re
import json
import time
import random
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

import requests
import feedparser
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

try:
    import trafilatura
    HAS_TRAFILATURA = True
except ImportError:
    HAS_TRAFILATURA = False

# ── Fuentes hondureñas ─────────────────────────────────────────────────────────

HONDURAS_SOURCES = {
    # ── Periódicos nacionales ────────────────────────────────
    "La Prensa": {
        "rss": "https://www.laprensa.hn/rss",
        "url": "https://www.laprensa.hn",
        "category": "nacional",
        "selectors": {
            "articles": "article, .article-item, .news-item",
            "title": "h1, h2, .title",
            "content": ".article-body, .content, .entry-content",
            "image": "img[src]",
        },
    },
    "El Heraldo": {
        "rss": "https://www.elheraldo.hn/feed/",
        "url": "https://www.elheraldo.hn",
        "category": "nacional",
        "selectors": {
            "articles": ".card, article",
            "title": "h1, h2",
            "content": ".article-content, .post-content",
            "image": "img",
        },
    },
    "Tiempo Digital": {
        "rss": "https://tiempo.hn/feed/",
        "url": "https://tiempo.hn",
        "category": "nacional",
    },
    "Criterio HN": {
        "rss": "https://criterio.hn/feed/",
        "url": "https://criterio.hn",
        "category": "politica",
    },
    "Confidencial HN": {
        "rss": "https://confidencialhn.com/feed/",
        "url": "https://confidencialhn.com",
        "category": "politica",
    },
    "Proceso Digital": {
        "rss": "https://proceso.hn/feed/",
        "url": "https://proceso.hn",
        "category": "politica",
    },
    "Radio América": {
        "rss": "https://radioamerica.hn/feed/",
        "url": "https://radioamerica.hn",
        "category": "nacional",
    },
    "Hable Como Habla": {
        "rss": "https://hablecomohablahn.com/feed/",
        "url": "https://hablecomohablahn.com",
        "category": "politica",
    },
    "El Pulso HN": {
        "rss": "https://elpulso.hn/feed/",
        "url": "https://elpulso.hn",
        "category": "investigacion",
    },
    "Diario El Mundo": {
        "rss": "https://elmundo.hn/feed/",
        "url": "https://elmundo.hn",
        "category": "nacional",
    },
    "CNN Español (HN)": {
        "rss": "https://cnnespanol.cnn.com/category/latinoamerica/centroamerica/feed/",
        "url": "https://cnnespanol.cnn.com",
        "category": "internacional",
    },
    "BBC Mundo": {
        "rss": "http://feeds.bbci.co.uk/mundo/rss.xml",
        "url": "https://www.bbc.com/mundo",
        "category": "internacional",
    },
    "Telesur": {
        "rss": "https://www.telesurtv.net/rss/america-latina",
        "url": "https://www.telesurtv.net",
        "category": "internacional",
    },
}

# Palabras clave para filtrar noticias relevantes sobre Honduras
HONDURAS_KEYWORDS = [
    "honduras", "hondureño", "tegucigalpa", "san pedro sula", "xiomara castro",
    "congreso nacional", "ministerio", "gobierno", "presidente", "diputado",
    "policía nacional", "fuerzas armadas", "narcotráfico", "corrupción",
    "economía", "crisis", "protesta", "manifestación", "elecciones",
    "partido nacional", "partido libre", "democracia cristiana",
    "tribunal supremo", "corte suprema", "ministerio público",
    "cnbs", "sinaí", "catracho", "lempira", "banco central",
]


class HondurasScraper:
    """
    Scraper multi-fuente con soporte para RSS, HTML y NewsAPI.
    Incluye rotación de user-agents, reintentos automáticos y
    filtrado de contenido relevante para Honduras.
    """

    def __init__(self, newsapi_key: Optional[str] = None):
        self.newsapi_key = newsapi_key
        try:
            self.ua = UserAgent()
        except Exception:
            self.ua = None
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(self._random_headers())
        session.timeout = 15
        return session

    def _random_headers(self) -> Dict:
        ua = (self.ua.random if self.ua else
              "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        return {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-HN,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
        }

    # ── Scraping RSS ───────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=5))
    def _fetch_rss(self, source_name: str, rss_url: str, category: str) -> List[Dict]:
        """Parsear feed RSS y devolver lista de artículos normalizados."""
        articles = []
        try:
            feed = feedparser.parse(rss_url)
            for entry in feed.entries[:20]:
                title   = entry.get("title", "").strip()
                url     = entry.get("link", "")
                content = entry.get("summary", entry.get("description", ""))

                # Limpiar HTML del summary
                content_clean = BeautifulSoup(content, "lxml").get_text(separator=" ")

                # Fecha de publicación
                published = self._parse_date(
                    entry.get("published", entry.get("updated", ""))
                )

                # Imagen del entry
                image_url = self._extract_entry_image(entry)

                # Tags
                tags = [t.get("term", "") for t in entry.get("tags", [])
                        if t.get("term")]

                articles.append({
                    "source": source_name,
                    "title": title,
                    "url": url,
                    "content": content_clean[:3000],
                    "summary": content_clean[:300],
                    "image_url": image_url,
                    "published": published,
                    "category": category,
                    "tags": tags,
                    "bias_score": None,
                    "viral_score": self._estimate_viral_score(title, content_clean),
                })
            logger.info(f"[RSS] {source_name}: {len(articles)} artículos")
        except Exception as e:
            logger.error(f"[RSS ERROR] {source_name}: {e}")
        return articles

    def _extract_entry_image(self, entry) -> str:
        """Extraer imagen del entry RSS."""
        # media:content
        if hasattr(entry, "media_content") and entry.media_content:
            return entry.media_content[0].get("url", "")
        # enclosures
        if hasattr(entry, "enclosures") and entry.enclosures:
            for enc in entry.enclosures:
                if "image" in enc.get("type", ""):
                    return enc.get("url", "")
        # og:image en el summary HTML
        if hasattr(entry, "summary"):
            soup = BeautifulSoup(entry.summary, "lxml")
            img  = soup.find("img")
            if img and img.get("src"):
                return img["src"]
        return ""

    # ── Scraping HTML ──────────────────────────────────────────

    def _fetch_article_content(self, url: str) -> str:
        """Extraer contenido completo de un artículo con trafilatura."""
        try:
            if HAS_TRAFILATURA:
                downloaded = trafilatura.fetch_url(url)
                if downloaded:
                    text = trafilatura.extract(downloaded)
                    return text or ""
            # Fallback: BeautifulSoup
            resp = self.session.get(url, timeout=10)
            soup = BeautifulSoup(resp.text, "lxml")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            return soup.get_text(separator="\n", strip=True)[:5000]
        except Exception as e:
            logger.debug(f"Error extrayendo contenido de {url}: {e}")
            return ""

    # ── NewsAPI ────────────────────────────────────────────────

    def _fetch_newsapi(self, query: str = "Honduras política") -> List[Dict]:
        """Buscar noticias via NewsAPI."""
        if not self.newsapi_key:
            return []
        articles = []
        try:
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": query,
                "language": "es",
                "sortBy": "publishedAt",
                "pageSize": 30,
                "apiKey": self.newsapi_key,
            }
            resp = self.session.get(url, params=params, timeout=15)
            data = resp.json()
            for a in data.get("articles", []):
                articles.append({
                    "source": f"NewsAPI – {a['source']['name']}",
                    "title": a.get("title", ""),
                    "url": a.get("url", ""),
                    "content": a.get("content", a.get("description", ""))[:3000],
                    "summary": a.get("description", "")[:300],
                    "image_url": a.get("urlToImage", ""),
                    "published": a.get("publishedAt", ""),
                    "category": "internacional",
                    "tags": [],
                    "bias_score": None,
                    "viral_score": self._estimate_viral_score(
                        a.get("title", ""), a.get("description", "")
                    ),
                })
            logger.info(f"[NewsAPI] {len(articles)} artículos encontrados")
        except Exception as e:
            logger.error(f"[NewsAPI ERROR]: {e}")
        return articles

    # ── Utilidades ─────────────────────────────────────────────

    def _parse_date(self, date_str: str) -> str:
        """Convertir string de fecha a formato ISO."""
        if not date_str:
            return datetime.now().isoformat()
        try:
            # feedparser ya devuelve struct_time
            import email.utils
            t = email.utils.parsedate_to_datetime(date_str)
            return t.isoformat()
        except Exception:
            try:
                from dateutil import parser as dparser
                return dparser.parse(date_str).isoformat()
            except Exception:
                return datetime.now().isoformat()

    def _estimate_viral_score(self, title: str, content: str) -> float:
        """
        Heurística rápida (sin IA) para estimar potencial viral 0-10.
        La IA en ai_processor.py genera el score final.
        """
        score = 5.0
        text = (title + " " + content).lower()

        viral_words = [
            "escándalo", "corrupción", "detención", "arresto", "crisis",
            "urgente", "exclusivo", "revelación", "destituido", "renuncia",
            "muerto", "asesinado", "fraude", "investigado", "denuncian",
            "protesta", "manifestación", "viral", "impactante", "sorpresa",
            "histórico", "primera vez", "nunca antes", "secreto", "filtración",
        ]
        for word in viral_words:
            if word in text:
                score += 0.4

        # Título con signos de interrogación o exclamación
        if "?" in title or "!" in title:
            score += 0.5
        # Título en mayúsculas parciales
        if sum(1 for c in title if c.isupper()) > len(title) * 0.3:
            score += 0.3

        return min(10.0, round(score, 1))

    def _is_relevant_for_honduras(self, article: Dict) -> bool:
        """Filtrar si la noticia es relevante para audiencia hondureña."""
        text = (
            article.get("title", "") + " " + article.get("content", "")
        ).lower()
        return any(kw in text for kw in HONDURAS_KEYWORDS)

    def _deduplicate(self, articles: List[Dict]) -> List[Dict]:
        """Eliminar duplicados por título similar."""
        seen_hashes = set()
        unique = []
        for a in articles:
            # Hash del título normalizado
            key = hashlib.md5(
                re.sub(r"\W+", "", a.get("title", "").lower()).encode()
            ).hexdigest()
            if key not in seen_hashes:
                seen_hashes.add(key)
                unique.append(a)
        return unique

    # ── API pública ────────────────────────────────────────────

    def scrape_all(
        self,
        sources: Optional[List[str]] = None,
        include_newsapi: bool = True,
        filter_honduras: bool = False,
    ) -> List[Dict]:
        """
        Scrapear todas las fuentes configuradas.
        
        Args:
            sources: Lista de nombres de fuentes (None = todas)
            include_newsapi: Si incluir NewsAPI
            filter_honduras: Si filtrar solo noticias relacionadas con Honduras
        """
        all_articles = []
        target_sources = {
            k: v for k, v in HONDURAS_SOURCES.items()
            if sources is None or k in sources
        }

        for name, cfg in target_sources.items():
            if "rss" in cfg:
                try:
                    articles = self._fetch_rss(name, cfg["rss"], cfg.get("category", "general"))
                    all_articles.extend(articles)
                    time.sleep(random.uniform(0.5, 1.5))  # Pausa cortés
                except Exception as e:
                    logger.error(f"Error scrapeando {name}: {e}")

        # NewsAPI
        if include_newsapi and self.newsapi_key:
            for query in ["Honduras política gobierno", "Honduras congreso", "Honduras corrupción"]:
                all_articles.extend(self._fetch_newsapi(query))
                time.sleep(0.5)

        # Filtrar y deduplicar
        if filter_honduras:
            all_articles = [a for a in all_articles if self._is_relevant_for_honduras(a)]

        all_articles = self._deduplicate(all_articles)

        # Ordenar por fecha desc
        all_articles.sort(key=lambda x: x.get("published", ""), reverse=True)

        logger.info(f"Total artículos scrapeados: {len(all_articles)}")
        return all_articles

    def scrape_source(self, source_name: str) -> List[Dict]:
        """Scrapear una fuente específica."""
        if source_name not in HONDURAS_SOURCES:
            logger.warning(f"Fuente desconocida: {source_name}")
            return []
        cfg = HONDURAS_SOURCES[source_name]
        return self._fetch_rss(source_name, cfg["rss"], cfg.get("category", "general"))

    def get_source_names(self) -> List[str]:
        return list(HONDURAS_SOURCES.keys())

    def enrich_article(self, article: Dict) -> Dict:
        """
        Enriquecer un artículo con contenido completo scrapeado.
        Útil cuando el RSS solo da resumen.
        """
        if article.get("url"):
            full_content = self._fetch_article_content(article["url"])
            if full_content and len(full_content) > len(article.get("content", "")):
                article["content"] = full_content[:5000]
        return article

    def search_google_news(self, query: str, lang: str = "es-419") -> List[Dict]:
        """Buscar en Google News (sin API key)."""
        articles = []
        try:
            encoded = requests.utils.quote(query)
            rss_url = f"https://news.google.com/rss/search?q={encoded}&hl={lang}&gl=HN&ceid=HN:es"
            articles = self._fetch_rss("Google News", rss_url, "busqueda")
        except Exception as e:
            logger.error(f"Error Google News: {e}")
        return articles
