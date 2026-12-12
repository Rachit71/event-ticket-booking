from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from ..db import transaction
from ..security import admin_user
from ..schemas import EventInput, ShowCancellationInput
from ..services.show_cancellation import cancel_show, send_pending
from .events import fields

router=APIRouter(prefix="/admin/events",dependencies=[Depends(admin_user)])

def event_values(body):
    if body.starts_at.utcoffset() is None:
        raise HTTPException(422,"Start time must specify a timezone.")
    when=body.starts_at.astimezone(timezone.utc)
    if when<=datetime.now(timezone.utc):
        raise HTTPException(422,"Start time must be in the future.")
    if not body.title.strip() or not body.city.strip():
        raise HTTPException(422,"Title and city are required.")
    return (body.title.strip(),body.city.strip(),body.description,when.replace(tzinfo=None),body.capacity,body.price_paise)

@router.get("")
def admin_events():
    with transaction() as db:
        db.execute(f"""SELECT {fields},e.archived,c.reason AS cancellation_reason,
                      (SELECT COUNT(*) FROM reserved_seats r WHERE r.event_id=e.id) AS reserved_count,
                      (SELECT COUNT(*) FROM cancellation_notices n WHERE n.event_id=e.id AND n.sent_at IS NULL) AS emails_pending
                      FROM events e LEFT JOIN event_cancellations c ON c.event_id=e.id ORDER BY e.starts_at DESC""")
        return db.fetchall()

@router.post("",status_code=201)
def create_event(body: EventInput):
    with transaction() as db:
        db.execute("""INSERT INTO events(title,city,description,starts_at,capacity,price_paise)
                      VALUES(%s,%s,%s,%s,%s,%s)""",event_values(body))
        return {"id":db.lastrowid}

@router.put("/{event_id}")
def edit_event(event_id:int,body:EventInput):
    with transaction() as db:
        db.execute("SELECT id FROM events WHERE id=%s AND archived=FALSE FOR UPDATE",(event_id,))
        if not db.fetchone():
            raise HTTPException(404,"Show not found.")
        db.execute("SELECT event_id FROM event_cancellations WHERE event_id=%s",(event_id,))
        if db.fetchone():
            raise HTTPException(409,"Cancelled shows cannot be edited.")
        db.execute("SELECT COALESCE(MAX(seat),0) AS highest FROM reserved_seats WHERE event_id=%s",(event_id,))
        if db.fetchone()["highest"]>body.capacity:
            raise HTTPException(409,"Capacity cannot remove reserved seats.")
        db.execute("""UPDATE events SET title=%s,city=%s,description=%s,starts_at=%s,
                      capacity=%s,price_paise=%s WHERE id=%s""",(*event_values(body),event_id))
    return {"id":event_id}

@router.post("/{event_id}/cancel")
def cancel_event(event_id:int,body:ShowCancellationInput):
    return cancel_show(event_id,body.reason)

@router.post("/{event_id}/retry-notices")
def retry_notices(event_id:int):
    return send_pending(event_id)

@router.delete("/{event_id}")
def archive_event(event_id:int):
    with transaction() as db:
        db.execute("SELECT id FROM events WHERE id=%s AND archived=FALSE FOR UPDATE",(event_id,))
        if not db.fetchone():
            raise HTTPException(404,"Show not found.")
        db.execute("SELECT seat FROM reserved_seats WHERE event_id=%s LIMIT 1",(event_id,))
        if db.fetchone():
            raise HTTPException(409,"Cancel active reservations before archiving.")
        db.execute("SELECT user_id FROM cancellation_notices WHERE event_id=%s AND sent_at IS NULL LIMIT 1",(event_id,))
        if db.fetchone():
            raise HTTPException(409,"Retry pending cancellation emails before deleting.")
        db.execute("UPDATE events SET archived=TRUE WHERE id=%s",(event_id,))
    return {"archived":True}
