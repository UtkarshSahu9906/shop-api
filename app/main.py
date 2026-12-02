from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, orders, products


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Shop API", version="0.1.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)


@app.get("/", tags=["meta"])
def root():
    return {"message": "Welcome to the Shop API. See /docs"}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
