from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
from database import get_db
from schemas import LoginIn, SignupIn
from security import create_token, current_user, hash_password, verify_password
from serializers import user_full

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", status_code=201)
def signup(data: SignupIn, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = models.User(
        email=email, name=data.name.strip(), role=data.role, password_hash=hash_password(data.password)
    )
    db.add(user)
    db.commit()
    return {"token": create_token(user.id), "user": user_full(user)}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == data.email.strip().lower()).first()
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return {"token": create_token(user.id), "user": user_full(user)}


@router.get("/me")
def me(user: models.User = Depends(current_user)):
    return user_full(user)
