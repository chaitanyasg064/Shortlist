from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import models
from database import get_db
from schemas import EducationIn, ExperienceIn, ProfileIn
from security import current_user
from serializers import user_full, user_public
from social import connection_state

router = APIRouter(prefix="/users", tags=["profiles"])


# NOTE: the "/me" routes are declared before "/{user_id}" so they match first.
@router.put("/me")
def update_profile(data: ProfileIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if data.name:
        user.name = data.name.strip()
    user.headline = data.headline.strip()
    user.about = data.about.strip()
    user.location = data.location.strip()
    user.skills = data.skills
    db.add(user)
    db.commit()
    return user_full(user)


@router.post("/me/experience", status_code=201)
def add_experience(data: ExperienceIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(models.Experience(user_id=user.id, **data.model_dump()))
    db.commit()
    db.refresh(user)
    return user_full(user)


@router.delete("/me/experience/{item_id}")
def delete_experience(item_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(models.Experience, item_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Experience not found.")
    db.delete(item)
    db.commit()
    db.refresh(user)
    return user_full(user)


@router.post("/me/education", status_code=201)
def add_education(data: EducationIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(models.Education(user_id=user.id, **data.model_dump()))
    db.commit()
    db.refresh(user)
    return user_full(user)


@router.delete("/me/education/{item_id}")
def delete_education(item_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(models.Education, item_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Education not found.")
    db.delete(item)
    db.commit()
    db.refresh(user)
    return user_full(user)


@router.get("")
def search_people(
    q: str = Query("", max_length=100),
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Find people by name, headline, location or skill. Fine for a demo-sized network."""
    needle = q.strip().lower()
    people = db.query(models.User).filter(models.User.id != user.id).order_by(models.User.name).limit(500).all()
    results = []
    for p in people:
        haystack = " ".join([p.name, p.headline or "", p.location or "", *(p.skills or [])]).lower()
        if needle and needle not in haystack:
            continue
        results.append({**user_public(p), "connection": connection_state(db, user.id, p.id)})
        if len(results) >= 50:
            break
    return results


@router.get("/{user_id}")
def get_profile(user_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    target = db.get(models.User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {**user_full(target), "connection": connection_state(db, user.id, target.id)}
