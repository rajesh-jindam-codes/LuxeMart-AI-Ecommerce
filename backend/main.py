import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.db.seed_db import seed_sample_products
from app.routers import auth, products, cart, wishlist, orders, admin, addresses, coupons, payments, ai

Base.metadata.create_all(bind=engine)
seed_sample_products()

app = FastAPI(
    title="LuxeMart API",
    description="AI-Powered E-Commerce Platform API",
    version="1.0.0",
)

app.add_middleware(GZipMiddleware, minimum_size=500)

allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]
if settings.FRONTEND_URL and settings.FRONTEND_URL not in allowed_origins:
    allowed_origins.append(settings.FRONTEND_URL.rstrip("/"))
if settings.ALLOWED_ORIGINS:
    for origin in settings.ALLOWED_ORIGINS.split(","):
        cleaned = origin.strip().rstrip("/")
        if cleaned and cleaned not in allowed_origins:
            allowed_origins.append(cleaned)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.(vercel\.app|netlify\.app|railway\.app|onrender\.com)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(wishlist.router)
app.include_router(orders.router)
app.include_router(addresses.router)
app.include_router(coupons.router)
app.include_router(payments.router)
app.include_router(admin.router)
app.include_router(ai.router)


@app.get("/")
def root():
    return {"status": "online", "service": "LuxeMart API", "docs": "/docs"}


@app.get("/api/health")
def health_check():
    from app.core.email_service import get_email_status
    return {"status": "healthy", "service": "LuxeMart API", "email": get_email_status()}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)