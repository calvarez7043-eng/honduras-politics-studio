"""
utils/scheduler.py — APScheduler para actualización automática de noticias.
"""
import os
from loguru import logger

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.interval import IntervalTrigger
    HAS_SCHEDULER = True
except ImportError:
    HAS_SCHEDULER = False


_scheduler = None


def _scrape_job():
    """Job que corre en background para actualizar noticias."""
    try:
        from scraper import HondurasScraper
        from database.db_manager import DatabaseManager

        scraper = HondurasScraper(newsapi_key=os.getenv("NEWSAPI_KEY", ""))
        articles = scraper.scrape_all(include_newsapi=bool(os.getenv("NEWSAPI_KEY")))

        db = DatabaseManager()
        inserted = db.save_news(articles)
        db.log_activity("auto_scrape", f"Inseridas {inserted} noticias nuevas")
        logger.info(f"[Scheduler] Auto-scrape: {inserted} noticias nuevas")
    except Exception as e:
        logger.error(f"[Scheduler] Error en scrape job: {e}")


def start_scheduler(interval_minutes: int = 30):
    """Iniciar scheduler de actualización automática."""
    global _scheduler
    if not HAS_SCHEDULER:
        logger.warning("APScheduler no instalado. Actualización automática deshabilitada.")
        return
    if _scheduler and _scheduler.running:
        return
    try:
        _scheduler = BackgroundScheduler(daemon=True)
        _scheduler.add_job(
            _scrape_job,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id="auto_scrape",
            name="Auto-scrape de noticias",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info(f"Scheduler iniciado: actualización cada {interval_minutes} minutos")
    except Exception as e:
        logger.error(f"Error iniciando scheduler: {e}")


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown()
        logger.info("Scheduler detenido")
