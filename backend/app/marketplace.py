from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager, selectinload

from .catalog_i18n import (
    CATEGORY_ORDER,
    category_icon,
    localize_category_name,
    localize_city,
    localize_product_description,
    localize_product_name,
    localize_store_name,
    product_search_corpus,
)
from .database import get_db
from .dependencies import require_seller
from .models import Category, InventoryBatch, OrderItem, PriceHistory, Product, Store, User


router = APIRouter(prefix="/api")

StoreType = Literal["restaurant", "cafe", "bakery", "supermarket", "grocery", "pastry"]
UnitType = Literal["piece", "kg", "portion"]


def _validate_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned.startswith(("/static/", "https://", "http://")):
        return cleaned
    raise ValueError("image_url must start with /static/, https://, or http://")


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    icon: str = "🍽️"
    active_count: int = 0


class StoreCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=160)
    store_type: StoreType = "restaurant"
    address: str = Field(min_length=1, max_length=500)
    city: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    phone: str | None = Field(default=None, max_length=32)
    working_hours: str | None = Field(default=None, max_length=120)


class StoreUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=160)
    store_type: StoreType | None = None
    address: str | None = Field(default=None, min_length=1, max_length=500)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    phone: str | None = Field(default=None, max_length=32)
    working_hours: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


class StoreSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    store_type: StoreType = "grocery"
    address: str
    city: str
    phone: str | None = None
    working_hours: str | None = None


class StoreResponse(StoreSummary):
    id: UUID
    description: str | None
    is_active: bool


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=180)
    unit: UnitType = "portion"
    description: str | None = Field(default=None, max_length=2000)
    image_url: str | None = Field(default=None, max_length=1000)
    category_slug: str | None = Field(default=None, max_length=140)
    category_id: UUID | None = None

    @field_validator("image_url")
    @classmethod
    def check_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)


class ProductSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    unit: UnitType
    description: str | None
    image_url: str | None = None
    category_slug: str | None = None
    category_name: str | None = None


class BatchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: ProductCreate
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    regular_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    discount_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    expires_at: AwareDatetime

    @field_validator("expires_at")
    @classmethod
    def expiry_must_be_in_future(cls, value: datetime) -> datetime:
        if value <= datetime.now(timezone.utc):
            raise ValueError("expires_at must be in the future")
        return value

    @model_validator(mode="after")
    def discount_cannot_exceed_regular_price(self) -> "BatchCreate":
        if self.discount_price > self.regular_price:
            raise ValueError("discount_price must not exceed regular_price")
        return self


class BatchResponse(BaseModel):
    batch_id: UUID
    store_id: UUID
    product_id: UUID
    product: ProductSummary
    store: StoreSummary
    quantity_available: Decimal
    regular_price: Decimal
    discount_price: Decimal
    currency: Literal["KZT"]
    expires_at: datetime


class SellerBatchResponse(BaseModel):
    batch_id: UUID
    product_id: UUID
    product: ProductSummary
    quantity_total: Decimal
    quantity_available: Decimal
    regular_price: Decimal
    discount_price: Decimal
    currency: Literal["KZT"]
    expires_at: datetime
    status: Literal["active", "paused", "sold_out", "expired"]
    created_at: datetime
    updated_at: datetime


class SellerBatchUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    status: Literal["active", "paused"] | None = None
    regular_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    discount_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    quantity_available: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3)
    expires_at: AwareDatetime | None = None
    name: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=2000)
    unit: UnitType | None = None
    image_url: str | None = Field(default=None, max_length=1000)
    category_slug: str | None = Field(default=None, max_length=140)

    @field_validator("image_url")
    @classmethod
    def check_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @model_validator(mode="after")
    def require_a_change(self) -> "SellerBatchUpdate":
        fields = (
            self.status,
            self.regular_price,
            self.discount_price,
            self.quantity_available,
            self.expires_at,
            self.name,
            self.description,
            self.unit,
            self.image_url,
            self.category_slug,
        )
        if all(f is None for f in fields):
            raise ValueError("Provide at least one field to update")
        return self


class BatchDeleteResponse(BaseModel):
    batch_id: UUID
    deleted: bool
    archived: bool


def serialize_product_summary(product: Product, *, lang: str | None = None) -> ProductSummary:
    cat = product.category
    slug = cat.slug if cat else None
    cat_name = localize_category_name(slug, cat.name if cat else None, lang) if cat else None
    return ProductSummary(
        name=localize_product_name(product.name, lang),
        unit=product.unit,
        description=localize_product_description(product.name, product.description, lang),
        image_url=product.image_url,
        category_slug=slug,
        category_name=cat_name,
    )


def serialize_batch_response(batch: InventoryBatch, *, lang: str | None = None) -> BatchResponse:
    store_data = StoreSummary.model_validate(batch.store)
    if lang:
        store_data = store_data.model_copy(
            update={
                "name": localize_store_name(store_data.name, lang),
                "city": localize_city(store_data.city, lang),
            }
        )
    return BatchResponse(
        batch_id=batch.id,
        store_id=batch.store_id,
        product_id=batch.product_id,
        product=serialize_product_summary(batch.product, lang=lang),
        store=store_data,
        quantity_available=batch.quantity_available,
        regular_price=batch.regular_price,
        discount_price=batch.discount_price,
        currency=batch.currency,
        expires_at=batch.expires_at,
    )


def serialize_seller_batch_response(batch: InventoryBatch) -> SellerBatchResponse:
    return SellerBatchResponse(
        batch_id=batch.id,
        product_id=batch.product_id,
        product=serialize_product_summary(batch.product),
        quantity_total=batch.quantity_total,
        quantity_available=batch.quantity_available,
        regular_price=batch.regular_price,
        discount_price=batch.discount_price,
        currency=batch.currency,
        expires_at=batch.expires_at,
        status=batch.status,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
    )


def _resolve_category(db: Session, category_id: UUID | None, category_slug: str | None) -> Category | None:
    if category_id is not None:
        cat = db.get(Category, category_id)
        if cat is None or not cat.is_active:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Unknown category_id")
        return cat
    if category_slug:
        cat = db.scalar(select(Category).where(Category.slug == category_slug.strip().lower(), Category.is_active.is_(True)))
        if cat is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Unknown category_slug")
        return cat
    return None


@router.get("/categories", response_model=list[CategoryResponse], tags=["catalog"])
def list_categories(
    db: Session = Depends(get_db),
    lang: Literal["kk", "ru", "en"] | None = Query(default=None, description="Response language"),
):
    cats = db.scalars(select(Category).where(Category.is_active.is_(True))).all()
    counts_rows = db.execute(
        select(Product.category_id, func.count(InventoryBatch.id))
        .join(InventoryBatch, InventoryBatch.product_id == Product.id)
        .join(Store, InventoryBatch.store_id == Store.id)
        .where(
            InventoryBatch.status == "active",
            InventoryBatch.quantity_available > 0,
            InventoryBatch.expires_at > func.now(),
            Product.is_active.is_(True),
            Store.is_active.is_(True),
            Product.category_id.is_not(None),
        )
        .group_by(Product.category_id)
    ).all()
    count_by_cat = {cat_id: int(cnt) for cat_id, cnt in counts_rows}

    order_idx = {slug: idx for idx, slug in enumerate(CATEGORY_ORDER)}
    cats_sorted = sorted(cats, key=lambda c: (order_idx.get(c.slug, 999), c.name))
    return [
        CategoryResponse(
            id=c.id,
            name=localize_category_name(c.slug, c.name, lang) or c.name,
            slug=c.slug,
            icon=category_icon(c.slug),
            active_count=count_by_cat.get(c.id, 0),
        )
        for c in cats_sorted
    ]


@router.get("/seller/store", response_model=StoreResponse, tags=["seller"])
def get_store(seller: User = Depends(require_seller), db: Session = Depends(get_db)):
    store = db.scalar(select(Store).where(Store.owner_user_id == seller.id))
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seller has no store")
    return store


@router.post("/seller/store", response_model=StoreResponse, status_code=201, tags=["seller"])
def create_store(
    payload: StoreCreate,
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
):
    store = Store(owner_user_id=seller.id, **payload.model_dump())
    db.add(store)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "uq_stores_owner_user_id":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Seller already has a store") from exc
        raise
    db.refresh(store)
    return store


@router.patch("/seller/store", response_model=StoreResponse, tags=["seller"])
def update_store(
    payload: StoreUpdate,
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
):
    store = db.scalar(select(Store).where(Store.owner_user_id == seller.id))
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seller has no store")
    updates = payload.model_dump(exclude_unset=True)
    for field_name, field_value in updates.items():
        setattr(store, field_name, field_value)
    db.commit()
    db.refresh(store)
    return store


@router.post("/seller/batches", response_model=BatchResponse, status_code=201, tags=["seller"])
def publish_batch(
    payload: BatchCreate,
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
):
    store = db.scalar(select(Store).where(Store.owner_user_id == seller.id))
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Create a store before publishing batches")

    category = _resolve_category(db, payload.product.category_id, payload.product.category_slug)
    product = Product(
        name=payload.product.name,
        unit=payload.product.unit,
        description=payload.product.description,
        image_url=payload.product.image_url,
        category_id=category.id if category else None,
    )
    db.add(product)
    db.flush()

    batch = InventoryBatch(
        store_id=store.id,
        product_id=product.id,
        quantity_total=payload.quantity,
        quantity_available=payload.quantity,
        regular_price=payload.regular_price,
        discount_price=payload.discount_price,
        currency="KZT",
        expires_at=payload.expires_at,
        status="active",
    )
    db.add(batch)
    db.commit()
    loaded = db.scalar(
        select(InventoryBatch)
        .options(
            selectinload(InventoryBatch.product).selectinload(Product.category),
            selectinload(InventoryBatch.store),
        )
        .where(InventoryBatch.id == batch.id)
    )
    return serialize_batch_response(loaded)


@router.get("/seller/batches", response_model=list[SellerBatchResponse], tags=["seller"])
def list_seller_batches(
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    store = db.scalar(select(Store).where(Store.owner_user_id == seller.id))
    if store is None:
        return []

    batches = db.scalars(
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .options(selectinload(InventoryBatch.product).selectinload(Product.category))
        .where(InventoryBatch.store_id == store.id, Product.is_active.is_(True))
        .order_by(InventoryBatch.created_at.desc(), InventoryBatch.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [serialize_seller_batch_response(batch) for batch in batches]


@router.patch("/seller/batches/{batch_id}", response_model=SellerBatchResponse, tags=["seller"])
def update_seller_batch(
    batch_id: UUID,
    payload: SellerBatchUpdate,
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
):
    batch = db.scalar(
        select(InventoryBatch)
        .join(InventoryBatch.store)
        .options(selectinload(InventoryBatch.product).selectinload(Product.category))
        .where(InventoryBatch.id == batch_id, Store.owner_user_id == seller.id)
        .with_for_update(of=InventoryBatch)
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found")

    now = datetime.now(timezone.utc)
    if payload.expires_at is not None:
        if payload.expires_at <= now:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="expires_at must be in the future",
            )
        batch.expires_at = payload.expires_at

    if payload.regular_price is not None:
        batch.regular_price = payload.regular_price

    if payload.discount_price is not None:
        if payload.discount_price > batch.regular_price:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="discount_price must not exceed regular_price",
            )
        if payload.discount_price != batch.discount_price:
            db.add(
                PriceHistory(
                    batch_id=batch.id,
                    old_discount_price=batch.discount_price,
                    new_discount_price=payload.discount_price,
                    changed_by_user_id=seller.id,
                )
            )
            batch.discount_price = payload.discount_price
    elif batch.discount_price > batch.regular_price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="regular_price cannot be lower than current discount_price",
        )

    if payload.quantity_available is not None:
        if payload.quantity_available > batch.quantity_total:
            batch.quantity_total = payload.quantity_available
        batch.quantity_available = payload.quantity_available
        if batch.quantity_available == 0 and batch.status == "active":
            batch.status = "sold_out"
        elif batch.quantity_available > 0 and batch.status == "sold_out" and batch.expires_at > now:
            batch.status = "active"

    if payload.status is not None:
        if payload.status == "paused":
            if batch.status != "active":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Only active batches can be paused",
                )
            batch.status = "paused"
        elif payload.status == "active":
            if batch.status != "paused":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Only paused batches can be resumed",
                )
            if batch.quantity_available <= 0 or batch.expires_at <= now:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Sold-out or expired batches cannot be resumed",
                )
            batch.status = "active"

    if payload.name is not None:
        batch.product.name = payload.name
    if payload.description is not None:
        batch.product.description = payload.description
    if payload.unit is not None:
        batch.product.unit = payload.unit
    if payload.image_url is not None:
        batch.product.image_url = payload.image_url
    if payload.category_slug is not None:
        cat = _resolve_category(db, None, payload.category_slug)
        batch.product.category_id = cat.id if cat else None

    db.commit()
    loaded = db.scalar(
        select(InventoryBatch)
        .options(selectinload(InventoryBatch.product).selectinload(Product.category))
        .where(InventoryBatch.id == batch.id)
    )
    return serialize_seller_batch_response(loaded)


@router.delete("/seller/batches/{batch_id}", response_model=BatchDeleteResponse, tags=["seller"])
def delete_seller_batch(
    batch_id: UUID,
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
):
    batch = db.scalar(
        select(InventoryBatch)
        .join(InventoryBatch.store)
        .options(selectinload(InventoryBatch.product))
        .where(InventoryBatch.id == batch_id, Store.owner_user_id == seller.id)
        .with_for_update(of=InventoryBatch)
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found")

    has_orders = db.scalar(select(OrderItem.id).where(OrderItem.batch_id == batch.id).limit(1)) is not None
    has_history = db.scalar(select(PriceHistory.id).where(PriceHistory.batch_id == batch.id).limit(1)) is not None

    if has_orders or has_history:
        batch.status = "paused"
        batch.product.is_active = False
        db.commit()
        return BatchDeleteResponse(batch_id=batch_id, deleted=False, archived=True)

    product = batch.product
    db.delete(batch)
    db.flush()
    db.delete(product)
    db.commit()
    return BatchDeleteResponse(batch_id=batch_id, deleted=True, archived=False)


@router.get("/catalog", response_model=list[BatchResponse], tags=["catalog"])
def list_catalog(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, max_length=180, description="Search by product or store name"),
    city: str | None = Query(default=None, max_length=120, description="Filter by store city"),
    store_type: StoreType | None = Query(default=None, description="Filter by venue type"),
    category: str | None = Query(default=None, max_length=140, description="Filter by category slug"),
    unit: UnitType | None = Query(default=None, description="Filter by unit"),
    max_price: Decimal | None = Query(default=None, ge=0, description="Maximum discount price in KZT"),
    min_discount: int | None = Query(default=None, ge=0, le=100, description="Minimum discount percentage"),
    sort: Literal["expires_asc", "price_asc", "price_desc", "discount_desc"] = Query(
        default="expires_asc",
        description="Sort order",
    ),
    lang: Literal["kk", "ru", "en"] | None = Query(default=None, description="Response language"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = (
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .outerjoin(Product.category)
        .options(
            contains_eager(InventoryBatch.product).contains_eager(Product.category),
            contains_eager(InventoryBatch.store),
        )
        .where(
            InventoryBatch.status == "active",
            InventoryBatch.quantity_available > 0,
            InventoryBatch.expires_at > func.now(),
            Product.is_active.is_(True),
            Store.is_active.is_(True),
        )
    )
    search = q.strip() if q else ""
    city_filter = city.strip() if city else ""
    if city_filter:
        # Match both Cyrillic and English city aliases (e.g. Almaty <-> Алматы)
        cf_lower = city_filter.lower()
        city_aliases = {
            "almaty": "Алматы",
            "алматы": "Алматы",
            "astana": "Астана",
            "астана": "Астана",
            "shymkent": "Шымкент",
            "шымкент": "Шымкент",
        }
        canonical_city = city_aliases.get(cf_lower)
        if canonical_city:
            query = query.where(
                Store.city.icontains(city_filter, autoescape=True)
                | Store.city.icontains(canonical_city, autoescape=True)
            )
        else:
            query = query.where(Store.city.icontains(city_filter, autoescape=True))
    if store_type is not None:
        query = query.where(Store.store_type == store_type)
    if category:
        query = query.where(Category.slug == category.strip().lower())
    if unit is not None:
        query = query.where(Product.unit == unit)
    if max_price is not None:
        query = query.where(InventoryBatch.discount_price <= max_price)
    if min_discount is not None and min_discount > 0:
        query = query.where(
            InventoryBatch.regular_price > 0,
            (InventoryBatch.regular_price - InventoryBatch.discount_price) * 100
            >= min_discount * InventoryBatch.regular_price,
        )

    if sort == "price_asc":
        order_by = (InventoryBatch.discount_price.asc(), InventoryBatch.expires_at.asc(), InventoryBatch.id.asc())
    elif sort == "price_desc":
        order_by = (InventoryBatch.discount_price.desc(), InventoryBatch.expires_at.asc(), InventoryBatch.id.asc())
    elif sort == "discount_desc":
        discount_ratio = case(
            (
                InventoryBatch.regular_price > 0,
                (InventoryBatch.regular_price - InventoryBatch.discount_price) / InventoryBatch.regular_price,
            ),
            else_=0,
        )
        order_by = (discount_ratio.desc(), InventoryBatch.expires_at.asc(), InventoryBatch.id.asc())
    else:
        order_by = (InventoryBatch.expires_at.asc(), InventoryBatch.id.asc())

    if search:
        # Multilingual search across KK/RU/EN titles, descriptions, stores, and categories
        all_candidates = db.scalars(query.order_by(*order_by)).unique().all()
        needle = search.lower()
        matched = [
            b
            for b in all_candidates
            if needle
            in product_search_corpus(
                b.product.name,
                b.product.description,
                b.store.name,
                b.product.category.slug if b.product.category else None,
            )
        ]
        batches = matched[offset : offset + limit]
    else:
        batches = db.scalars(query.order_by(*order_by).offset(offset).limit(limit)).unique().all()
    return [serialize_batch_response(b, lang=lang) for b in batches]


@router.get("/catalog/{batch_id}", response_model=BatchResponse, tags=["catalog"])
def get_catalog_batch(
    batch_id: UUID,
    db: Session = Depends(get_db),
    lang: Literal["kk", "ru", "en"] | None = Query(default=None, description="Response language"),
):
    batch = db.scalar(
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .outerjoin(Product.category)
        .options(
            contains_eager(InventoryBatch.product).contains_eager(Product.category),
            contains_eager(InventoryBatch.store),
        )
        .where(
            InventoryBatch.id == batch_id,
            InventoryBatch.status == "active",
            InventoryBatch.quantity_available > 0,
            InventoryBatch.expires_at > func.now(),
            Product.is_active.is_(True),
            Store.is_active.is_(True),
        )
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found")
    return serialize_batch_response(batch, lang=lang)
