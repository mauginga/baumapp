"""
Scraping Orchestrator
Coordinates all scrapers, deduplicates, scores, and saves opportunities
"""
import asyncio
import logging
import time
import uuid
from typing import List, Dict, Any
from datetime import datetime

from .mercadolibre import MercadoLibreScraper
from .forums import ForumScraper
from .google_trends import GoogleTrendsScraper

logger = logging.getLogger(__name__)

class ScrapingOrchestrator:
    """Orchestrates all scrapers and manages data persistence"""
    
    def __init__(self, db):
        self.db = db
        self.scrapers = {
            "mercadolibre": MercadoLibreScraper(),
            "forums": ForumScraper(),
            "google_trends": GoogleTrendsScraper(),
        }
    
    async def _log_scraping_result(self, source: str, status: str, 
                                    count: int, error: str, execution_time: float):
        """Log scraping run to database"""
        log = {
            "id": str(uuid.uuid4()),
            "source": source,
            "status": status,
            "opportunities_found": count,
            "error_message": error,
            "execution_time": round(execution_time, 2),
            "created_at": datetime.utcnow()
        }
        await self.db.scraping_logs.insert_one(log)
    
    async def _is_duplicate(self, opportunity: Dict[str, Any]) -> bool:
        """Check if opportunity already exists in DB"""
        if opportunity.get("url"):
            existing = await self.db.opportunities.find_one({"url": opportunity["url"]})
            if existing:
                return True
        
        existing = await self.db.opportunities.find_one({
            "title": opportunity["title"],
            "source": opportunity["source"]
        })
        return existing is not None
    
    async def _save_opportunities(self, opportunities: List[Dict[str, Any]]) -> int:
        """Save opportunities, skipping duplicates"""
        saved_count = 0
        for opp in opportunities:
            if await self._is_duplicate(opp):
                continue
            
            opp["id"] = str(uuid.uuid4())
            opp["created_at"] = datetime.utcnow()
            opp["scraped_at"] = datetime.utcnow()
            opp["status"] = "new"
            
            try:
                await self.db.opportunities.insert_one(opp)
                saved_count += 1
            except Exception as e:
                logger.error(f"Error saving opportunity: {e}")
        
        return saved_count
    
    async def run_scraper(self, source_name: str) -> Dict[str, Any]:
        """Run a single scraper and log results"""
        scraper = self.scrapers.get(source_name)
        if not scraper:
            return {"source": source_name, "status": "failed", "error": "Scraper not found"}
        
        start_time = time.time()
        try:
            opportunities = await scraper.scrape_all()
            saved_count = await self._save_opportunities(opportunities)
            execution_time = time.time() - start_time
            
            await self._log_scraping_result(
                source_name, "success", saved_count, None, execution_time
            )
            
            return {
                "source": source_name,
                "status": "success",
                "opportunities_found": len(opportunities),
                "opportunities_saved": saved_count,
                "execution_time": round(execution_time, 2)
            }
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Scraper {source_name} failed: {e}")
            
            await self._log_scraping_result(
                source_name, "failed", 0, str(e), execution_time
            )
            
            return {
                "source": source_name,
                "status": "failed",
                "error": str(e),
                "execution_time": round(execution_time, 2)
            }
    
    async def run_all(self) -> Dict[str, Any]:
        """Run all scrapers in parallel"""
        logger.info("=" * 60)
        logger.info("Starting full scraping cycle for BAUMA")
        logger.info("=" * 60)
        
        start_time = time.time()
        
        tasks = [
            self.run_scraper("mercadolibre"),
            self.run_scraper("forums"),
            self.run_scraper("google_trends"),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        total_saved = sum(
            r.get("opportunities_saved", 0) 
            for r in results 
            if isinstance(r, dict)
        )
        
        logger.info(f"Scraping cycle complete in {total_time:.2f}s. New opportunities: {total_saved}")
        
        return {
            "status": "completed",
            "total_execution_time": round(total_time, 2),
            "total_new_opportunities": total_saved,
            "results": [r if isinstance(r, dict) else {"error": str(r)} for r in results]
        }
