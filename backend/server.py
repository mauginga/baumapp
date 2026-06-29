from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import asyncio
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import jwt
import bcrypt
from bson import ObjectId
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from scrapers import ScrapingOrchestrator

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'bauma_db')]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'bauma-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24 * 7  # 7 days

# Create the main app
app = FastAPI(title="BAUMA Opportunity Detector API")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# ============= MODELS =============

class UserRole:
    SALES_TEAM = "sales_team"
    CUSTOMER = "customer"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    role: str  # sales_team or customer
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

class Opportunity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    source: str  # mercadolibre, forum, google_trends
    url: Optional[str] = None
    part_name: str
    vehicle_make: str = "Unknown"  # Toyota, VW, Ford, etc.
    vehicle_model: str = "Unknown"  # Hilux, Amarok, Onix, etc.
    vehicle_year: Optional[str] = None  # 2020, 2018, etc.
    vehicle_category: str = "unknown"  # pickup, sedan, suv, hatchback
    demand_score: int  # 1-100
    contact_info: Optional[str] = None
    location: Optional[str] = None
    price_mentioned: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "new"  # new, contacted, converted, closed
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

class OpportunityCreate(BaseModel):
    title: str
    description: str
    source: str
    url: Optional[str] = None
    part_name: str
    vehicle_make: str = "Unknown"
    vehicle_model: str = "Unknown"
    vehicle_year: Optional[str] = None
    vehicle_category: str = "unknown"
    demand_score: int
    contact_info: Optional[str] = None
    location: Optional[str] = None
    price_mentioned: Optional[float] = None

class OpportunityUpdate(BaseModel):
    status: Optional[str] = None
    contact_info: Optional[str] = None

class Part(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    part_number: str
    description: str
    vehicle_make: str
    vehicle_model: str
    compatible_years: List[str] = []  # ["2018", "2019", "2020"]
    vehicle_category: str = "unknown"
    price: float
    in_stock: bool
    image_base64: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PartCreate(BaseModel):
    name: str
    part_number: str
    description: str
    vehicle_make: str
    vehicle_model: str
    compatible_years: List[str] = []
    vehicle_category: str = "unknown"
    price: float
    in_stock: bool
    image_base64: Optional[str] = None

class CustomerInquiry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_name: str
    customer_email: EmailStr
    customer_phone: Optional[str] = None
    part_requested: str
    model_year: str
    message: str
    status: str = "pending"  # pending, responded, converted
    created_at: datetime = Field(default_factory=datetime.utcnow)

class InquiryCreate(BaseModel):
    customer_name: str
    customer_email: EmailStr
    customer_phone: Optional[str] = None
    part_requested: str
    model_year: str
    message: str

class Notification(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str  # high_score_opportunity, new_inquiry, scraping_complete
    title: str
    message: str
    payload: Optional[dict] = None
    read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class NotificationConfig(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    webhook_url: Optional[str] = None
    min_demand_score: int = 80
    notify_new_inquiries: bool = True
    notify_high_score: bool = True
    enabled: bool = True
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class NotificationConfigUpdate(BaseModel):
    webhook_url: Optional[str] = None
    min_demand_score: Optional[int] = None
    notify_new_inquiries: Optional[bool] = None
    notify_high_score: Optional[bool] = None
    enabled: Optional[bool] = None

class ScrapingLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    status: str  # success, failed
    opportunities_found: int
    error_message: Optional[str] = None
    execution_time: float
    created_at: datetime = Field(default_factory=datetime.utcnow)

# ============= HELPER FUNCTIONS =============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, email: str, role: str) -> str:
    payload = {
        'user_id': user_id,
        'email': email,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def require_sales_team(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user['role'] != UserRole.SALES_TEAM:
        raise HTTPException(status_code=403, detail="Sales team access required")
    return current_user

# ============= AUTH ROUTES =============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate role
    if user_data.role not in [UserRole.SALES_TEAM, UserRole.CUSTOMER]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Hash password
    hashed_pw = hash_password(user_data.password)
    
    # Create user
    user = User(
        email=user_data.email,
        name=user_data.name,
        role=user_data.role
    )
    
    user_dict = user.dict()
    user_dict['password'] = hashed_pw
    
    await db.users.insert_one(user_dict)
    
    # Create token
    token = create_access_token(user.id, user.email, user.role)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"email": credentials.email})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(credentials.password, user_doc['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create user object
    user = User(
        id=user_doc['id'],
        email=user_doc['email'],
        name=user_doc['name'],
        role=user_doc['role'],
        created_at=user_doc['created_at']
    )
    
    # Create token
    token = create_access_token(user.id, user.email, user.role)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user
    )

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: dict = Depends(get_current_user)):
    user_doc = await db.users.find_one({"id": current_user['user_id']})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**user_doc)

# ============= OPPORTUNITY ROUTES =============

@api_router.get("/opportunities", response_model=List[Opportunity])
async def get_opportunities(
    vehicle_make: Optional[str] = None,
    vehicle_model: Optional[str] = None,
    vehicle_category: Optional[str] = None,
    source: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if vehicle_make:
        query['vehicle_make'] = vehicle_make
    if vehicle_model:
        query['vehicle_model'] = vehicle_model
    if vehicle_category:
        query['vehicle_category'] = vehicle_category
    if source:
        query['source'] = source
    if status:
        query['status'] = status
    if min_score:
        query['demand_score'] = {'$gte': min_score}
    
    opportunities = await db.opportunities.find(query, {"_id": 0}).sort('created_at', -1).limit(500).to_list(500)
    return [Opportunity(**opp) for opp in opportunities]

@api_router.post("/opportunities", response_model=Opportunity)
async def create_opportunity(
    opp_data: OpportunityCreate,
    current_user: dict = Depends(require_sales_team)
):
    opportunity = Opportunity(**opp_data.dict())
    await db.opportunities.insert_one(opportunity.dict())
    return opportunity

@api_router.get("/opportunities/{opportunity_id}", response_model=Opportunity)
async def get_opportunity(
    opportunity_id: str,
    current_user: dict = Depends(get_current_user)
):
    opp = await db.opportunities.find_one({"id": opportunity_id})
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return Opportunity(**opp)

@api_router.patch("/opportunities/{opportunity_id}", response_model=Opportunity)
async def update_opportunity(
    opportunity_id: str,
    update_data: OpportunityUpdate,
    current_user: dict = Depends(require_sales_team)
):
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    
    result = await db.opportunities.find_one_and_update(
        {"id": opportunity_id},
        {"$set": update_dict},
        return_document=True
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    
    return Opportunity(**result)

# ============= PARTS CATALOG ROUTES =============

@api_router.get("/parts", response_model=List[Part])
async def get_parts(
    vehicle_make: Optional[str] = None,
    vehicle_model: Optional[str] = None,
    in_stock: Optional[bool] = None
):
    query = {}
    if vehicle_make:
        query['vehicle_make'] = vehicle_make
    if vehicle_model:
        query['vehicle_model'] = vehicle_model
    if in_stock is not None:
        query['in_stock'] = in_stock
    
    parts = await db.parts.find(query, {"_id": 0}).to_list(1000)
    return [Part(**part) for part in parts]

@api_router.post("/parts", response_model=Part)
async def create_part(
    part_data: PartCreate,
    current_user: dict = Depends(require_sales_team)
):
    part = Part(**part_data.dict())
    await db.parts.insert_one(part.dict())
    return part

@api_router.get("/parts/{part_id}", response_model=Part)
async def get_part(part_id: str):
    part = await db.parts.find_one({"id": part_id})
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")
    return Part(**part)

# ============= CUSTOMER INQUIRY ROUTES =============

@api_router.post("/inquiries", response_model=CustomerInquiry)
async def create_inquiry(inquiry_data: InquiryCreate):
    inquiry = CustomerInquiry(**inquiry_data.dict())
    await db.inquiries.insert_one(inquiry.dict())
    
    # Trigger notification
    await create_notification(
        notification_type="new_inquiry",
        title=f"Nueva consulta de {inquiry.customer_name}",
        message=f"Solicita: {inquiry.part_requested} ({inquiry.model_year})",
        payload={
            "inquiry_id": inquiry.id,
            "customer_name": inquiry.customer_name,
            "customer_email": inquiry.customer_email,
            "part_requested": inquiry.part_requested,
            "model_year": inquiry.model_year,
        }
    )
    
    return inquiry

@api_router.get("/inquiries", response_model=List[CustomerInquiry])
async def get_inquiries(
    status: Optional[str] = None,
    current_user: dict = Depends(require_sales_team)
):
    query = {}
    if status:
        query['status'] = status
    
    inquiries = await db.inquiries.find(query).sort('created_at', -1).to_list(1000)
    return [CustomerInquiry(**inq) for inq in inquiries]

@api_router.patch("/inquiries/{inquiry_id}", response_model=CustomerInquiry)
async def update_inquiry(
    inquiry_id: str,
    status: str,
    current_user: dict = Depends(require_sales_team)
):
    result = await db.inquiries.find_one_and_update(
        {"id": inquiry_id},
        {"$set": {"status": status}},
        return_document=True
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    
    return CustomerInquiry(**result)

# ============= SCRAPING & AUTOMATION =============

# Global orchestrator instance
orchestrator = ScrapingOrchestrator(db)

async def run_scheduled_scraping():
    """Background task for scheduled scraping with notifications for high-score opportunities"""
    logger.info("Running scheduled scraping job")
    try:
        # Count opportunities before
        config = await db.notification_config.find_one({})
        min_score = (config or {}).get("min_demand_score", 80)
        
        result = await orchestrator.run_all()
        new_count = result['total_new_opportunities']
        logger.info(f"Scheduled scraping complete: {new_count} new opportunities")
        
        # Notify about high-score opportunities found
        if new_count > 0:
            five_min_ago = datetime.utcnow() - timedelta(minutes=5)
            high_score_opps = await db.opportunities.find({
                "created_at": {"$gte": five_min_ago},
                "demand_score": {"$gte": min_score}
            }).to_list(50)
            
            if high_score_opps:
                await create_notification(
                    notification_type="high_score_opportunity",
                    title=f"¡{len(high_score_opps)} oportunidades de alta demanda!",
                    message=f"Nuevas oportunidades con score ≥{min_score} detectadas",
                    payload={
                        "count": len(high_score_opps),
                        "opportunities": [
                            {
                                "id": o["id"],
                                "title": o["title"][:100],
                                "part_name": o["part_name"],
                                "demand_score": o["demand_score"],
                                "source": o["source"],
                                "model_year_range": o["model_year_range"],
                                "url": o.get("url"),
                            }
                            for o in high_score_opps[:10]
                        ]
                    }
                )
            
            # General notification about scraping completion
            await create_notification(
                notification_type="scraping_complete",
                title="Rastreo diario completado",
                message=f"{new_count} nuevas oportunidades agregadas a la base de datos",
                payload={
                    "total_new": new_count,
                    "execution_time": result["total_execution_time"],
                    "results": result["results"]
                }
            )
    except Exception as e:
        logger.error(f"Scheduled scraping failed: {e}")

@api_router.post("/scraping/trigger")
async def trigger_scraping(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_sales_team)
):
    """Manual trigger for scraping - runs in background"""
    background_tasks.add_task(run_scheduled_scraping)
    return {
        "message": "Rastreo iniciado. Las nuevas oportunidades aparecerán en breve.",
        "status": "queued",
        "sources": ["mercadolibre", "forums", "google_trends"]
    }

@api_router.post("/scraping/trigger/{source}")
async def trigger_single_scraper(
    source: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_sales_team)
):
    """Trigger a single scraper"""
    if source not in ["mercadolibre", "forums", "google_trends"]:
        raise HTTPException(status_code=400, detail="Invalid source")
    
    async def run_single():
        await orchestrator.run_scraper(source)
    
    background_tasks.add_task(run_single)
    return {"message": f"Rastreo de {source} iniciado", "status": "queued"}

@api_router.get("/scraping/logs", response_model=List[ScrapingLog])
async def get_scraping_logs(current_user: dict = Depends(require_sales_team)):
    logs = await db.scraping_logs.find().sort('created_at', -1).limit(50).to_list(50)
    return [ScrapingLog(**log) for log in logs]

@api_router.get("/scraping/status")
async def get_scraping_status(current_user: dict = Depends(require_sales_team)):
    """Get current scheduler status and last scraping info"""
    latest_logs = await db.scraping_logs.find().sort('created_at', -1).limit(5).to_list(5)
    
    return {
        "scheduler_active": True,
        "scheduled_time": "Daily at 06:00 AM (Argentina time)",
        "next_run": "Tomorrow 06:00 AM",
        "sources": ["mercadolibre", "forums", "google_trends"],
        "recent_logs": [
            {
                "source": log["source"],
                "status": log["status"],
                "opportunities_found": log["opportunities_found"],
                "execution_time": log["execution_time"],
                "created_at": log["created_at"].isoformat() if isinstance(log["created_at"], datetime) else log["created_at"]
            }
            for log in latest_logs
        ]
    }

# ============= STATS & DASHBOARD =============

@api_router.get("/stats/dashboard")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    total_opportunities = await db.opportunities.count_documents({})
    new_opportunities = await db.opportunities.count_documents({"status": "new"})
    contacted = await db.opportunities.count_documents({"status": "contacted"})
    converted = await db.opportunities.count_documents({"status": "converted"})
    
    total_inquiries = await db.inquiries.count_documents({})
    pending_inquiries = await db.inquiries.count_documents({"status": "pending"})
    
    # Aggregate by vehicle make (top 10)
    pipeline = [
        {"$group": {"_id": "$vehicle_make", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    by_make = await db.opportunities.aggregate(pipeline).to_list(10)
    
    return {
        "total_opportunities": total_opportunities,
        "new_opportunities": new_opportunities,
        "contacted": contacted,
        "converted": converted,
        "total_inquiries": total_inquiries,
        "pending_inquiries": pending_inquiries,
        "by_make": [
            {"make": m["_id"] or "Unknown", "count": m["count"]}
            for m in by_make if m["_id"]
        ]
    }

# ============= VEHICLES METADATA =============

@api_router.get("/vehicles")
async def get_vehicles():
    """Get list of supported vehicles (Top 20 Argentina)"""
    from scrapers.vehicles import TOP_ARGENTINE_VEHICLES, get_vehicle_brands
    return {
        "vehicles": TOP_ARGENTINE_VEHICLES,
        "brands": get_vehicle_brands(),
    }

@api_router.get("/vehicles/brands")
async def get_brands():
    """Get list of vehicle brands"""
    from scrapers.vehicles import get_vehicle_brands
    return {"brands": get_vehicle_brands()}

@api_router.get("/vehicles/brands/{brand}/models")
async def get_models(brand: str):
    """Get models for a brand"""
    from scrapers.vehicles import get_models_by_brand
    return {"models": get_models_by_brand(brand)}

# ============= HEALTH CHECK =============

@api_router.get("/")
async def root():
    return {"message": "BAUMA Opportunity Detector API", "status": "running"}

@api_router.get("/health")
async def health_check():
    try:
        await db.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {str(e)}")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    scheduler.shutdown(wait=False)
    client.close()

# ============= NOTIFICATIONS =============

async def send_webhook_notification(notification: dict):
    """Send notification to configured webhook URL (e.g., n8n, Zapier)"""
    try:
        config = await db.notification_config.find_one({})
        if not config or not config.get("enabled") or not config.get("webhook_url"):
            return
        
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(config["webhook_url"], json=notification)
            logger.info(f"Webhook notification sent: {notification.get('type')}")
    except Exception as e:
        logger.error(f"Webhook delivery failed: {e}")

async def create_notification(notification_type: str, title: str, message: str, payload: dict = None):
    """Create a notification record and trigger webhook if configured"""
    notif = {
        "id": str(uuid.uuid4()),
        "type": notification_type,
        "title": title,
        "message": message,
        "payload": payload or {},
        "read": False,
        "created_at": datetime.utcnow()
    }
    await db.notifications.insert_one(notif)
    
    # Send webhook in background (fire-and-forget)
    notif_for_webhook = {**notif, "created_at": notif["created_at"].isoformat()}
    asyncio.create_task(send_webhook_notification(notif_for_webhook))
    
    return notif

@api_router.get("/notifications", response_model=List[Notification])
async def get_notifications(
    unread_only: bool = False,
    limit: int = 50,
    current_user: dict = Depends(require_sales_team)
):
    query = {"read": False} if unread_only else {}
    notifications = await db.notifications.find(query).sort('created_at', -1).limit(limit).to_list(limit)
    return [Notification(**n) for n in notifications]

@api_router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    current_user: dict = Depends(require_sales_team)
):
    await db.notifications.update_one(
        {"id": notification_id},
        {"$set": {"read": True}}
    )
    return {"status": "ok"}

@api_router.patch("/notifications/read-all")
async def mark_all_notifications_read(current_user: dict = Depends(require_sales_team)):
    result = await db.notifications.update_many(
        {"read": False},
        {"$set": {"read": True}}
    )
    return {"status": "ok", "updated": result.modified_count}

@api_router.get("/notifications/config")
async def get_notification_config(current_user: dict = Depends(require_sales_team)):
    config = await db.notification_config.find_one({}, {"_id": 0})
    if not config:
        # Return default and insert
        default = NotificationConfig().dict()
        await db.notification_config.insert_one(default.copy())
        # Re-read without _id
        config = await db.notification_config.find_one({}, {"_id": 0})
    # Convert datetime to ISO string for JSON
    if config and isinstance(config.get("updated_at"), datetime):
        config["updated_at"] = config["updated_at"].isoformat()
    return config

@api_router.patch("/notifications/config")
async def update_notification_config(
    update: NotificationConfigUpdate,
    current_user: dict = Depends(require_sales_team)
):
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    update_dict["updated_at"] = datetime.utcnow()
    
    await db.notification_config.update_one(
        {},
        {"$set": update_dict},
        upsert=True
    )
    
    config = await db.notification_config.find_one({}, {"_id": 0})
    if config and isinstance(config.get("updated_at"), datetime):
        config["updated_at"] = config["updated_at"].isoformat()
    return config

# ============= EXPORT =============

@api_router.get("/export/opportunities/csv")
async def export_opportunities_csv(
    model_year_range: Optional[str] = None,
    source: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(require_sales_team)
):
    """Export opportunities as CSV"""
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    query = {}
    if model_year_range:
        query['model_year_range'] = model_year_range
    if source:
        query['source'] = source
    if status:
        query['status'] = status
    
    opportunities = await db.opportunities.find(query, {"_id": 0}).sort('created_at', -1).to_list(10000)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "ID", "Título", "Repuesto", "Modelo", "Fuente", "Puntuación", 
        "Estado", "Ubicación", "Precio", "URL", "Fecha", "Contacto"
    ])
    
    for opp in opportunities:
        writer.writerow([
            opp.get("id", ""),
            opp.get("title", ""),
            opp.get("part_name", ""),
            opp.get("model_year_range", ""),
            opp.get("source", ""),
            opp.get("demand_score", 0),
            opp.get("status", ""),
            opp.get("location", ""),
            opp.get("price_mentioned", ""),
            opp.get("url", ""),
            opp.get("created_at", "").isoformat() if isinstance(opp.get("created_at"), datetime) else opp.get("created_at", ""),
            opp.get("contact_info", ""),
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=bauma_oportunidades_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        }
    )

@api_router.get("/export/inquiries/csv")
async def export_inquiries_csv(current_user: dict = Depends(require_sales_team)):
    """Export customer inquiries as CSV"""
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    inquiries = await db.inquiries.find({}, {"_id": 0}).sort('created_at', -1).to_list(10000)
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Cliente", "Email", "Teléfono", "Repuesto Solicitado", 
        "Modelo", "Mensaje", "Estado", "Fecha"
    ])
    
    for inq in inquiries:
        writer.writerow([
            inq.get("id", ""),
            inq.get("customer_name", ""),
            inq.get("customer_email", ""),
            inq.get("customer_phone", ""),
            inq.get("part_requested", ""),
            inq.get("model_year", ""),
            inq.get("message", ""),
            inq.get("status", ""),
            inq.get("created_at", "").isoformat() if isinstance(inq.get("created_at"), datetime) else inq.get("created_at", ""),
        ])
    
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=bauma_consultas_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        }
    )

# ============= TRENDS ANALYTICS =============

@api_router.get("/analytics/trends")
async def get_trends_analytics(current_user: dict = Depends(get_current_user)):
    """Get aggregated trends and analytics data"""
    # Top parts by demand
    pipeline_parts = [
        {"$group": {
            "_id": "$part_name",
            "count": {"$sum": 1},
            "avg_score": {"$avg": "$demand_score"},
            "max_score": {"$max": "$demand_score"}
        }},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    top_parts = await db.opportunities.aggregate(pipeline_parts).to_list(10)
    
    # By source
    pipeline_source = [
        {"$group": {
            "_id": "$source",
            "count": {"$sum": 1},
            "avg_score": {"$avg": "$demand_score"}
        }}
    ]
    by_source = await db.opportunities.aggregate(pipeline_source).to_list(20)
    
    # By model year
    pipeline_model = [
        {"$group": {
            "_id": "$model_year_range",
            "count": {"$sum": 1},
            "avg_score": {"$avg": "$demand_score"}
        }}
    ]
    by_model = await db.opportunities.aggregate(pipeline_model).to_list(10)
    
    # By location (top 10 Argentine provinces)
    pipeline_location = [
        {"$match": {"location": {"$ne": "Argentina", "$exists": True}}},
        {"$group": {
            "_id": "$location",
            "count": {"$sum": 1}
        }},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    by_location = await db.opportunities.aggregate(pipeline_location).to_list(10)
    
    # Daily trend (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    pipeline_daily = [
        {"$match": {"created_at": {"$gte": thirty_days_ago}}},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id": 1}}
    ]
    daily_trend = await db.opportunities.aggregate(pipeline_daily).to_list(30)
    
    return {
        "top_parts": [
            {"name": p["_id"], "count": p["count"], "avg_score": round(p["avg_score"], 1), "max_score": p["max_score"]}
            for p in top_parts if p["_id"]
        ],
        "by_source": [
            {"source": s["_id"], "count": s["count"], "avg_score": round(s["avg_score"], 1)}
            for s in by_source if s["_id"]
        ],
        "by_model_year": [
            {"model": m["_id"], "count": m["count"], "avg_score": round(m["avg_score"], 1)}
            for m in by_model if m["_id"]
        ],
        "by_location": [
            {"location": l["_id"], "count": l["count"]}
            for l in by_location if l["_id"]
        ],
        "daily_trend": [
            {"date": d["_id"], "count": d["count"]}
            for d in daily_trend
        ]
    }

# ============= SCHEDULER (Daily automation) =============

scheduler = AsyncIOScheduler(timezone="America/Argentina/Buenos_Aires")

@app.on_event("startup")
async def startup_scheduler():
    """Initialize and start the APScheduler for daily scraping at 6 AM"""
    try:
        scheduler.add_job(
            run_scheduled_scraping,
            CronTrigger(hour=6, minute=0),  # Every day at 6:00 AM Argentina time
            id="daily_scraping",
            name="Daily BAUMA scraping",
            replace_existing=True,
        )
        scheduler.start()
        logger.info("✅ APScheduler started - Daily scraping at 06:00 AM Argentina time")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")

# ============= INCLUDE ROUTER & MIDDLEWARE (must be at the end after all routes) =============

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
