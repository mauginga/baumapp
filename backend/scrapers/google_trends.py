"""
Google Trends Scraper using pytrends
Analyzes search trends for Toyota Hilux parts in Argentina
"""
import asyncio
import logging
from typing import List, Dict, Any
from pytrends.request import TrendReq
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class GoogleTrendsScraper:
    """Analyzes Google Trends data for Hilux parts demand in Argentina"""
    
    SEARCH_KEYWORDS = [
        "repuestos hilux",
        "toyota hilux repuesto",
        "hilux pastillas freno",
        "hilux filtro aceite",
        "hilux amortiguador",
        "hilux embrague",
        "hilux bujias",
    ]
    
    def __init__(self):
        # hl=es-AR for Argentina Spanish, tz=180 for Buenos Aires timezone
        self.pytrends = TrendReq(hl='es-AR', tz=180, timeout=(10, 25))
    
    def _fetch_trend_data(self, keyword: str) -> Dict[str, Any]:
        """Fetch trend data for a keyword (sync, runs in thread pool)"""
        try:
            self.pytrends.build_payload(
                [keyword],
                cat=0,
                timeframe='today 3-m',
                geo='AR',
                gprop=''
            )
            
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
            except Exception as e:
                logger.debug(f"Could not get related queries for {keyword}: {e}")
            
            return {
                "keyword": keyword,
                "avg_interest": avg_interest,
                "max_interest": max_interest,
                "rising_queries": rising_queries,
            }
        except Exception as e:
            logger.error(f"Error fetching Google Trends for '{keyword}': {e}")
            return None
    
    async def fetch_trend_async(self, keyword: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=1) as executor:
            result = await loop.run_in_executor(executor, self._fetch_trend_data, keyword)
        return result
    
    def _detect_model_year(self, keyword: str) -> str:
        keyword_lower = keyword.lower()
        if any(year in keyword_lower for year in ["2011", "2012", "2013", "2014", "2015"]):
            return "2011-2015"
        if any(year in keyword_lower for year in ["2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]):
            return "2016-present"
        return "2016-present"
    
    def _extract_part_name(self, keyword: str) -> str:
        keyword_lower = keyword.lower()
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
            if key in keyword_lower:
                return value
        return "Repuesto Hilux"
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        all_opportunities = []
        
        for keyword in self.SEARCH_KEYWORDS:
            logger.info(f"Analyzing Google Trends: {keyword}")
            trend_data = await self.fetch_trend_async(keyword)
            
            if not trend_data:
                continue
            
            demand_score = int(min(100, max(20, trend_data["avg_interest"])))
            
            rising_str = ', '.join(trend_data['rising_queries'][:3]) if trend_data['rising_queries'] else 'N/A'
            
            opportunity = {
                "title": f"Tendencia de búsqueda: {keyword}",
                "description": f"Interés promedio en Argentina: {trend_data['avg_interest']:.1f}/100, Máximo: {trend_data['max_interest']:.1f}/100. Búsquedas relacionadas en aumento: {rising_str}",
                "source": "google_trends",
                "url": f"https://trends.google.com/trends/explore?geo=AR&q={keyword.replace(' ', '%20')}",
                "part_name": self._extract_part_name(keyword),
                "model_year_range": self._detect_model_year(keyword),
                "demand_score": demand_score,
                "location": "Argentina",
                "price_mentioned": None,
                "contact_info": None,
            }
            all_opportunities.append(opportunity)
            
            # Create opportunities for rising queries (high demand signals)
            for rising_query in trend_data.get("rising_queries", [])[:2]:
                if isinstance(rising_query, str):
                    rising_opp = {
                        "title": f"Búsqueda en aumento: {rising_query}",
                        "description": f"Término de búsqueda en crecimiento relacionado con '{keyword}' en Argentina",
                        "source": "google_trends",
                        "url": f"https://trends.google.com/trends/explore?geo=AR&q={rising_query.replace(' ', '%20')}",
                        "part_name": self._extract_part_name(rising_query),
                        "model_year_range": self._detect_model_year(rising_query),
                        "demand_score": min(100, demand_score + 15),
                        "location": "Argentina",
                        "price_mentioned": None,
                        "contact_info": None,
                    }
                    all_opportunities.append(rising_opp)
            
            # Rate limit Google Trends (very aggressive due to 429 errors)
            await asyncio.sleep(8)
        
        logger.info(f"Google Trends: Found {len(all_opportunities)} trend opportunities")
        return all_opportunities
