"""
BAUMA Web Scraping Module
Scrapes Toyota Hilux parts demand from multiple sources
"""
from .mercadolibre import MercadoLibreScraper
from .forums import ForumScraper
from .google_trends import GoogleTrendsScraper
from .orchestrator import ScrapingOrchestrator

__all__ = [
    'MercadoLibreScraper',
    'ForumScraper',
    'GoogleTrendsScraper',
    'ScrapingOrchestrator',
]
