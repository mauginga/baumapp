"""
Mercado Libre Argentina Scraper - OAuth Official API
Uses Client Credentials OAuth flow with official API
"""
import httpx
import asyncio
import logging
import os
import time
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class MercadoLibreScraper:
    """Scrapes Mercado Libre Argentina using their official OAuth API"""
    
    AUTH_URL = "https://api.mercadolibre.com/oauth/token"
    BASE_URL = "https://api.mercadolibre.com"
    SITE_ID = "MLA"  # Argentina
    
    SEARCH_QUERIES = [
        "repuestos hilux",
        "hilux toyota repuesto",
        "hilux pastillas freno",
        "hilux filtro aceite",
        "hilux amortiguador",
        "hilux bujias",
        "hilux opticas",
        "hilux parrilla",
        "hilux embrague",
        "hilux espejo",
        "hilux radiador",
        "hilux alternador",
    ]
    
    def __init__(self):
        self.client_id = os.environ.get("MERCADOLIBRE_CLIENT_ID")
        self.client_secret = os.environ.get("MERCADOLIBRE_CLIENT_SECRET")
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0
    
    async def _get_access_token(self) -> Optional[str]:
        """Get OAuth access token using client credentials flow"""
        # Return cached token if still valid (with 60s buffer)
        if self._access_token and time.time() < self._token_expires_at - 60:
            return self._access_token
        
        if not self.client_id or not self.client_secret:
            logger.error("Mercado Libre credentials not configured")
            return None
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    self.AUTH_URL,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                    },
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "application/json",
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                self._access_token = data["access_token"]
                expires_in = data.get("expires_in", 21600)  # ML tokens last 6 hours
                self._token_expires_at = time.time() + expires_in
                
                logger.info(f"✅ Mercado Libre OAuth token obtained (expires in {expires_in}s)")
                return self._access_token
        except Exception as e:
            logger.error(f"Failed to get ML access token: {e}")
            return None
    
    async def search(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search Mercado Libre catalog using products/search (works with OAuth token)"""
        token = await self._get_access_token()
        if not token:
            return []
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/products/search",
                    params={
                        "site_id": self.SITE_ID,
                        "status": "active",
                        "q": query,
                        "limit": limit,
                    },
                    headers={"Authorization": f"Bearer {token}"}
                )
                response.raise_for_status()
                data = response.json()
                return data.get("results", [])
        except Exception as e:
            logger.error(f"Error searching Mercado Libre for '{query}': {e}")
            return []
    
    async def get_product_details(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get full product details including price and seller info"""
        token = await self._get_access_token()
        if not token:
            return None
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/products/{product_id}",
                    headers={"Authorization": f"Bearer {token}"}
                )
                if response.status_code == 200:
                    return response.json()
                return None
        except Exception as e:
            logger.debug(f"Error getting product {product_id} details: {e}")
            return None
    
    def _detect_model_year(self, title: str, description: str = "") -> str:
        text = (title + " " + description).lower()
        old_indicators = ["2011", "2012", "2013", "2014", "2015", "vigo"]
        new_indicators = ["2016", "2017", "2018", "2019", "2020", "2021", "2022", 
                          "2023", "2024", "2025", "revo", "sr5", "srx", "sr "]
        old_count = sum(1 for ind in old_indicators if ind in text)
        new_count = sum(1 for ind in new_indicators if ind in text)
        if new_count > old_count:
            return "2016-present"
        elif old_count > 0:
            return "2011-2015"
        return "2016-present"
    
    def _calculate_demand_score(self, item: Dict[str, Any]) -> int:
        """Calculate demand score from ML data"""
        score = 50
        
        # Sold quantity is the strongest demand signal
        sold = item.get("sold_quantity", 0)
        if sold > 500:
            score += 40
        elif sold > 100:
            score += 30
        elif sold > 50:
            score += 20
        elif sold > 10:
            score += 10
        
        # Low stock = high demand
        available = item.get("available_quantity", 100)
        if available < 5:
            score += 15
        elif available < 20:
            score += 5
        
        # Free shipping is attractive
        if item.get("shipping", {}).get("free_shipping"):
            score += 5
        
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
            "inyector": "Inyectores",
        }
        title_lower = title.lower()
        for key, value in common_parts.items():
            if key in title_lower:
                return value
        return title[:50]
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        """Scrape all configured search queries via ML Products API"""
        all_opportunities = []
        seen_ids = set()
        
        # Verify we can get a token first
        token = await self._get_access_token()
        if not token:
            logger.error("Cannot proceed - no Mercado Libre access token")
            return []
        
        for query in self.SEARCH_QUERIES:
            logger.info(f"Scraping Mercado Libre (Products API): {query}")
            results = await self.search(query, limit=10)
            
            for item in results:
                # Product API returns different structure than items
                # Fields: id, name, status, domain_id, attributes, pictures, etc.
                item_id = item.get("id")
                if not item_id or item_id in seen_ids:
                    continue
                seen_ids.add(item_id)
                
                title = item.get("name", "")
                if not title:
                    continue
                
                # Extract attributes - useful for model year detection
                attributes = item.get("attributes", [])
                attrs_text = " ".join([
                    f"{a.get('name', '')} {a.get('value_name', '')}" 
                    for a in attributes
                ])
                
                # Build description from attributes
                brand = next((a.get("value_name") for a in attributes if a.get("id") == "BRAND"), "")
                model = next((a.get("value_name") for a in attributes if a.get("id") == "MODEL"), "")
                desc_parts = []
                if brand:
                    desc_parts.append(f"Marca: {brand}")
                if model:
                    desc_parts.append(f"Modelo: {model}")
                description = " | ".join(desc_parts) if desc_parts else "Catálogo de Mercado Libre Argentina"
                
                # Build URL from catalog product
                catalog_url = f"https://www.mercadolibre.com.ar/p/{item_id}"
                
                # Demand score based on catalog presence (higher = active product)
                # Products in catalog tend to be popular SKUs
                demand_score = 70  # Base for catalog products
                if item.get("status") == "active":
                    demand_score += 10
                
                opportunity = {
                    "title": title[:200],
                    "description": description,
                    "source": "mercadolibre",
                    "url": catalog_url,
                    "part_name": self._extract_part_name(title),
                    "model_year_range": self._detect_model_year(title, attrs_text),
                    "demand_score": min(100, demand_score),
                    "location": "Argentina",
                    "price_mentioned": None,  # Catalog doesn't include current price
                    "contact_info": catalog_url,
                }
                all_opportunities.append(opportunity)
            
            await asyncio.sleep(0.5)  # Be polite with API
        
        logger.info(f"Mercado Libre: Found {len(all_opportunities)} opportunities")
        return all_opportunities
