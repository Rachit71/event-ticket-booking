import json
from fastapi import HTTPException
from ..db import transaction

def reserve(user_id, event_id, seats):
    with transaction() as db:
        db.execute("""SELECT capacity,price_paise,archived,starts_at>UTC_TIMESTAMP() AS open
                      FROM events WHERE id=%s FOR UPDATE""", (event_id,))
        event = db.fetchone()
        if not event or event["archived"] or not event["open"]:
            raise HTTPException(404, "Show is not open for bookings.")
        db.execute("SELECT event_id FROM event_cancellations WHERE event_id=%s",(event_id,))
        if db.fetchone():
            raise HTTPException(409, "This show has been cancelled.")
        if max(seats)>event["capacity"]:
            raise HTTPException(422, "A seat is outside the seat map.")
        marks = ",".join(["%s"]*len(seats))
        db.execute(f"SELECT seat FROM reserved_seats WHERE event_id=%s AND seat IN ({marks})",
                   (event_id,*seats))
        if db.fetchall():
            raise HTTPException(409, "A selected seat was just taken. Refresh the seat map.")
        total = len(seats)*event["price_paise"]
        db.execute("""INSERT INTO bookings(event_id,user_id,seats_json,total_paise)
                      VALUES(%s,%s,%s,%s)""", (event_id,user_id,json.dumps(seats),total))
        booking_id=db.lastrowid
        db.executemany("INSERT INTO reserved_seats(event_id,seat,booking_id) VALUES(%s,%s,%s)",
                       [(event_id,seat,booking_id) for seat in seats])
    return {"id":booking_id,"event_id":event_id,"seats":seats,"total_paise":total}

def cancel(user_id, booking_id):
    with transaction() as db:
        db.execute("SELECT event_id FROM bookings WHERE id=%s AND user_id=%s",(booking_id,user_id))
        row=db.fetchone()
        if not row:
            raise HTTPException(404, "Booking not found.")
        db.execute("SELECT starts_at>UTC_TIMESTAMP() AS open FROM events WHERE id=%s FOR UPDATE",(row["event_id"],))
        if not db.fetchone()["open"]:
            raise HTTPException(409, "Show already started.")
        db.execute("UPDATE bookings SET canceled=TRUE WHERE id=%s AND user_id=%s AND canceled=FALSE",
                   (booking_id,user_id))
        if not db.rowcount:
            raise HTTPException(409, "Booking is already cancelled.")
        db.execute("DELETE FROM reserved_seats WHERE booking_id=%s",(booking_id,))
