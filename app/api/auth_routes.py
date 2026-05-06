"""Authentication and user registration (admin creates accounts)."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user, require_roles
from app.auth.security import create_access_token, get_password_hash, verify_password
from app.models.database import get_db
from app.models.db_models import User
from app.models.schemas import Token, UserCreate, UserOut
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=Token)
def login_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def read_me(current: User = Depends(get_current_user)):
    return UserOut(
        id=current.id,
        username=current.username,
        email=current.email,
        role=current.role,
    )


@router.post("/users", response_model=UserOut)
def create_user(
    body: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail="Username already registered")
    if body.role not in ("public", "officer", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role")
    user = User(
        username=body.username,
        email=body.email,
        hashed_password=get_password_hash(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit_event(
        db,
        "user_created",
        {"username": user.username, "role": user.role, "by": admin.username},
        user_id=admin.id,
        tender_id=None,
    )
    return UserOut(
        id=user.id, username=user.username, email=user.email, role=user.role
    )
