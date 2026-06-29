"""
Google Trends Scraper - Multi-Vehicle Edition
Analyzes search trends for all Top 20 Argentine vehicles
"""
import asyncio
import logging
from typing import List, Dict, Any
from pytrends.request import TrendReq
from concurrent.futures import ThreadPoolExecutor
from .vehicles import TOP_ARGENTINE_VEHICLES, detect_vehicle_in_text

logger = logging.getLogger(__name__)

class GoogleTrendsScraper:
    """Analyzes Google Trends for ALL major Argentine vehicles"""
    
    def __init__(self):
        self.pytrends = TrendReq(hl='es-AR', tz=180, timeout=(10, 25))
    
    def _build_keywords(self) -> List[Dict[str, Any]]:
        """Generate keywords for top vehicles"""
        keywords = []
        # Cover top 10 most popular for trends (to avoid 429 errors)
        for vehicle in TOP_ARGENTINE_VEHICLES[:10]:
            make = vehicle["make"]
            model = vehicle["model"]
            keywords.append({
                "keyword": f"repuestos {make.lower()} {model.lower()}",
                "make": make,
                "model": model,
                "category": vehicle["category"],
            })
        return keywords
    
    def _fetch_trend_data(self, keyword: str) -> Dict[str, Any]:
        try:
            self.pytrends.build_payload([keyword], cat=0, timeframe='today 3-m', geo='AR', gprop='')
            interest = self.pytrends.interest_over_time()
            
            if interest.empty:
                return None
            
            avg_interest = float(interest[keyword].mean())
            max_interest = float(interest[keyword].max())
            
            rising_queries = []
            try:
                related = self.pytrends.related_queries()
                if related and keyword in related and related[keyword].get('rising') is not None:
                    rising_df = related[keyword]['rising']
                    if not rising_df.empty:
                        rising_queries = rising_df['query'].head(5).tolist()
            except Exception:
                pass
            
            return {
                "keyword": keyword,
                "avg_interest": avg_interest,
                "max_interest": max_interest,
                "rising_queries": rising_queries,
            }
        except Exception as e:
            logger.error(f"Trends error for '{keyword}': {e}")
            return None
    
    async def fetch_trend_async(self, keyword: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=1) as executor:
            return await loop.run_in_executor(executor, self._fetch_trend_data, keyword)
    
    def _extract_part_name(self, text: str) -> str:
        text_lower = text.lower()
        parts_map = {
            "pastillas": "Pastillas de freno",
            "freno": "Pastillas de freno",
            "filtro de aceite": "Filtro de aceite",
            "filtro aceite": "Filtro de aceite",
            "filtro de aire": "Filtro de aire",
            "amortiguador": "Amortiguadores",
            "embrague": "Kit de embrague",
            "bujia": "Bujías",
            "optica": "Ópticas",
            "batería": "Batería",
            "correa": "Correa de distribución",
        }
        for key, value in parts_map.items():
            if key in text_lower:
                return value
        return "Repuestos generales"
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        all_opportunities = []
        keyword_configs = self._build_keywords()
        
        for kw_config in keyword_configs:
            keyword = kw_config["keyword"]
            make = kw_config["make"]
            model = kw_config["model"]
            category = kw_config["category"]
            
            logger.info(f"Analyzing Google Trends: {keyword}")
            trend_data = await self.fetch_trend_async(keyword)
            
            if not trend_data:
                await asyncio.sleep(8)
                continue
            
            demand_score = int(min(100, max(20, trend_data["avg_interest"])))
            rising_str = ', '.join(trend_data['rising_queries'][:3]) if trend_data['rising_queries'] else 'N/A'
            
            opportunity = {
                "title": f"Tendencia: {keyword}",
                "description": f"Búsquedas en Argentina | Promedio: {trend_data['avg_interest']:.1f}/100 | Máx: {trend_data['max_interest']:.1f}/100 | Crecimiento: {rising_str}",
                "source": "google_trends",
                "url": f"https://trends.google.com/trends/explore?geo=AR&q={keyword.replace(' ', '%20')}",
                "part_name": self._extract_part_name(keyword),
                "vehicle_make": make,
                "vehicle_model": model,
                "vehicle_year": None,
                "vehicle_category": category,
                "demand_score": demand_score,
                "location": "Argentina",
                "price_mentioned": None,
                "contact_info": None,
            }
            all_opportunities.append(opportunity)
            
            # Add rising queries as separate high-priority opportunities
            for rising_query in trend_data.get("rising_queries", [])[:2]:
                if isinstance(rising_query, str):
                    # Try to detect vehicle in rising query
                    detected = detect_vehicle_in_text(rising_query)
                    r_make = detected["make"] if detected["make"] != "Unknown" else make
                    r_model = detected["model"] if detected["model"] != "Unknown" else model
                    
                    rising_opp = {
                        "title": f"Búsqueda en aumento: {rising_query}",
                        "description": f"Término en crecimiento en Argentina relacionado con '{keyword}'",
                        "source": "google_trends",
                        "url": f"https://trends.google.com/trends/explore?geo=AR&q={rising_query.replace(' ', '%20')}",
                        "part_name": self._extract_part_name(rising_query),
                        "vehicle_make": r_make,
                        "vehicle_model": r_model,
                        "vehicle_year": None,
                        "vehicle_category": category,
                        "demand_score": min(100, demand_score + 15),
                        "location": "Argentina",
                        "price_mentioned": None,
                        "contact_info": None,
                    }
                    all_opportunities.append(rising_opp)
            
            # Aggressive rate limit for Google Trends
            await asyncio.sleep(10)
        
        logger.info(f"Google Trends: Found {len(all_opportunities)} opportunities")
        return all_opportunities
