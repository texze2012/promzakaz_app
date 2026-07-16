from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, clients, materials, orders, reports, stages, users

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ИС ПромЗаказ",
    description="API для учета и контроля производственных заказов ООО ПромМебель",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(clients.router)
app.include_router(materials.router)
app.include_router(orders.router)
app.include_router(stages.router)
app.include_router(reports.router)
app.include_router(users.router)


@app.get("/")
def root():
    return {
        "name": "PromZakaz",
        "description": "Учебная ИС для автоматизации производственных заказов",
        "version": app.version,
        "docs": "/docs",
    }
