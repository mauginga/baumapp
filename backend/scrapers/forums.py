"""
Automotive Forums Scraper - Multi-Vehicle Edition
Searches forums for parts discussions of all major Argentine vehicles
"""
import httpx
import asyncio
import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from urllib.parse import quote
from .vehicles import TOP_ARGENTINE_VEHICLES, detect_vehicle_in_text

logger = logging.getLogger(__name__)

class ForumScraper:
    """Scrapes automotive sites for parts demand signals across all vehicles"""
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    
    def _build_search_terms(self) -> List[Dict[str, str]]:
        """Generate search queries for top vehicles"""
        terms = []
        # Top 10 vehicles for forum search (to limit requests)
        for vehicle in TOP_ARGENTINE_VEHICLES[:10]:
            make = vehicle["make"]
            model = vehicle["model"]
            terms.append({
                "query": f"{make} {model} repuestos argentina foro",
                "make": make,
                "model": model,
                "category": vehicle["category"],
            })
        return terms
    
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
        
        search_terms = self._build_search_terms()
        
        for term_config in search_terms:
            query = term_config["query"]
            make = term_config["make"]
            model = term_config["model"]
            category = term_config["category"]
            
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
                
                # Try to detect the vehicle in the text - might be different from searched
                detected = detect_vehicle_in_text(combined_text)
                final_make = detected["make"] if detected["make"] != "Unknown" else make
                final_model = detected["model"] if detected["model"] != "Unknown" else model
                final_category = detected["category"] if detected["category"] != "unknown" else category
                
                opportunity = {
                    "title": title[:200],
                    "description": snippet[:500] if snippet else "Discusión en foro automotriz argentino",
                    "source": "forum",
                    "url": url,
                    "part_name": self._extract_part_name(combined_text),
                    "vehicle_make": final_make,
                    "vehicle_model": final_model,
                    "vehicle_year": None,
                    "vehicle_category": final_category,
                    "demand_score": 60,
                    "location": "Argentina",
                    "price_mentioned": None,
                    "contact_info": url,
                }
                all_opportunities.append(opportunity)
            
            await asyncio.sleep(2)
        
        logger.info(f"Forums: Found {len(all_opportunities)} opportunities")
        return all_opportunities
