from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

import models
from database import get_db
from security import current_user
from serializers import user_public
from social import connection_state, find_connection

router = APIRouter(prefix="/connections", tags=["connections"])


@router.get("")
def my_connections(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(models.Connection)
        .filter(
            models.Connection.status == "accepted",
            or_(models.Connection.requester_id == user.id, models.Connection.addressee_id == user.id),
        )
        .order_by(models.Connection.id.desc())
        .all()
    )
    out = []
    for c in rows:
        other = c.addressee if c.requester_id == user.id else c.requester
        out.append({"connection_id": c.id, **user_public(other)})
    return out


@router.get("/requests")
def my_requests(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    pending = db.query(models.Connection).filter(models.Connection.status == "pending")
    incoming = pending.filter(models.Connection.addressee_id == user.id).order_by(models.Connection.id.desc()).all()
    outgoing = pending.filter(models.Connection.requester_id == user.id).order_by(models.Connection.id.desc()).all()
    return {
        "incoming": [{"id": c.id, "user": user_public(c.requester)} for c in incoming],
        "outgoing": [{"id": c.id, "user": user_public(c.addressee)} for c in outgoing],
    }


@router.post("/requests/{connection_id}/accept")
def accept_request(connection_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    conn = db.get(models.Connection, connection_id)
    if conn is None or conn.addressee_id != user.id or conn.status != "pending":
        raise HTTPException(status_code=404, detail="Request not found.")
    conn.status = "accepted"
    db.commit()
    return {"status": "accepted", "connection_id": conn.id}


@router.post("/requests/{connection_id}/decline")
def decline_request(connection_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    conn = db.get(models.Connection, connection_id)
    if conn is None or conn.addressee_id != user.id or conn.status != "pending":
        raise HTTPException(status_code=404, detail="Request not found.")
    db.delete(conn)  # a declined request is simply removed
    db.commit()
    return {"status": "declined"}


@router.post("/{user_id}", status_code=201)
def send_request(user_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    if user_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot connect with yourself.")
    if db.get(models.User, user_id) is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    existing = find_connection(db, user.id, user_id)
    if existing is not None:
        if existing.status == "accepted":
            raise HTTPException(status_code=409, detail="You are already connected.")
        if existing.requester_id == user.id:
            raise HTTPException(status_code=409, detail="Request already sent.")
        # They already asked to connect with you, so sending one back accepts theirs.
        existing.status = "accepted"
        db.commit()
        return {"status": "accepted", "connection_id": existing.id}

    conn = models.Connection(requester_id=user.id, addressee_id=user_id)
    db.add(conn)
    db.commit()
    return {"status": "pending", "connection_id": conn.id}


@router.delete("/{user_id}")
def remove_connection(user_id: int, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    """Remove a connection, or withdraw a request you sent."""
    conn = find_connection(db, user.id, user_id)
    if conn is None:
        raise HTTPException(status_code=404, detail="No connection with this person.")
    db.delete(conn)
    db.commit()
    return connection_state(db, user.id, user_id)
