from datetime import datetime,timedelta,timezone
from getpass import getpass
from .db import transaction
from .security import password_hash
from .schemas import Credentials

def main():
    body=Credentials(email=input("Admin email: "),password=getpass("Admin password (8+ characters): "))
    with transaction() as db:
        db.execute("INSERT INTO users(email,password_hash,role) VALUES(%s,%s,'admin')",
                   (body.email,password_hash(body.password)))
        db.execute("SELECT id FROM events LIMIT 1")
        if not db.fetchone():
            now=datetime.now(timezone.utc).replace(tzinfo=None)
            db.executemany("""INSERT INTO events(title,city,description,starts_at,capacity,price_paise)
                              VALUES(%s,%s,%s,%s,%s,%s)""",[
                ("Indie Music Night","Chandigarh","Independent music, live on stage.",now+timedelta(days=7),30,49900),
                ("Stand-up Comedy","Mohali","An evening of stand-up.",now+timedelta(days=10),24,29900)])
    print("Admin saved. Sign in through email OTP.")

if __name__=="__main__":
    main()
