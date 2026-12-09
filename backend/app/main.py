from contextlib import asynccontextmanager
from datetime import datetime
import os
from pathlib import Path
import sys
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .admin import router as admin_router
from .ai_assistant import router as ai_assistant_router
from .booking import router as booking_router
from .buyer_ai import router as buyer_ai_router
from .buyer_orders import router as buyer_orders_router
from .compare import router as compare_router
from .database import Base, engine, get_db
from .dependencies import get_current_user
from .email_service import OUTBOX_DIR, router as email_router
from .marketplace import StoreType, router as marketplace_router
from .models import Store, User
from .reports import router as reports_router
from .security import create_access_token, hash_password, verify_password
from .seller_orders import router as seller_orders_router
from .uploads import STATIC_ROOT, UPLOADS_DIR, router as uploads_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Development bootstrap; use Alembic migrations for deployment.
    Base.metadata.create_all(bind=engine)
    STATIC_ROOT.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    if os.getenv("OBALAI_AUTO_SEED", "1") != "0" and "pytest" not in sys.modules:
        try:
            from .seed import seed_marketplace

            seed_marketplace()
        except Exception:
            pass
    yield


app = FastAPI(title="ObalAi API", version="0.2.0", lifespan=lifespan)
app.include_router(marketplace_router)
app.include_router(booking_router)
app.include_router(buyer_orders_router)
app.include_router(compare_router)
app.include_router(buyer_ai_router)
app.include_router(ai_assistant_router)
app.include_router(seller_orders_router)
app.include_router(admin_router)
app.include_router(uploads_router)
app.include_router(email_router)
app.include_router(reports_router)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["buyer", "seller"] = "buyer"
    full_name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=32)
    # Optional quick store creation for sellers right during registration
    store_name: str | None = Field(default=None, max_length=160)
    store_type: StoreType | None = None
    store_city: str | None = Field(default=None, max_length=120)
    store_address: str | None = Field(default=None, max_length=500)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=32)
    default_delivery_address: str | None = Field(default=None, max_length=500)


class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    role: str
    full_name: str | None = None
    phone: str | None = None
    default_delivery_address: str | None = None
    is_active: bool = True
    created_at: datetime


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserResponse


class PasswordChangeResponse(BaseModel):
    changed: bool = True


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


@app.post("/api/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        full_name=payload.full_name or None,
        phone=payload.phone or None,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
        if payload.role == "seller" and payload.store_name and payload.store_city and payload.store_address:
            db.add(
                Store(
                    owner_user_id=user.id,
                    name=payload.store_name,
                    store_type=payload.store_type or "restaurant",
                    city=payload.store_city,
                    address=payload.store_address,
                    phone=payload.phone or None,
                    is_active=True,
                )
            )
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    return user


@app.post("/api/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is deactivated")
    return LoginResponse(access_token=create_access_token(user.id), user=user)


@app.get("/api/auth/me", response_model=UserResponse)
def current_user(user: User = Depends(get_current_user)):
    return user


@app.patch("/api/auth/me", response_model=UserResponse)
def update_current_user(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    for field_name, field_value in updates.items():
        setattr(user, field_name, field_value if field_value else None)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/change-password", response_model=PasswordChangeResponse)
def change_password(
    payload: PasswordChangeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=422, detail="New password must differ from current password")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return PasswordChangeResponse(changed=True)


@app.get("/", include_in_schema=False)
def demo_home():
    return RedirectResponse("/demo/")


STATIC_ROOT.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_ROOT), name="static")
app.mount("/demo", StaticFiles(directory=Path(__file__).with_name("demo"), html=True), name="demo")
