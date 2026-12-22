import time
from typing import Optional, List, Dict, Tuple, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.models import Product
from app.schemas.schemas import ProductResponse, ProductListResponse

router = APIRouter(prefix="/api/products", tags=["Products"])

CACHE_TTL_SECONDS = 60
_products_cache: Dict[Tuple[Any, ...], Tuple[float, Any]] = {}


def invalidate_products_cache() -> None:
    """Clear cached product responses after catalog or stock mutations."""
    _products_cache.clear()


def _get_cached(key: Tuple[Any, ...]):
    entry = _products_cache.get(key)
    if entry and (time.monotonic() - entry[0]) < CACHE_TTL_SECONDS:
        return entry[1]
    if entry:
        _products_cache.pop(key, None)
    return None


def _set_cached(key: Tuple[Any, ...], value: Any) -> Any:
    _products_cache[key] = (time.monotonic(), value)
    return value


def _serialize_list(items: List[Product]) -> List[dict]:
    return [ProductListResponse.model_validate(p).model_dump(mode="json") for p in items]


def _set_cache_headers(response: Response) -> None:
    response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"


@router.get("", response_model=List[ProductListResponse])
def get_products(
    response: Response,
    db: Session = Depends(get_db),
    category: Optional[str] = None,
    search: Optional[str] = None,
    featured: Optional[bool] = None,
    is_new: Optional[bool] = None,
    limit: int = Query(50, le=100),
    offset: int = 0,
):
    _set_cache_headers(response)
    cache_key = ("list", (category or "").lower(), (search or "").lower(), featured, is_new, limit, offset)
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    query = db.query(Product)

    if category:
        query = query.filter(Product.category.ilike(f"%{category}%"))
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    if featured is not None:
        query = query.filter(Product.is_featured == featured)
    if is_new is not None:
        query = query.filter(Product.is_new == is_new)

    data = _serialize_list(query.offset(offset).limit(limit).all())
    return _set_cached(cache_key, data)


@router.get("/search")
def search_products(response: Response, q: str = Query(..., min_length=2), db: Session = Depends(get_db)):
    _set_cache_headers(response)
    cache_key = ("search", q.lower())
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    products = db.query(Product.name).filter(Product.name.ilike(f"%{q}%")).limit(10).all()
    data = {"query": q, "products": [p[0] for p in products]}
    return _set_cached(cache_key, data)


@router.get("/featured", response_model=List[ProductListResponse])
def get_featured_products(response: Response, db: Session = Depends(get_db)):
    _set_cache_headers(response)
    cache_key = ("featured",)
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    data = _serialize_list(db.query(Product).filter(Product.is_featured == True).limit(10).all())
    return _set_cached(cache_key, data)


@router.get("/new", response_model=List[ProductListResponse])
def get_new_products(response: Response, db: Session = Depends(get_db)):
    _set_cache_headers(response)
    cache_key = ("new",)
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    data = _serialize_list(db.query(Product).filter(Product.is_new == True).limit(10).all())
    return _set_cached(cache_key, data)


@router.get("/recommendations", response_model=List[ProductListResponse])
def get_recommendations(
    response: Response,
    product_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    _set_cache_headers(response)
    cache_key = ("recommendations", product_id)
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    if product_id:
        product = db.query(Product).filter(Product.id == product_id).first()
        if product:
            data = _serialize_list(
                db.query(Product)
                .filter(Product.category == product.category, Product.id != product_id)
                .limit(6)
                .all()
            )
            return _set_cached(cache_key, data)

    data = _serialize_list(db.query(Product).filter(Product.is_featured == True).limit(10).all())
    return _set_cached(cache_key, data)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(response: Response, product_id: int, db: Session = Depends(get_db)):
    _set_cache_headers(response)
    cache_key = ("detail", product_id)
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    data = ProductResponse.model_validate(product).model_dump(mode="json")
    return _set_cached(cache_key, data)
