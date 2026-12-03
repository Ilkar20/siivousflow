from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from app.database import check_database
from app.routers.crud import router as crud_router
from app.routers.absences import router as absences_router
from app.routers.demo import router as demo_router

app = FastAPI(title="SiivousFlow API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "SiivousFlow API"}


@app.get("/api/health/db")
def database_health():
    try:
        if check_database():
            return {"status": "ok", "database": "connected"}
    except SQLAlchemyError:
        pass
    raise HTTPException(status_code=503, detail="Database unavailable")


app.include_router(demo_router)
app.include_router(crud_router)
app.include_router(absences_router)
