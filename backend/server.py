from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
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
    source: str  # mercadolibre, olx, forum, facebook, google_trends
    url: Optional[str] = None
    part_name: str
    model_year_range: str  # "2011-2015" or "2016-present"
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
    model_year_range: str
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
    compatible_models: List[str]  # ["2011-2015", "2016-present"]
    price: float
    in_stock: bool
    image_base64: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PartCreate(BaseModel):
    name: str
    part_number: str
    description: str
    compatible_models: List[str]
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
    model_year_range: Optional[str] = None,
    source: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if model_year_range:
        query['model_year_range'] = model_year_range
    if source:
        query['source'] = source
    if status:
        query['status'] = status
    if min_score:
        query['demand_score'] = {'$gte': min_score}
    
    opportunities = await db.opportunities.find(query).sort('created_at', -1).to_list(1000)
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
    model_year_range: Optional[str] = None,
    in_stock: Optional[bool] = None
):
    query = {}
    if model_year_range:
        query['compatible_models'] = model_year_range
    if in_stock is not None:
        query['in_stock'] = in_stock
    
    parts = await db.parts.find(query).to_list(1000)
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
    """Background task for scheduled scraping"""
    logger.info("Running scheduled scraping job")
    try:
        result = await orchestrator.run_all()
        logger.info(f"Scheduled scraping complete: {result['total_new_opportunities']} new opportunities")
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
    
    # Get opportunities by model year
    old_model_count = await db.opportunities.count_documents({"model_year_range": "2011-2015"})
    new_model_count = await db.opportunities.count_documents({"model_year_range": "2016-present"})
    
    return {
        "total_opportunities": total_opportunities,
        "new_opportunities": new_opportunities,
        "contacted": contacted,
        "converted": converted,
        "total_inquiries": total_inquiries,
        "pending_inquiries": pending_inquiries,
        "by_model_year": {
            "2011-2015": old_model_count,
            "2016-present": new_model_count
        }
    }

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

# Include the router
app.include_router(api_router)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
