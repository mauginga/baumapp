"""
Top 20 vehículos más vendidos en Argentina (2024-2025)
Fuente: ACARA y ADEFA - reportes de patentamientos
"""

# Top 20 vehículos del parque automotor argentino
TOP_ARGENTINE_VEHICLES = [
    # Pickups y SUVs
    {"make": "Toyota", "model": "Hilux", "category": "pickup", "years": "2005-2025"},
    {"make": "Volkswagen", "model": "Amarok", "category": "pickup", "years": "2010-2025"},
    {"make": "Ford", "model": "Ranger", "category": "pickup", "years": "2011-2025"},
    {"make": "Chevrolet", "model": "S10", "category": "pickup", "years": "2012-2025"},
    {"make": "Nissan", "model": "Frontier", "category": "pickup", "years": "2010-2025"},
    
    # Sedanes y compactos populares
    {"make": "Fiat", "model": "Cronos", "category": "sedan", "years": "2018-2025"},
    {"make": "Peugeot", "model": "208", "category": "hatchback", "years": "2012-2025"},
    {"make": "Chevrolet", "model": "Onix", "category": "hatchback", "years": "2016-2025"},
    {"make": "Volkswagen", "model": "Polo", "category": "hatchback", "years": "2018-2025"},
    {"make": "Volkswagen", "model": "Gol", "category": "hatchback", "years": "2008-2025"},
    
    # Toyota línea completa
    {"make": "Toyota", "model": "Corolla", "category": "sedan", "years": "2010-2025"},
    {"make": "Toyota", "model": "Corolla Cross", "category": "suv", "years": "2020-2025"},
    {"make": "Toyota", "model": "Yaris", "category": "hatchback", "years": "2018-2025"},
    {"make": "Toyota", "model": "Etios", "category": "sedan", "years": "2013-2025"},
    {"make": "Toyota", "model": "SW4", "category": "suv", "years": "2010-2025"},
    
    # SUVs populares
    {"make": "Chevrolet", "model": "Tracker", "category": "suv", "years": "2020-2025"},
    {"make": "Volkswagen", "model": "Taos", "category": "suv", "years": "2021-2025"},
    {"make": "Volkswagen", "model": "Nivus", "category": "suv", "years": "2020-2025"},
    {"make": "Ford", "model": "Territory", "category": "suv", "years": "2021-2025"},
    {"make": "Renault", "model": "Kwid", "category": "hatchback", "years": "2017-2025"},
]

# Repuestos más comunes a buscar (categorías genéricas)
COMMON_PARTS_CATEGORIES = [
    "filtro de aceite",
    "pastillas de freno",
    "amortiguador",
    "filtro de aire",
    "bujías",
    "batería",
    "embrague",
    "correa de distribución",
    "alternador",
    "radiador",
    "óptica",
    "espejo retrovisor",
    "parrilla",
    "paragolpes",
    "kit distribución",
]

def get_vehicle_search_queries():
    """Generate search queries for all top vehicles"""
    queries = []
    for vehicle in TOP_ARGENTINE_VEHICLES:
        make = vehicle["make"].lower()
        model = vehicle["model"].lower()
        # Base search
        queries.append({
            "query": f"repuestos {make} {model}",
            "make": vehicle["make"],
            "model": vehicle["model"],
            "category": vehicle["category"],
        })
        # Specific parts
        for part in ["pastillas freno", "filtro aceite", "amortiguador", "embrague"]:
            queries.append({
                "query": f"{make} {model} {part}",
                "make": vehicle["make"],
                "model": vehicle["model"],
                "category": vehicle["category"],
            })
    return queries

def get_vehicle_brands():
    """Get unique list of brands"""
    return sorted(list(set(v["make"] for v in TOP_ARGENTINE_VEHICLES)))

def get_models_by_brand(brand: str):
    """Get models for a specific brand"""
    return [v["model"] for v in TOP_ARGENTINE_VEHICLES if v["make"].lower() == brand.lower()]

def detect_vehicle_in_text(text: str):
    """Detect which vehicle (make/model) is mentioned in text"""
    text_lower = text.lower()
    
    # Try to find exact matches first - prioritize longer model names
    sorted_vehicles = sorted(TOP_ARGENTINE_VEHICLES, key=lambda v: len(v["model"]), reverse=True)
    
    for vehicle in sorted_vehicles:
        model_lower = vehicle["model"].lower()
        if model_lower in text_lower:
            return {
                "make": vehicle["make"],
                "model": vehicle["model"],
                "category": vehicle["category"],
            }
    
    return {"make": "Unknown", "model": "Unknown", "category": "unknown"}

def detect_year_in_text(text: str):
    """Detect vehicle year from text"""
    import re
    # Look for 4-digit year between 2000-2025
    matches = re.findall(r'\b(20[0-2]\d)\b', text)
    if matches:
        # Return most recent year if multiple
        years = [int(m) for m in matches]
        return str(max(years))
    return None
