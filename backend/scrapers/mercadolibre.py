"""
Mercado Libre Argentina Scraper - Multi-Vehicle Edition
Uses OAuth Client Credentials to scrape parts for ALL Top 20 Argentine vehicles
"""
import httpx
import asyncio
import logging
import os
import time
from typing import List, Dict, Any, Optional
from .vehicles import TOP_ARGENTINE_VEHICLES, detect_vehicle_in_text, detect_year_in_text

logger = logging.getLogger(__name__)

class MercadoLibreScraper:
    """Scrapes Mercado Libre Argentina using OAuth - all major Argentine vehicles"""
    
    AUTH_URL = "https://api.mercadolibre.com/oauth/token"
    BASE_URL = "https://api.mercadolibre.com"
    SITE_ID = "MLA"
    
    # Common high-demand parts to search per vehicle
    COMMON_PARTS = [
        "pastillas freno",
        "filtro aceite",
        "amortiguador",
        "embrague",
        "filtro aire",
        "bujias",
    ]
    
    def __init__(self):
        self.client_id = os.environ.get("MERCADOLIBRE_CLIENT_ID")
        self.client_secret = os.environ.get("MERCADOLIBRE_CLIENT_SECRET")
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0
    
    async def _get_access_token(self) -> Optional[str]:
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
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                response.raise_for_status()
                data = response.json()
                self._access_token = data["access_token"]
                expires_in = data.get("expires_in", 21600)
                self._token_expires_at = time.time() + expires_in
                logger.info(f"✅ ML OAuth token obtained")
                return self._access_token
        except Exception as e:
            logger.error(f"Failed to get ML token: {e}")
            return None
    
    async def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search ML catalog with OAuth"""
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
                return response.json().get("results", [])
        except Exception as e:
            logger.error(f"ML search error '{query}': {e}")
            return []
    
    def _extract_part_name(self, title: str) -> str:
        common_parts = {
            "filtro de aceite": "Filtro de aceite",
            "filtro aceite": "Filtro de aceite",
            "filtro de aire": "Filtro de aire",
            "filtro aire": "Filtro de aire",
            "pastillas": "Pastillas de freno",
            "pastilla freno": "Pastillas de freno",
            "amortiguador": "Amortiguadores",
            "embrague": "Kit de embrague",
            "bujia": "Bujías",
            "batería": "Batería",
            "correa": "Correa de distribución",
            "óptica": "Ópticas",
            "optica": "Ópticas",
            "parrilla": "Parrilla frontal",
            "paragolpe": "Paragolpes",
            "espejo": "Espejo retrovisor",
            "alternador": "Alternador",
            "radiador": "Radiador",
            "turbo": "Turbo",
            "inyector": "Inyectores",
        }
        title_lower = title.lower()
        for key, value in common_parts.items():
            if key in title_lower:
                return value
        return title[:50]
    
    async def scrape_all(self) -> List[Dict[str, Any]]:
        """Scrape parts for all Top 20 Argentine vehicles"""
        all_opportunities = []
        seen_ids = set()
        
        token = await self._get_access_token()
        if not token:
            return []
        
        # Build queries: vehicle make+model + part
        queries_done = 0
        max_queries = 60  # Limit to ~60 queries total to avoid rate limits
        
        for vehicle in TOP_ARGENTINE_VEHICLES:
            if queries_done >= max_queries:
                break
            
            make = vehicle["make"]
            model = vehicle["model"]
            category = vehicle["category"]
            
            # Try 3 different searches per vehicle
            search_queries = [
                f"repuestos {make} {model}",
                f"{make} {model} pastillas freno",
                f"{make} {model} filtro aceite",
            ]
            
            for query in search_queries:
                if queries_done >= max_queries:
                    break
                
                logger.info(f"Scraping ML: {query}")
                results = await self.search(query, limit=8)
                queries_done += 1
                
                for item in results:
                    item_id = item.get("id")
                    if not item_id or item_id in seen_ids:
                        continue
                    seen_ids.add(item_id)
                    
                    title = item.get("name", "")
                    if not title:
                        continue
                    
                    # Build attribute text for year detection
                    attributes = item.get("attributes", [])
                    attrs_text = " ".join([
                        f"{a.get('value_name', '')}" 
                        for a in attributes
                    ])
                    
                    # Detect vehicle - might match this one or different one
                    detected = detect_vehicle_in_text(title + " " + attrs_text)
                    year = detect_year_in_text(title + " " + attrs_text)
                    
                    # Use detected vehicle if found, fallback to searched
                    final_make = detected["make"] if detected["make"] != "Unknown" else make
                    final_model = detected["model"] if detected["model"] != "Unknown" else model
                    final_category = detected["category"] if detected["category"] != "unknown" else category
                    
                    # Build description
                    brand_attr = next((a.get("value_name") for a in attributes if a.get("id") == "BRAND"), "")
                    model_attr = next((a.get("value_name") for a in attributes if a.get("id") == "MODEL"), "")
                    desc = f"ML Argentina | {final_make} {final_model}"
                    if year:
                        desc += f" ({year})"
                    
                    catalog_url = f"https://www.mercadolibre.com.ar/p/{item_id}"
                    
                    # Demand score - catalog products are well-defined SKUs
                    demand_score = 70
                    if item.get("status") == "active":
                        demand_score += 5
                    if year and int(year) >= 2018:
                        demand_score += 5  # Newer = more demand
                    
                    opportunity = {
                        "title": title[:200],
                        "description": desc,
                        "source": "mercadolibre",
                        "url": catalog_url,
                        "part_name": self._extract_part_name(title),
                        "vehicle_make": final_make,
                        "vehicle_model": final_model,
                        "vehicle_year": year,
                        "vehicle_category": final_category,
                        "demand_score": min(100, demand_score),
                        "location": "Argentina",
                        "price_mentioned": None,
                        "contact_info": catalog_url,
                    }
                    all_opportunities.append(opportunity)
                
                await asyncio.sleep(0.4)
        
        logger.info(f"Mercado Libre: Found {len(all_opportunities)} opportunities across {queries_done} queries")
        return all_opportunities
