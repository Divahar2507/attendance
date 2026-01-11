from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional
from datetime import datetime, timezone, time
from passlib.context import CryptContext
from jose import JWTError, jwt
import uuid

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'infinitetech-ai-secret-key-change-in-production')
ALGORITHM = "HS256"
security = HTTPBearer()

# Create the main app
app = FastAPI(title="Infinitetech AI Attendance System")
api_router = APIRouter(prefix="/api")

# Models
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "employee"  # admin or employee

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    full_name: str
    email: str
    role: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

class CheckInRequest(BaseModel):
    latitude: float
    longitude: float

class CheckOutRequest(BaseModel):
    attendance_id: str

class Attendance(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    user_name: str
    check_in: str
    check_out: Optional[str] = None
    status: str  # Present, Late, Absent
    latitude: float
    longitude: float
    date: str

class LeaveRequest(BaseModel):
    start_date: str
    end_date: str
    reason: str

class Leave(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    user_name: str
    start_date: str
    end_date: str
    reason: str
    status: str  # Pending, Approved, Rejected
    created_at: str

class LeaveAction(BaseModel):
    status: str  # Approved or Rejected

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

async def get_admin_user(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

def is_late(check_in_time: datetime) -> bool:
    """Check if check-in time is after 9:30 AM UTC"""
    late_time = time(9, 30)
    return check_in_time.time() > late_time

# Auth Routes
@api_router.post("/auth/register", response_model=User)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "full_name": user_data.full_name,
        "email": user_data.email,
        "hashed_password": hash_password(user_data.password),
        "role": user_data.role,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    return User(id=user_id, full_name=user_data.full_name, email=user_data.email, role=user_data.role)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token({"sub": user["id"], "email": user["email"], "role": user["role"]})
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=User(id=user["id"], full_name=user["full_name"], email=user["email"], role=user["role"])
    )

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: dict = Depends(get_current_user)):
    return User(
        id=current_user["id"],
        full_name=current_user["full_name"],
        email=current_user["email"],
        role=current_user["role"]
    )

# Attendance Routes
@api_router.post("/attendance/check-in", response_model=Attendance)
async def check_in(data: CheckInRequest, current_user: dict = Depends(get_current_user)):
    # Check if already checked in today
    today = datetime.now(timezone.utc).date().isoformat()
    existing = await db.attendance.find_one({
        "user_id": current_user["id"],
        "date": today
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")
    
    check_in_time = datetime.now(timezone.utc)
    status_value = "Late" if is_late(check_in_time) else "Present"
    
    attendance_id = str(uuid.uuid4())
    attendance_doc = {
        "id": attendance_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "check_in": check_in_time.isoformat(),
        "check_out": None,
        "status": status_value,
        "latitude": data.latitude,
        "longitude": data.longitude,
        "date": today
    }
    
    await db.attendance.insert_one(attendance_doc)
    
    return Attendance(**attendance_doc)

@api_router.post("/attendance/check-out")
async def check_out(current_user: dict = Depends(get_current_user)):
    today = datetime.now(timezone.utc).date().isoformat()
    attendance = await db.attendance.find_one({
        "user_id": current_user["id"],
        "date": today,
        "check_out": None
    })
    
    if not attendance:
        raise HTTPException(status_code=400, detail="No active check-in found for today")
    
    check_out_time = datetime.now(timezone.utc).isoformat()
    await db.attendance.update_one(
        {"id": attendance["id"]},
        {"$set": {"check_out": check_out_time}}
    )
    
    return {"message": "Checked out successfully", "check_out": check_out_time}

@api_router.get("/attendance/my-history", response_model=List[Attendance])
async def get_my_attendance(current_user: dict = Depends(get_current_user)):
    # Get current month's attendance
    now = datetime.now(timezone.utc)
    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()
    
    attendance_records = await db.attendance.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("check_in", -1).to_list(100)
    
    return [Attendance(**record) for record in attendance_records]

@api_router.get("/attendance/today-summary", response_model=List[Attendance])
async def get_today_summary(current_user: dict = Depends(get_admin_user)):
    today = datetime.now(timezone.utc).date().isoformat()
    
    attendance_records = await db.attendance.find(
        {"date": today},
        {"_id": 0}
    ).sort("check_in", -1).to_list(1000)
    
    return [Attendance(**record) for record in attendance_records]

# Leave Routes
@api_router.post("/leave/request", response_model=Leave)
async def request_leave(leave_data: LeaveRequest, current_user: dict = Depends(get_current_user)):
    leave_id = str(uuid.uuid4())
    leave_doc = {
        "id": leave_id,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "start_date": leave_data.start_date,
        "end_date": leave_data.end_date,
        "reason": leave_data.reason,
        "status": "Pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.leaves.insert_one(leave_doc)
    return Leave(**leave_doc)

@api_router.get("/leave/my-requests", response_model=List[Leave])
async def get_my_leaves(current_user: dict = Depends(get_current_user)):
    leaves = await db.leaves.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return [Leave(**leave) for leave in leaves]

@api_router.get("/leave/pending", response_model=List[Leave])
async def get_pending_leaves(current_user: dict = Depends(get_admin_user)):
    leaves = await db.leaves.find(
        {"status": "Pending"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(1000)
    
    return [Leave(**leave) for leave in leaves]

@api_router.put("/leave/{leave_id}/action")
async def action_leave(leave_id: str, action: LeaveAction, current_user: dict = Depends(get_admin_user)):
    if action.status not in ["Approved", "Rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.leaves.update_one(
        {"id": leave_id},
        {"$set": {"status": action.status}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Leave request not found")
    
    return {"message": f"Leave request {action.status.lower()} successfully"}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    # Create default admin if not exists
    admin = await db.users.find_one({"email": "admin@infinitetech.ai"})
    if not admin:
        admin_doc = {
            "id": str(uuid.uuid4()),
            "full_name": "Admin User",
            "email": "admin@infinitetech.ai",
            "hashed_password": hash_password("admin123"),
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(admin_doc)
        logger.info("Default admin created: admin@infinitetech.ai / admin123")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
