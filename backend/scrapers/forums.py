"""
Automotive Forums Scraper
Searches the web for Hilux parts discussions in Argentine automotive forums
"""
import httpx
import asyncio
import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from urllib.parse import quote

logger = logging.getLogger(__name__)

class ForumScraper:
    """Scrapes automotive discussion sites for Hilux parts demand signals"""
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    
    SEARCH_TERMS = [
        "hilux 2011 repuestos argentina foro",
        "hilux 2016 repuestos argentina foro",
        "toyota hilux problema falla foro",
        "hilux donde comprar repuestos argentina",
        "hilux mejora consejo argentina",
    ]
    
    async def search_duckduckgo(self, query: str) -> List[Dict[str, Any]]:
        """Search DuckDuckGo HTML version (no rate limits like Google)"""
        try:
            url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url, headers=self.HEADERS)
                if response.status_code != 200:
                    return []
                
                soup = BeautifulSoup(response.text, "lxml")
                results = []
                
                # DuckDuckGo HTML uses div.result containers
                result_divs = soup.find_all("div", class_="result")
                if not result_divs:
                    # Fallback: find all result links
                    result_links = soup.find_all("a", class_="result__a")
                    for link in result_links[:10]:
                        try:
                            title = link.get_text(strip=True)
                            url_attr = link.get("href", "")
                            
                            # Find adjacent snippet
                            parent = link.find_parent("div") or link.find_parent("td")
                            snippet = ""
                            if parent:
                                snippet_el = parent.find("a", class_="result__snippet") or parent.find(class_="result__snippet")
                                if snippet_el:
                                    snippet = snippet_el.get_text(strip=True)
                            
                            if title and url_attr:
                                results.append({
                                    "title": title,
                                    "url": url_attr,
                                    "snippet": snippet,
                                })
                        except Exception:
                            continue
                else:
                    for result in result_divs[:10]:
                        try:
                            title_el = result.find("a", class_="result__a")
                            snippet_el = result.find("a", class_="result__snippet") or result.find(class_="result__snippet")
                            
                            if title_el:
                                title = title_el.get_text(strip=True)
                                url_attr = title_el.get("href", "")
                                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                                
                                if title and url_attr:
                                    results.append({
                                        "title": title,
                                        "url": url_attr,
                                        "snippet": snippet,
                                    })
                        except Exception:
                            continue
                
                return results
        except Exception as e:
            logger.error(f"Error searching forums for '{query}': {e}")
            return []
    
    def _detect_model_year(self, text: str) -> str:
        text = text.lower()
        old_indicators = ["2011", "2012", "2013", "2014", "2015"]
        new_indicators = ["2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]
        old_count = sum(1 for ind in old_indicators if ind in text)
        new_count = sum(1 for ind in new_indicators if ind in text)
        if new_count > old_count:
            return "2016-present"
        elif old_count > 0:
            return "2011-2015"
        return "2016-present"
    
    def _extract_part_name(self, text: str) -> str:
        common_parts = {
            "filtro de aceite": "Filtro de aceite",
            "filtro de aire": "Filtro de aire",
            "pastillas": "Pastillas de freno",
            "amortiguador": "Amortiguadores",
            "embrague": "Kit de embrague",
            "bujia": "Bujías",
            "batería": "Batería",
            "óptica": "Ópticas",
            "correa": "Correa de distribución",
            "inyector": "Inyectores",
            "turbo": "Turbo",
            "alternador": "Alternador",
            "sensor": "Sensor",
            "radiador": "Radiador",
        }
        text_lower = text.lower()
        for key, value in common_parts.items():
            if key in text_lower:
                return value
        return "Repuesto Hilux"
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        all_opportunities = []
        seen_urls = set()
        
        for query in self.SEARCH_TERMS:
            logger.info(f"Scraping forums: {query}")
            results = await self.search_duckduckgo(query)
            
            for item in results:
                url = item.get("url", "")
                if url in seen_urls or not item.get("title"):
                    continue
                seen_urls.add(url)
                
                title = item.get("title", "")
                snippet = item.get("snippet", "")
                combined_text = title + " " + snippet
                
                opportunity = {
                    "title": title[:200],
                    "description": snippet[:500] if snippet else "Discusión en foro automotriz argentino",
                    "source": "forum",
                    "url": url,
                    "part_name": self._extract_part_name(combined_text),
                    "model_year_range": self._detect_model_year(combined_text),
                    "demand_score": 60,
                    "location": "Argentina",
                    "price_mentioned": None,
                    "contact_info": url,
                }
                all_opportunities.append(opportunity)
            
            await asyncio.sleep(2)
        
        logger.info(f"Forums: Found {len(all_opportunities)} opportunities")
        return all_opportunities
