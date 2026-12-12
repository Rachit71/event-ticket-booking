import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mysql.connector import Error
from .db import transaction
from .security import SESSION_COOKIE
from .routes import auth,events,bookings,admin

app=FastAPI(title="Ticket Desk")
frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").rstrip("/")
app.add_middleware(CORSMiddleware,
    allow_origins=[frontend_origin], allow_credentials=True,
    allow_methods=["GET","POST","PUT","DELETE"],allow_headers=["Content-Type","X-Ticket-Desk"])

@app.middleware("http")
async def protect_cookie_writes(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.method not in ("GET","HEAD","OPTIONS"):
        origin = request.headers.get("origin")
        direct_origin = f"{request.url.scheme}://{request.url.netloc}"
        if origin and origin not in (frontend_origin,direct_origin):
            return JSONResponse(status_code=403,content={"detail":"Request origin not allowed."})
        if request.cookies.get(SESSION_COOKIE) and request.headers.get("x-ticket-desk") != "1":
            return JSONResponse(status_code=403,content={"detail":"Missing request protection header."})
    return await call_next(request)

for router in (auth.router,events.router,bookings.router,admin.router):
    app.include_router(router,prefix="/api")

@app.exception_handler(Error)
def sql_unavailable(_request:Request,_exc:Error):
    return JSONResponse(status_code=503,content={"detail":"Database request failed. Check MySQL setup."})

@app.exception_handler(RuntimeError)
def config_unavailable(_request:Request,_exc:RuntimeError):
    return JSONResponse(status_code=503,content={"detail":"Backend configuration incomplete. Check the local .env file."})

@app.get("/api/health")
def health():
    with transaction() as db:
        db.execute("SELECT 1 AS ready")
        db.fetchone()
    return {"ok":True,"database":"mysql"}
