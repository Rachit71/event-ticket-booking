import json
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from ..db import transaction
from ..schemas import BookingInput
from ..security import current_user
from ..services.booking import reserve,cancel

router=APIRouter(prefix="/bookings")

@router.post("",status_code=201)
def book(body: BookingInput,user=Depends(current_user)):
    return reserve(user["id"],body.event_id,body.seats)

@router.get("")
@router.get("/history")
def history(visibility: Literal["visible","hidden"]="visible",user=Depends(current_user)):
    with transaction() as db:
        db.execute("""SELECT b.id,b.event_id,b.seats_json,b.total_paise,b.canceled,e.title,e.city,e.archived,c.reason AS cancellation_reason,
                      CONCAT(DATE_FORMAT(e.starts_at,'%Y-%m-%dT%H:%i:%S'),'Z') AS starts_at,
                      e.starts_at>UTC_TIMESTAMP() AS upcoming,
                      (b.canceled=FALSE AND e.starts_at>UTC_TIMESTAMP()) AS can_cancel
                      FROM bookings b JOIN events e ON e.id=b.event_id
                      LEFT JOIN event_cancellations c ON c.event_id=e.id
                      WHERE b.user_id=%s AND b.hidden=%s ORDER BY b.id DESC""",(user["id"],visibility=="hidden"))
        rows=db.fetchall()
    for row in rows:
        row["seats"]=json.loads(row.pop("seats_json"))
    return rows

@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: int,user=Depends(current_user)):
    cancel(user["id"],booking_id)
    return {"cancelled":True}

@router.post("/{booking_id}/hide")
def hide_booking(booking_id: int,user=Depends(current_user)):
    with transaction() as db:
        db.execute("UPDATE bookings SET hidden=TRUE WHERE id=%s AND user_id=%s AND hidden=FALSE",
                   (booking_id,user["id"]))
        if not db.rowcount:
            raise HTTPException(404,"Booking not found.")
    return {"hidden":True}


@router.post("/{booking_id}/restore")
def restore_booking(booking_id: int,user=Depends(current_user)):
    with transaction() as db:
        db.execute("UPDATE bookings SET hidden=FALSE WHERE id=%s AND user_id=%s AND hidden=TRUE",
                   (booking_id,user["id"]))
        if not db.rowcount:
            raise HTTPException(404,"Hidden booking not found.")
    return {"restored":True}
