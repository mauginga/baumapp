"""
Seed script to populate the database with sample data
Run with: python seed_data.py
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os
import bcrypt
from datetime import datetime, timedelta
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
db_name = os.environ.get('DB_NAME', 'bauma_db')

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

async def seed_database():
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    print("🌱 Starting database seeding...")
    
    # Clear existing data
    await db.users.delete_many({})
    await db.opportunities.delete_many({})
    await db.parts.delete_many({})
    await db.inquiries.delete_many({})
    await db.scraping_logs.delete_many({})
    
    print("✅ Cleared existing data")
    
    # Create users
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
    print(f"   Sales: ventas@bauma.com / ventas123")
    print(f"   Customer: cliente@example.com / cliente123")
    
    # Create sample parts
    parts = [
        {
            "id": f"part-{i}",
            "name": part["name"],
            "part_number": part["pn"],
            "description": part["desc"],
            "compatible_models": part["models"],
            "price": part["price"],
            "in_stock": part["stock"],
            "created_at": datetime.utcnow()
        }
        for i, part in enumerate([
            {
                "name": "Filtro de Aceite Original",
                "pn": "90915-YZZF2",
                "desc": "Filtro de aceite original Toyota para motor diesel 2.8L y 3.0L",
                "models": ["2011-2015", "2016-present"],
                "price": 12500,
                "stock": True
            },
            {
                "name": "Pastillas de Freno Delanteras",
                "pn": "04465-0K270",
                "desc": "Juego completo de pastillas de freno delanteras originales Toyota",
                "models": ["2016-present"],
                "price": 28000,
                "stock": True
            },
            {
                "name": "Filtro de Aire",
                "pn": "17801-0C010",
                "desc": "Filtro de aire del motor, original Toyota",
                "models": ["2011-2015", "2016-present"],
                "price": 8500,
                "stock": True
            },
            {
                "name": "Correa de Distribución",
                "pn": "13568-59175",
                "desc": "Kit completo de correa de distribución original",
                "models": ["2011-2015"],
                "price": 65000,
                "stock": False
            },
            {
                "name": "Amortiguadores Traseros (Par)",
                "pn": "48531-0K170",
                "desc": "Par de amortiguadores traseros originales Toyota",
                "models": ["2016-present"],
                "price": 95000,
                "stock": True
            },
            {
                "name": "Batería 75Ah",
                "pn": "28800-YZZJ1",
                "desc": "Batería original Toyota 75Ah para Hilux diesel",
                "models": ["2011-2015", "2016-present"],
                "price": 42000,
                "stock": True
            },
        ])
    ]
    
    await db.parts.insert_many(parts)
    print(f"✅ Created {len(parts)} parts")
    
    # Create sample opportunities
    sources = ["mercadolibre", "olx", "facebook", "forum", "google_trends"]
    locations = ["Buenos Aires", "Córdoba", "Rosario", "Mendoza", "Mar del Plata", "La Plata"]
    statuses = ["new", "contacted", "converted", "closed"]
    
    opportunities = []
    for i in range(20):
        days_ago = random.randint(0, 30)
        created_at = datetime.utcnow() - timedelta(days=days_ago)
        
        parts_list = [
            "Filtro de aceite",
            "Pastillas de freno",
            "Amortiguadores",
            "Ópticas delanteras",
            "Parrilla frontal",
            "Espejo retrovisor",
            "Manija de puerta",
            "Kit de embrague",
            "Bujías de precalentamiento",
            "Sensor de oxígeno"
        ]
        
        part_name = random.choice(parts_list)
        source = random.choice(sources)
        model_year = random.choice(["2011-2015", "2016-present"])
        location = random.choice(locations)
        demand_score = random.randint(50, 95)
        
        # Newer opportunities are more likely to be "new"
        if days_ago < 5:
            status = "new"
        elif days_ago < 15:
            status = random.choice(["new", "contacted"])
        else:
            status = random.choice(statuses)
        
        opportunities.append({
            "id": f"opp-{i}",
            "title": f"Solicitud de {part_name} - {model_year}",
            "description": f"Cliente busca {part_name} para Toyota Hilux {model_year}. Urgente.",
            "source": source,
            "url": f"https://example.com/{source}/{i}",
            "part_name": part_name,
            "model_year_range": model_year,
            "demand_score": demand_score,
            "contact_info": f"+54 9 11 {random.randint(1000, 9999)}-{random.randint(1000, 9999)}",
            "location": location,
            "price_mentioned": random.choice([None, random.randint(5000, 100000)]),
            "status": status,
            "created_at": created_at,
            "scraped_at": created_at
        })
    
    await db.opportunities.insert_many(opportunities)
    print(f"✅ Created {len(opportunities)} opportunities")
    
    # Create sample inquiries
    inquiries = [
        {
            "id": f"inq-{i}",
            "customer_name": f"Cliente {i}",
            "customer_email": f"cliente{i}@example.com",
            "customer_phone": f"+54 9 11 {random.randint(1000, 9999)}-{random.randint(1000, 9999)}",
            "part_requested": random.choice([
                "Filtro de aceite",
                "Pastillas de freno",
                "Amortiguadores",
                "Batería"
            ]),
            "model_year": random.choice(["2011-2015", "2016-present"]),
            "message": "Necesito este repuesto urgente. ¿Tienen stock?",
            "status": random.choice(["pending", "responded", "converted"]),
            "created_at": datetime.utcnow() - timedelta(days=random.randint(0, 15))
        }
        for i in range(10)
    ]
    
    await db.inquiries.insert_many(inquiries)
    print(f"✅ Created {len(inquiries)} inquiries")
    
    # Create sample scraping logs
    logs = [
        {
            "id": f"log-{i}",
            "source": random.choice(sources),
            "status": "success" if random.random() > 0.2 else "failed",
            "opportunities_found": random.randint(1, 8),
            "error_message": None if random.random() > 0.2 else "Connection timeout",
            "execution_time": round(random.uniform(2.5, 15.0), 2),
            "created_at": datetime.utcnow() - timedelta(hours=random.randint(0, 72))
        }
        for i in range(15)
    ]
    
    await db.scraping_logs.insert_many(logs)
    print(f"✅ Created {len(logs)} scraping logs")
    
    print("\n🎉 Database seeded successfully!")
    print("\n📝 Test Credentials:")
    print("   Sales Team: ventas@bauma.com / ventas123")
    print("   Customer: cliente@example.com / cliente123")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_database())
