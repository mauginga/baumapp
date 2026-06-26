"""
Mercado Libre Argentina Scraper
Web scraping the public search results (API now requires auth)
"""
import httpx
import asyncio
import logging
import re
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from urllib.parse import quote

logger = logging.getLogger(__name__)

class MercadoLibreScraper:
    """Scrapes Mercado Libre Argentina by parsing public search HTML pages"""
    
    BASE_URL = "https://listado.mercadolibre.com.ar"
    
    SEARCH_QUERIES = [
        "repuestos-hilux",
        "hilux-toyota-repuesto",
        "hilux-pastillas-freno",
        "hilux-filtro-aceite",
        "hilux-amortiguador",
        "hilux-bujias",
        "hilux-opticas",
        "hilux-parrilla",
        "hilux-embrague",
        "hilux-espejo",
    ]
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "no-cache",
    }
    
    async def search(self, query_slug: str) -> List[Dict[str, Any]]:
        """Scrape Mercado Libre search results page"""
        try:
            url = f"{self.BASE_URL}/{query_slug}"
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
                response = await client.get(url, headers=self.HEADERS)
                if response.status_code != 200:
                    logger.warning(f"ML returned {response.status_code} for: {query_slug}")
                    return []
                
                soup = BeautifulSoup(response.text, "lxml")
                listings = []
                
                # ML uses various class names - try multiple selectors
                items = soup.select("li.ui-search-layout__item") or \
                        soup.select("div.ui-search-result__wrapper") or \
                        soup.select("div[class*='andes-card']")
                
                for item in items[:15]:
                    try:
                        # Title and link
                        title_link = item.select_one("a.poly-component__title") or \
                                     item.select_one("h2 a") or \
                                     item.select_one("a.ui-search-item__group__element") or \
                                     item.select_one("a[href*='MLA']")
                        
                        if not title_link:
                            continue
                        
                        title = title_link.get_text(strip=True)
                        url = title_link.get("href", "")
                        
                        # Price - look for price elements
                        price = None
                        price_el = item.select_one("span.andes-money-amount__fraction") or \
                                   item.select_one("span.price-tag-fraction") or \
                                   item.select_one("[class*='price'] span")
                        if price_el:
                            price_text = price_el.get_text(strip=True).replace(".", "").replace(",", "")
                            digits = "".join(c for c in price_text if c.isdigit())
                            if digits:
                                price = float(digits)
                        
                        # Location/seller
                        location_el = item.select_one("span.poly-component__location") or \
                                      item.select_one("[class*='location']")
                        location = location_el.get_text(strip=True) if location_el else "Argentina"
                        
                        # Sold quantity if available
                        sold_text = ""
                        sold_el = item.select_one("[class*='sold']") or item.select_one("[class*='vendidos']")
                        if sold_el:
                            sold_text = sold_el.get_text(strip=True)
                        
                        if title:
                            listings.append({
                                "title": title,
                                "url": url,
                                "price": price,
                                "location": location,
                                "sold_text": sold_text,
                            })
                    except Exception as e:
                        logger.debug(f"Error parsing ML item: {e}")
                        continue
                
                return listings
        except Exception as e:
            logger.error(f"Error searching ML for '{query_slug}': {e}")
            return []
    
    def _detect_model_year(self, title: str) -> str:
        text = title.lower()
        old_indicators = ["2011", "2012", "2013", "2014", "2015"]
        new_indicators = ["2016", "2017", "2018", "2019", "2020", "2021", "2022", 
                          "2023", "2024", "2025", "srx", "sr5"]
        old_count = sum(1 for ind in old_indicators if ind in text)
        new_count = sum(1 for ind in new_indicators if ind in text)
        if new_count > old_count:
            return "2016-present"
        elif old_count > 0:
            return "2011-2015"
        return "2016-present"
    
    def _calculate_demand_score(self, item: Dict[str, Any]) -> int:
        score = 55  # Base score for ML listings
        sold_text = item.get("sold_text", "").lower()
        
        # Extract sold quantity
        match = re.search(r'(\d+)', sold_text)
        if match:
            sold = int(match.group(1))
            if sold > 100:
                score += 30
            elif sold > 50:
                score += 20
            elif sold > 10:
                score += 10
        
        return min(100, max(1, score))
    
    def _extract_part_name(self, title: str) -> str:
        common_parts = {
            "filtro de aceite": "Filtro de aceite",
            "filtro aceite": "Filtro de aceite",
            "filtro de aire": "Filtro de aire",
            "filtro aire": "Filtro de aire",
            "pastillas": "Pastillas de freno",
            "freno": "Pastillas de freno",
            "amortiguador": "Amortiguadores",
            "embrague": "Kit de embrague",
            "bujia": "Bujías",
            "batería": "Batería",
            "correa": "Correa de distribución",
            "óptica": "Ópticas",
            "optica": "Ópticas",
            "parrilla": "Parrilla frontal",
            "espejo": "Espejo retrovisor",
            "sensor": "Sensor",
            "alternador": "Alternador",
            "radiador": "Radiador",
            "bomba de agua": "Bomba de agua",
            "turbo": "Turbo",
        }
        title_lower = title.lower()
        for key, value in common_parts.items():
            if key in title_lower:
                return value
        return title[:50]
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        all_opportunities = []
        seen_urls = set()
        
        for query in self.SEARCH_QUERIES:
            logger.info(f"Scraping Mercado Libre: {query}")
            results = await self.search(query)
            
            for item in results:
                url = item.get("url", "")
                if url in seen_urls or not item.get("title"):
                    continue
                seen_urls.add(url)
                
                title = item.get("title", "")
                opportunity = {
                    "title": title[:200],
                    "description": f"Publicación en Mercado Libre Argentina. {item.get('sold_text', '')}",
                    "source": "mercadolibre",
                    "url": url,
                    "part_name": self._extract_part_name(title),
                    "model_year_range": self._detect_model_year(title),
                    "demand_score": self._calculate_demand_score(item),
                    "location": item.get("location", "Argentina"),
                    "price_mentioned": item.get("price"),
                    "contact_info": url,
                }
                all_opportunities.append(opportunity)
            
            await asyncio.sleep(1)  # Rate limiting
        
        logger.info(f"Mercado Libre: Found {len(all_opportunities)} opportunities")
        return all_opportunities
