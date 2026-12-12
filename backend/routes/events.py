from fastapi import APIRouter, HTTPException, Query
from ..db import transaction

router=APIRouter(prefix="/events")
fields="e.id,e.title,e.city,e.description,CONCAT(DATE_FORMAT(e.starts_at,'%Y-%m-%dT%H:%i:%S'),'Z') AS starts_at,e.capacity,e.price_paise"

@router.get("")
def list_events(q: str=Query("",max_length=100),city: str=Query("",max_length=80)):
    term="%"+q.strip()+"%"
    with transaction() as db:
        db.execute(f"""SELECT {fields},
                   e.capacity-(SELECT COUNT(*) FROM reserved_seats r WHERE r.event_id=e.id) AS remaining
                   FROM events e WHERE e.archived=FALSE AND e.starts_at>UTC_TIMESTAMP()
                   AND NOT EXISTS (SELECT 1 FROM event_cancellations c WHERE c.event_id=e.id)
                   AND (e.title LIKE %s OR e.city LIKE %s) AND (%s='' OR e.city=%s)
                   ORDER BY e.starts_at LIMIT 100""",(term,term,city,city))
        return db.fetchall()

@router.get("/{event_id}")
def event_details(event_id: int):
    with transaction() as db:
        db.execute(f"SELECT {fields} FROM events e WHERE e.id=%s AND e.archived=FALSE AND NOT EXISTS (SELECT 1 FROM event_cancellations c WHERE c.event_id=e.id)",(event_id,))
        event=db.fetchone()
        if not event:
            raise HTTPException(404,"Show not found.")
        db.execute("SELECT seat FROM reserved_seats WHERE event_id=%s ORDER BY seat",(event_id,))
        event["reserved"]=[r["seat"] for r in db.fetchall()]
        return event
