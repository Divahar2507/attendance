from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime, timezone, time
from passlib.context import CryptContext
from jose import JWTError, jwt
import uuid
from sqlalchemy import create_engine, Column, String, DateTime, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# PostgreSQL connection
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/infinitetech_attendance')
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'infinitetech-ai-secret-key-change-in-production')
ALGORITHM = "HS256"
security = HTTPBearer()

# Email Configuration
SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
SMTP_FROM = os.environ.get('SMTP_FROM', 'noreply@infinitetech.ai')

# Database Models
class UserDB(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)

class AttendanceDB(Base):
    __tablename__ = "attendance"
    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    user_name = Column(String, nullable=False)
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime, nullable=True)
    status = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    date = Column(String, nullable=False, index=True)

class LeaveDB(Base):
    __tablename__ = "leaves"
    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    user_name = Column(String, nullable=False)
    start_date = Column(String, nullable=False)
    end_date = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic Models
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "employee"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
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

class Attendance(BaseModel):
    id: str
    user_id: str
    user_name: str
    check_in: str
    check_out: Optional[str] = None
    status: str
    latitude: float
    longitude: float
    date: str

class LeaveRequest(BaseModel):
    start_date: str
    end_date: str
    reason: str

class Leave(BaseModel):
    id: str
    user_id: str
    user_name: str
    start_date: str
    end_date: str
    reason: str
    status: str
    created_at: str

class LeaveAction(BaseModel):
    status: str

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)) -> UserDB:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        
        user = db.query(UserDB).filter(UserDB.id == user_id).first()
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

async def get_admin_user(current_user: UserDB = Depends(get_current_user)) -> UserDB:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

def is_late(check_in_time: datetime) -> bool:
    """Check if check-in time is after 9:30 AM UTC"""
    late_time = time(9, 30)
    return check_in_time.time() > late_time

def send_email(to_email: str, subject: str, body: str):
    """Send email notification"""
    if not SMTP_USER or not SMTP_PASSWORD:
        logging.warning("SMTP credentials not configured. Email not sent.")
        return
    
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_FROM
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        logging.info(f"Email sent to {to_email}")
    except Exception as e:
        logging.error(f"Failed to send email: {str(e)}")

# Create the main app
app = FastAPI(title="Infinitetech AI Attendance System")
api_router = APIRouter(prefix="/api")

# Auth Routes
@api_router.post("/auth/register", response_model=User)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(UserDB).filter(UserDB.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    new_user = UserDB(
        id=user_id,
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        created_at=datetime.now(timezone.utc)
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return User(id=new_user.id, full_name=new_user.full_name, email=new_user.email, role=new_user.role)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=User(id=user.id, full_name=user.full_name, email=user.email, role=user.role)
    )

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: UserDB = Depends(get_current_user)):
    return User(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role
    )

# Attendance Routes
@api_router.post("/attendance/check-in", response_model=Attendance)
async def check_in(
    data: CheckInRequest,
    background_tasks: BackgroundTasks,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    today = datetime.now(timezone.utc).date().isoformat()
    existing = db.query(AttendanceDB).filter(
        AttendanceDB.user_id == current_user.id,
        AttendanceDB.date == today
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")
    
    check_in_time = datetime.now(timezone.utc)
    status_value = "Late" if is_late(check_in_time) else "Present"
    
    attendance_id = str(uuid.uuid4())
    new_attendance = AttendanceDB(
        id=attendance_id,
        user_id=current_user.id,
        user_name=current_user.full_name,
        check_in=check_in_time,
        check_out=None,
        status=status_value,
        latitude=data.latitude,
        longitude=data.longitude,
        date=today
    )
    
    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)
    
    # Send late check-in notification
    if status_value == "Late":
        background_tasks.add_task(
            send_email,
            current_user.email,
            "Late Check-in Alert",
            f"<h2>Late Check-in Alert</h2><p>Hi {current_user.full_name},</p><p>You checked in late today at {check_in_time.strftime('%I:%M %p UTC')}.</p><p>Please ensure to check in before 9:30 AM UTC.</p><p>Best regards,<br>Infinitetech AI HR Team</p>"
        )
    
    return Attendance(
        id=new_attendance.id,
        user_id=new_attendance.user_id,
        user_name=new_attendance.user_name,
        check_in=new_attendance.check_in.isoformat(),
        check_out=new_attendance.check_out.isoformat() if new_attendance.check_out else None,
        status=new_attendance.status,
        latitude=new_attendance.latitude,
        longitude=new_attendance.longitude,
        date=new_attendance.date
    )

@api_router.post("/attendance/check-out")
async def check_out(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date().isoformat()
    attendance = db.query(AttendanceDB).filter(
        AttendanceDB.user_id == current_user.id,
        AttendanceDB.date == today,
        AttendanceDB.check_out == None
    ).first()
    
    if not attendance:
        raise HTTPException(status_code=400, detail="No active check-in found for today")
    
    check_out_time = datetime.now(timezone.utc)
    attendance.check_out = check_out_time
    db.commit()
    
    return {"message": "Checked out successfully", "check_out": check_out_time.isoformat()}

@api_router.get("/attendance/my-history", response_model=List[Attendance])
async def get_my_attendance(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    records = db.query(AttendanceDB).filter(
        AttendanceDB.user_id == current_user.id
    ).order_by(AttendanceDB.check_in.desc()).limit(100).all()
    
    return [
        Attendance(
            id=r.id,
            user_id=r.user_id,
            user_name=r.user_name,
            check_in=r.check_in.isoformat(),
            check_out=r.check_out.isoformat() if r.check_out else None,
            status=r.status,
            latitude=r.latitude,
            longitude=r.longitude,
            date=r.date
        )
        for r in records
    ]

@api_router.get("/attendance/today-summary", response_model=List[Attendance])
async def get_today_summary(current_user: UserDB = Depends(get_admin_user), db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date().isoformat()
    records = db.query(AttendanceDB).filter(
        AttendanceDB.date == today
    ).order_by(AttendanceDB.check_in.desc()).all()
    
    return [
        Attendance(
            id=r.id,
            user_id=r.user_id,
            user_name=r.user_name,
            check_in=r.check_in.isoformat(),
            check_out=r.check_out.isoformat() if r.check_out else None,
            status=r.status,
            latitude=r.latitude,
            longitude=r.longitude,
            date=r.date
        )
        for r in records
    ]

# Leave Routes
@api_router.post("/leave/request", response_model=Leave)
async def request_leave(
    leave_data: LeaveRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    leave_id = str(uuid.uuid4())
    new_leave = LeaveDB(
        id=leave_id,
        user_id=current_user.id,
        user_name=current_user.full_name,
        start_date=leave_data.start_date,
        end_date=leave_data.end_date,
        reason=leave_data.reason,
        status="Pending",
        created_at=datetime.now(timezone.utc)
    )
    
    db.add(new_leave)
    db.commit()
    db.refresh(new_leave)
    
    return Leave(
        id=new_leave.id,
        user_id=new_leave.user_id,
        user_name=new_leave.user_name,
        start_date=new_leave.start_date,
        end_date=new_leave.end_date,
        reason=new_leave.reason,
        status=new_leave.status,
        created_at=new_leave.created_at.isoformat()
    )

@api_router.get("/leave/my-requests", response_model=List[Leave])
async def get_my_leaves(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    leaves = db.query(LeaveDB).filter(
        LeaveDB.user_id == current_user.id
    ).order_by(LeaveDB.created_at.desc()).limit(100).all()
    
    return [
        Leave(
            id=l.id,
            user_id=l.user_id,
            user_name=l.user_name,
            start_date=l.start_date,
            end_date=l.end_date,
            reason=l.reason,
            status=l.status,
            created_at=l.created_at.isoformat()
        )
        for l in leaves
    ]

@api_router.get("/leave/pending", response_model=List[Leave])
async def get_pending_leaves(current_user: UserDB = Depends(get_admin_user), db: Session = Depends(get_db)):
    leaves = db.query(LeaveDB).filter(
        LeaveDB.status == "Pending"
    ).order_by(LeaveDB.created_at.desc()).all()
    
    return [
        Leave(
            id=l.id,
            user_id=l.user_id,
            user_name=l.user_name,
            start_date=l.start_date,
            end_date=l.end_date,
            reason=l.reason,
            status=l.status,
            created_at=l.created_at.isoformat()
        )
        for l in leaves
    ]

@api_router.put("/leave/{leave_id}/action")
async def action_leave(
    leave_id: str,
    action: LeaveAction,
    background_tasks: BackgroundTasks,
    current_user: UserDB = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    if action.status not in ["Approved", "Rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    leave = db.query(LeaveDB).filter(LeaveDB.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    
    leave.status = action.status
    db.commit()
    
    # Get employee email
    employee = db.query(UserDB).filter(UserDB.id == leave.user_id).first()
    if employee:
        background_tasks.add_task(
            send_email,
            employee.email,
            f"Leave Request {action.status}",
            f"<h2>Leave Request {action.status}</h2><p>Hi {employee.full_name},</p><p>Your leave request from {leave.start_date} to {leave.end_date} has been <strong>{action.status.lower()}</strong>.</p><p>Reason: {leave.reason}</p><p>Best regards,<br>Infinitetech AI HR Team</p>"
        )
    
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
