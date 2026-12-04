"""Connection-state helpers shared by several routers."""
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

import models


def find_connection(db: Session, a: int, b: int) -> models.Connection | None:
    """The connection row between two users, whichever way it was requested."""
    return (
        db.query(models.Connection)
        .filter(
            or_(
                and_(models.Connection.requester_id == a, models.Connection.addressee_id == b),
                and_(models.Connection.requester_id == b, models.Connection.addressee_id == a),
            )
        )
        .first()
    )


def connection_state(db: Session, me: int, other: int) -> dict:
    """How `me` relates to `other`: none, connected, pending_sent or pending_received."""
    if me == other:
        return {"state": "self", "connection_id": None}
    conn = find_connection(db, me, other)
    if conn is None:
        return {"state": "none", "connection_id": None}
    if conn.status == "accepted":
        return {"state": "connected", "connection_id": conn.id}
    state = "pending_sent" if conn.requester_id == me else "pending_received"
    return {"state": state, "connection_id": conn.id}
