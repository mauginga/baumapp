"""
Reset and seed database with new multi-vehicle schema
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os
import bcrypt
from datetime import datetime
import sys

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')
sys.path.insert(0, str(ROOT_DIR))

from scrapers.vehicles import TOP_ARGENTINE_VEHICLES

mongo_url = os.environ['MONGO_URL']
db_name = os.environ.get('DB_NAME', 'bauma_db')

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

async def seed_database():
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    print("🗑️  Clearing existing data...")
    await db.users.delete_many({})
    await db.opportunities.delete_many({})
    await db.parts.delete_many({})
    await db.inquiries.delete_many({})
    await db.scraping_logs.delete_many({})
    await db.notifications.delete_many({})
    await db.notification_config.delete_many({})
    print("✅ Database cleared")
    
    # Users
    users = [
        {
            "id": "sales-user-1",
            "email": "ventas@bauma.com",
            "password": hash_password("ventas123"),
            "name": "Carlos Ventas",
            "role": "sales_team",
            "created_at": datetime.utcnow()
        },
        {
            "id": "customer-user-1",
            "email": "cliente@example.com",
            "password": hash_password("cliente123"),
            "name": "Juan Cliente",
            "role": "customer",
            "created_at": datetime.utcnow()
        }
    ]
    await db.users.insert_many(users)
    print(f"✅ Created {len(users)} users")
    
    # Sample parts - 2 per top vehicle (top 10 vehicles)
    parts = []
    part_id = 0
    for vehicle in TOP_ARGENTINE_VEHICLES[:10]:
        make = vehicle["make"]
        model = vehicle["model"]
        category = vehicle["category"]
        
        sample_parts = [
            {"name": f"Pastillas de Freno Delanteras {make} {model}", "pn": f"PF-{make[:3].upper()}-{model[:3].upper()}-001", "price": 28000, "stock": True, "part_name": "Pastillas de freno"},
            {"name": f"Filtro de Aceite Original {make} {model}", "pn": f"FA-{make[:3].upper()}-{model[:3].upper()}-002", "price": 12500, "stock": True, "part_name": "Filtro de aceite"},
        ]
        
        for p in sample_parts:
            parts.append({
                "id": f"part-{part_id}",
                "name": p["name"],
                "part_number": p["pn"],
                "description": f"Repuesto compatible con {make} {model}. Calidad original/aftermarket.",
                "vehicle_make": make,
                "vehicle_model": model,
                "compatible_years": ["2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"],
                "vehicle_category": category,
                "price": p["price"],
                "in_stock": p["stock"],
                "created_at": datetime.utcnow()
            })
            part_id += 1
    
    await db.parts.insert_many(parts)
    print(f"✅ Created {len(parts)} sample parts")
    
    # Default notification config
    config = {
        "id": "default-config",
        "webhook_url": None,
        "min_demand_score": 80,
        "notify_new_inquiries": True,
        "notify_high_score": True,
        "enabled": True,
        "updated_at": datetime.utcnow()
    }
    await db.notification_config.insert_one(config)
    print("✅ Created default notification config")
    
    print("\n🎉 Database reset complete!")
    print("\n📝 Test Credentials:")
    print("   Sales: ventas@bauma.com / ventas123")
    print("   Customer: cliente@example.com / cliente123")
    print(f"\n📊 Top 20 vehicles loaded for scraping")
    print("\n⚙️  Run scraping to populate opportunities:")
    print("   POST /api/scraping/trigger (as sales user)")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_database())
