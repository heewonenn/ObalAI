from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager, selectinload

from .buyer_ai import _discount_ratio, _tokenize_text
from .database import get_db
from .dependencies import get_optional_user, require_seller
from .marketplace import BatchResponse, serialize_batch_response
from .models import InventoryBatch, Order, OrderItem, PriceHistory, Product, Store, User


router = APIRouter(prefix="/api/ai", tags=["ai-recommendations"])


# ==================== 1. PUBLIC SMART HIGHLIGHTS ====================


class SmartHighlightItem(BaseModel):
    score: float
    discount_percent: int
    hours_left: float
    tag: str
    reason: str
    batch: BatchResponse


class SmartHighlightsResponse(BaseModel):
    engine: str = "obalai-smart-rank-v2"
    items: list[SmartHighlightItem]


def _hours_left(expires_at: datetime, now: datetime) -> float:
    return max(0.0, (expires_at - now).total_seconds() / 3600.0)


def _fetch_active_batches(db: Session, now: datetime) -> list[InventoryBatch]:
    return list(
        db.scalars(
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
                InventoryBatch.expires_at > now,
                Product.is_active.is_(True),
                Store.is_active.is_(True),
            )
        ).unique().all()
    )


@router.get("/highlights", response_model=SmartHighlightsResponse)
def get_public_ai_highlights(
    lang: Literal["kk", "ru", "en"] = Query(default="kk"),
    limit: int = Query(default=4, ge=1, le=8),
    db: Session = Depends(get_db),
) -> SmartHighlightsResponse:
    """Public AI-ranked smart deals so guests and new buyers see live AI value immediately."""
    now = datetime.now(timezone.utc)
    batches = _fetch_active_batches(db, now)
    if not batches:
        return SmartHighlightsResponse(items=[])

    scored: list[SmartHighlightItem] = []
    for b in batches:
        disc = _discount_ratio(b)
        hrs = _hours_left(b.expires_at, now)
        urgency = 1.0 if hrs <= 6 else (0.75 if hrs <= 18 else (0.45 if hrs <= 36 else 0.25))
        restaurant_boost = 0.12 if b.store.store_type in ("restaurant", "cafe") else 0.0
        score = round(min(0.99, 0.58 * disc + 0.30 * urgency + restaurant_boost), 2)
        disc_pct = round(disc * 100)

        if hrs <= 8:
            tag = {"kk": "Шұғыл құтқару", "ru": "Спасти сегодня", "en": "Rescue today"}[lang]
            reason = {
                "kk": f"Мерзіміне {hrs:.1f} сағ қалды, −{disc_pct}% жеңілдік.",
                "ru": f"Осталось {hrs:.1f} ч до конца срока, скидка −{disc_pct}%.",
                "en": f"Only {hrs:.1f}h left, save {disc_pct}% today.",
            }[lang]
        elif disc_pct >= 45:
            tag = {"kk": "Ең жоғары жеңілдік", "ru": "Максимум выгоды", "en": "Top savings"}[lang]
            reason = {
                "kk": f"Жоғары жеңілдік (−{disc_pct}%), үнемдеу {int(b.regular_price - b.discount_price)} ₸.",
                "ru": f"Высокая скидка (−{disc_pct}%), экономия {int(b.regular_price - b.discount_price)} ₸.",
                "en": f"Deep −{disc_pct}% discount, saving {int(b.regular_price - b.discount_price)} ₸.",
            }[lang]
        else:
            tag = {"kk": "AI таңдауы", "ru": "Выбор AI", "en": "AI Pick"}[lang]
            reason = {
                "kk": f"Баға мен балғындық балансы: {int(b.discount_price)} ₸ (−{disc_pct}%).",
                "ru": f"Лучший баланс цены и свежести: {int(b.discount_price)} ₸ (−{disc_pct}%).",
                "en": f"Great value & freshness balance: {int(b.discount_price)} ₸ (−{disc_pct}%).",
            }[lang]

        scored.append(
            SmartHighlightItem(
                score=score,
                discount_percent=disc_pct,
                hours_left=round(hrs, 1),
                tag=tag,
                reason=reason,
                batch=serialize_batch_response(b, lang=lang),
            )
        )

    scored.sort(key=lambda item: (item.score, item.discount_percent), reverse=True)
    return SmartHighlightsResponse(items=scored[:limit])


# ==================== 2. INTERACTIVE OBALAI AI ASSISTANT ====================


class AiAssistantRequest(BaseModel):
    query: str = Field(min_length=1, max_length=400)
    lang: Literal["kk", "ru", "en"] = "kk"
    max_budget: Decimal | None = Field(default=None, ge=0)
    store_type: str | None = None


class AiAssistantPick(BaseModel):
    batch: BatchResponse
    match_score: float
    why: str


class AiAssistantResponse(BaseModel):
    engine: str = "obalai-assistant-v1"
    answer: str
    detected_budget_kzt: int | None = None
    detected_store_type: str | None = None
    total_price_kzt: Decimal
    total_savings_kzt: Decimal
    estimated_food_saved_kg: float
    picks: list[AiAssistantPick]
    quick_prompts: list[str]


STORE_TYPE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "restaurant": ("ресторан", "мейрамхана", "restaurant", "плов", "палау", "манты", "лагман", "пицца", "pizza", "суши", "sushi", "рамен", "ramen", "стейк", "ужин", "кешкі", "обед", "түскі", "dinner", "lunch", "горяч", "ыстық"),
    "cafe": ("кафе", "дәмхана", "cafe", "кофе", "coffee", "латте", "latte", "капучино", "завтрак", "таңғы", "breakfast", "салат", "salad", "боул"),
    "bakery": ("пекарн", "наубайхана", "bakery", "хлеб", "нан", "круассан", "croissant", "выпечк", "тоқаш", "булоч"),
    "pastry": ("кондитер", "десерт", "dessert", "торт", "чизкейк", "cheesecake", "сладк", "тәтті", "пирож"),
    "supermarket": ("супермаркет", "supermarket", "молоч", "сүт", "творог", "сүзбе", "сметан", "қаймақ", "овощ", "көкөніс", "фрукт", "продукты", "азық"),
    "grocery": ("магазин", "дүкен", "grocery", "бакалея"),
}

URGENT_KEYWORDS = ("сегодня", "бүгін", "срочно", "шұғыл", "тез", "today", "urgent", "expir", "мерзім")
BUNDLE_KEYWORDS = ("собери", "жиынтық", "набор", "сет", "комбо", "ужин", "кешкі", "обед", "завтрак", "корзин", "bundle", "dinner", "meal", "combo", "двоих", "екі")


def _extract_budget(query_lower: str) -> int | None:
    m = re.search(r"(?:до|дейін|under|below|max|бюджет|budget)?\s*(\d[\d\s]{2,5})\s*(?:₸|тг|тенге|теңге|kzt)?", query_lower)
    if not m:
        return None
    raw = re.sub(r"\s+", "", m.group(1))
    try:
        val = int(raw)
    except ValueError:
        return None
    if 200 <= val <= 100000:
        return val
    return None


def _detect_store_type(query_lower: str) -> str | None:
    for st, kws in STORE_TYPE_KEYWORDS.items():
        if any(kw in query_lower for kw in kws):
            return st
    return None


@router.post("/assistant", response_model=AiAssistantResponse)
def ask_ai_assistant(
    payload: AiAssistantRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> AiAssistantResponse:
    """Interactive AI Assistant grounded strictly in live PostgreSQL catalog data."""
    now = datetime.now(timezone.utc)
    lang = payload.lang
    q_lower = payload.query.strip().lower()
    q_tokens = set(_tokenize_text(payload.query))

    quick_prompts = {
        "kk": [
            "Мейрамханадан 2500 ₸ дейін кешкі ас жинап бер",
            "Бүгін мерзімі бітетін ең арзан тағамдар",
            "Жеңілдігі жоғары нан мен десерттер",
            "Екі адамға тиімді сет ұсын",
        ],
        "ru": [
            "Собери ужин из ресторана до 2500 ₸",
            "Что истекает сегодня с максимальной скидкой?",
            "Лучшая выпечка и десерты к кофе",
            "Выгодный набор на двоих до 4000 ₸",
        ],
        "en": [
            "Build a restaurant dinner under 2500 ₸",
            "Best deals expiring today",
            "Fresh bakery & desserts with high discount",
            "Value combo for two under 4000 ₸",
        ],
    }[lang]

    batches = _fetch_active_batches(db, now)
    if not batches:
        empty_msg = {
            "kk": "Қазір каталогта белсенді ұсыныстар жоқ. Кейінірек қайталап көріңіз.",
            "ru": "Сейчас в каталоге нет активных предложений. Попробуйте чуть позже.",
            "en": "There are no active offers in the catalog right now. Please try again later.",
        }[lang]
        return AiAssistantResponse(
            answer=empty_msg,
            total_price_kzt=Decimal("0.00"),
            total_savings_kzt=Decimal("0.00"),
            estimated_food_saved_kg=0.0,
            picks=[],
            quick_prompts=quick_prompts,
        )

    detected_budget = int(payload.max_budget) if payload.max_budget is not None else _extract_budget(q_lower)
    detected_store_type = payload.store_type or _detect_store_type(q_lower)
    wants_urgent = any(k in q_lower for k in URGENT_KEYWORDS)
    wants_bundle = any(k in q_lower for k in BUNDLE_KEYWORDS)

    scored: list[tuple[float, InventoryBatch, str]] = []
    for b in batches:
        doc_tokens = set(
            _tokenize_text(
                f"{b.product.name} {b.product.description or ''} {b.store.name} {b.store.store_type} "
                f"{b.product.category.name if b.product.category else ''}"
            )
        )
        overlap = len(q_tokens & doc_tokens)
        substr_hits = sum(
            1
            for tok in q_tokens
            if len(tok) >= 3 and (tok in b.product.name.lower() or tok in (b.product.description or "").lower())
        )
        disc = _discount_ratio(b)
        hrs = _hours_left(b.expires_at, now)
        urgency = 1.0 if hrs <= 8 else (0.7 if hrs <= 20 else 0.3)

        score = 0.35 * disc + 0.20 * urgency + min(0.45, 0.18 * overlap + 0.15 * substr_hits)
        if detected_store_type and b.store.store_type == detected_store_type:
            score += 0.35
        if wants_urgent:
            score += 0.25 * urgency
        if detected_budget is not None and float(b.discount_price) <= detected_budget:
            score += 0.18
        elif detected_budget is not None and float(b.discount_price) > detected_budget:
            score -= 0.45

        disc_pct = round(disc * 100)
        reasons = []
        if overlap > 0 or substr_hits > 0:
            reasons.append({"kk": "сұрауыңызға дәл сәйкес", "ru": "точно по вашему запросу", "en": "matches your request"}[lang])
        if detected_store_type and b.store.store_type == detected_store_type:
            reasons.append({"kk": "таңдалған санаттағы мекеме", "ru": "подходящий тип заведения", "en": "matching venue type"}[lang])
        if disc_pct >= 35:
            reasons.append({"kk": f"−{disc_pct}% жеңілдік", "ru": f"скидка −{disc_pct}%", "en": f"−{disc_pct}% off"}[lang])
        if hrs <= 12:
            reasons.append({"kk": f"{hrs:.1f} сағ қалды", "ru": f"осталось {hrs:.1f} ч", "en": f"{hrs:.1f}h left"}[lang])
        why_text = ", ".join(reasons).capitalize() + "." if reasons else f"−{disc_pct}%."
        scored.append((round(min(0.99, max(0.15, score)), 2), b, why_text))

    scored.sort(key=lambda item: (item[0], _discount_ratio(item[1])), reverse=True)

    selected: list[tuple[float, InventoryBatch, str]] = []
    if detected_budget is not None and wants_bundle:
        running = Decimal("0.00")
        budget_dec = Decimal(str(detected_budget))
        for sc, b, why in scored:
            if running + b.discount_price <= budget_dec:
                selected.append((sc, b, why))
                running += b.discount_price
            if len(selected) >= 3:
                break
    elif detected_budget is not None:
        budget_dec = Decimal(str(detected_budget))
        selected = [(sc, b, why) for sc, b, why in scored if b.discount_price <= budget_dec][:4]
    else:
        selected = scored[:4]

    if not selected:
        selected = scored[:3]

    total_price = sum((b.discount_price for _, b, _ in selected), Decimal("0.00"))
    total_regular = sum((b.regular_price for _, b, _ in selected), Decimal("0.00"))
    total_savings = max(Decimal("0.00"), total_regular - total_price)
    food_saved_kg = round(len(selected) * 0.45, 2)

    greeting = f"{user.full_name}, " if (user and user.full_name) else ""
    if lang == "ru":
        budget_note = f" в рамках бюджета {detected_budget} ₸" if detected_budget else ""
        pronoun = "я" if greeting else "Я"
        answer = (
            f"{greeting}{pronoun} проанализировал {len(batches)} активных предложений в PostgreSQL и подобрал "
            f"{len(selected)} лучших вариантов{budget_note}. Итоговая сумма подборки — {int(total_price)} ₸ "
            f"(ваша экономия {int(total_savings)} ₸, спасаем ≈ {food_saved_kg} кг еды). "
            f"Нажмите «Добавить всё в корзину», чтобы оформить заказ в 1 клик."
        )
    elif lang == "en":
        budget_note = f" within your {detected_budget} ₸ budget" if detected_budget else ""
        answer = (
            f"{greeting}I analyzed {len(batches)} live PostgreSQL offers and picked {len(selected)} top matches"
            f"{budget_note}. Bundle total: {int(total_price)} ₸ (you save {int(total_savings)} ₸ and rescue "
            f"≈ {food_saved_kg} kg of food). Click 'Add bundle to cart' to check out in one click."
        )
    else:
        budget_note = f" {detected_budget} ₸ бюджеті аясында" if detected_budget else ""
        answer = (
            f"{greeting}PostgreSQL базасындағы {len(batches)} белсенді ұсынысты талдап, сізге{budget_note} "
            f"ең тиімді {len(selected)} нұсқаны іріктедім. Жиынтық сомасы — {int(total_price)} ₸ "
            f"(үнемдеу {int(total_savings)} ₸, шамамен {food_saved_kg} кг тағам ысыраптан құтқарылады). "
            f"Бір басумен себетке қосып, рәсімдей аласыз."
        )

    return AiAssistantResponse(
        answer=answer,
        detected_budget_kzt=detected_budget,
        detected_store_type=detected_store_type,
        total_price_kzt=total_price,
        total_savings_kzt=total_savings,
        estimated_food_saved_kg=food_saved_kg,
        picks=[
            AiAssistantPick(batch=serialize_batch_response(b, lang=lang), match_score=sc, why=why)
            for sc, b, why in selected
        ],
        quick_prompts=quick_prompts,
    )


# ==================== 3. SELLER AI PRICING & DEMAND INSIGHTS ====================


class SellerBatchInsight(BaseModel):
    batch_id: UUID
    product_name: str
    current_discount_price: Decimal
    regular_price: Decimal
    current_discount_percent: int
    recommended_discount_price: Decimal
    recommended_discount_percent: int
    hours_left: float
    remaining_ratio: float
    orders_count: int
    price_changes_count: int
    risk_level: Literal["low", "medium", "high"]
    action: Literal["keep_price", "lower_price"]
    explanation: str


class SellerInsightsResponse(BaseModel):
    model_version: str = "seller-expiry-demand-v1"
    store_name: str | None = None
    summary: str
    insights: list[SellerBatchInsight]


@router.get("/seller/insights", response_model=SellerInsightsResponse)
def get_seller_ai_insights(
    lang: Literal["kk", "ru", "en"] = Query(default="kk"),
    seller: User = Depends(require_seller),
    db: Session = Depends(get_db),
) -> SellerInsightsResponse:
    """Analyze seller active batches using expiry urgency, remaining stock, orders, and price history."""
    store = db.scalar(select(Store).where(Store.owner_user_id == seller.id))
    if store is None:
        msg = {
            "kk": "AI талдауы үшін алдымен мекемеңізді (дүкен/мейрамхана) ашыңыз.",
            "ru": "Для AI-анализа сначала создайте профиль заведения.",
            "en": "Create your store/restaurant profile first to unlock Seller AI insights.",
        }[lang]
        return SellerInsightsResponse(summary=msg, insights=[])

    now = datetime.now(timezone.utc)
    batches = list(
        db.scalars(
            select(InventoryBatch)
            .join(InventoryBatch.product)
            .options(selectinload(InventoryBatch.product))
            .where(
                InventoryBatch.store_id == store.id,
                InventoryBatch.status == "active",
                InventoryBatch.quantity_available > 0,
                InventoryBatch.expires_at > now,
                Product.is_active.is_(True),
            )
            .order_by(InventoryBatch.expires_at.asc())
        ).all()
    )
    if not batches:
        msg = {
            "kk": "Талданатын белсенді партиялар жоқ. Жаңа партия жариялаңыз.",
            "ru": "Нет активных партий для анализа. Опубликуйте хотя бы одну партию.",
            "en": "No active batches to analyze yet. Publish a batch to receive AI pricing advice.",
        }[lang]
        return SellerInsightsResponse(store_name=store.name, summary=msg, insights=[])

    batch_ids = [b.id for b in batches]
    order_counts_rows = db.execute(
        select(OrderItem.batch_id, func.count(OrderItem.id))
        .join(OrderItem.order)
        .where(OrderItem.batch_id.in_(batch_ids), Order.status.notin_(("cancelled", "rejected")))
        .group_by(OrderItem.batch_id)
    ).all()
    orders_map = {bid: int(cnt) for bid, cnt in order_counts_rows}

    ph_rows = db.execute(
        select(PriceHistory.batch_id, func.count(PriceHistory.id))
        .where(PriceHistory.batch_id.in_(batch_ids))
        .group_by(PriceHistory.batch_id)
    ).all()
    ph_map = {bid: int(cnt) for bid, cnt in ph_rows}

    insights: list[SellerBatchInsight] = []
    high_risk = 0
    for b in batches:
        hrs = _hours_left(b.expires_at, now)
        rem_ratio = float(b.quantity_available / b.quantity_total) if b.quantity_total > 0 else 1.0
        cur_disc_pct = round(_discount_ratio(b) * 100)
        ord_cnt = orders_map.get(b.id, 0)
        ph_cnt = ph_map.get(b.id, 0)

        # Transparent demand + expiry pricing rule grounded in PostgreSQL metrics
        if hrs <= 8 and rem_ratio >= 0.4:
            risk: Literal["low", "medium", "high"] = "high"
            target_pct = min(65, max(cur_disc_pct + 15, 50))
            high_risk += 1
        elif hrs <= 18 and rem_ratio >= 0.55 and ord_cnt == 0:
            risk = "medium"
            target_pct = min(55, max(cur_disc_pct + 10, 42))
        elif hrs <= 24 and rem_ratio >= 0.7:
            risk = "medium"
            target_pct = min(50, max(cur_disc_pct + 7, 38))
        else:
            risk = "low"
            target_pct = cur_disc_pct

        if target_pct > cur_disc_pct and b.regular_price > 0:
            raw_price = b.regular_price * Decimal(100 - target_pct) / Decimal(100)
            # Round to nearest 10 KZT for clean retail pricing
            rec_price = (raw_price / Decimal("10")).quantize(Decimal("1")) * Decimal("10")
            rec_price = max(Decimal("50.00"), min(rec_price, b.discount_price))
            action: Literal["keep_price", "lower_price"] = "lower_price" if rec_price < b.discount_price else "keep_price"
        else:
            rec_price = b.discount_price
            action = "keep_price"

        rec_pct = round(float((b.regular_price - rec_price) / b.regular_price) * 100) if b.regular_price > 0 else cur_disc_pct
        if action == "lower_price":
            expl = {
                "kk": f"Мерзіміне {hrs:.1f} сағ қалды, қалдық {int(rem_ratio*100)}% (тапсырыстар: {ord_cnt}). Есептен шығару тәуекелін азайту үшін бағаны {int(rec_price)} ₸ (−{rec_pct}%) деңгейіне түсіру ұсынылады.",
                "ru": f"До конца срока {hrs:.1f} ч, остаток {int(rem_ratio*100)}% (заказов: {ord_cnt}). Чтобы успеть распродать без списания, снизьте цену до {int(rec_price)} ₸ (−{rec_pct}%).",
                "en": f"{hrs:.1f}h left with {int(rem_ratio*100)}% stock remaining ({ord_cnt} orders). Lowering price to {int(rec_price)} ₸ (−{rec_pct}%) reduces waste risk.",
            }[lang]
        else:
            expl = {
                "kk": f"Сатылым қарқыны қалыпты (мерзімі: {hrs:.1f} сағ, тапсырыстар: {ord_cnt}). Қазіргі {int(b.discount_price)} ₸ (−{cur_disc_pct}%) бағасы оңтайлы.",
                "ru": f"Темп продаж стабилен (осталось {hrs:.1f} ч, заказов: {ord_cnt}). Текущая цена {int(b.discount_price)} ₸ (−{cur_disc_pct}%) оптимальна.",
                "en": f"Sell-through looks healthy ({hrs:.1f}h left, {ord_cnt} orders). Current price {int(b.discount_price)} ₸ (−{cur_disc_pct}%) is optimal.",
            }[lang]

        insights.append(
            SellerBatchInsight(
                batch_id=b.id,
                product_name=b.product.name,
                current_discount_price=b.discount_price,
                regular_price=b.regular_price,
                current_discount_percent=cur_disc_pct,
                recommended_discount_price=rec_price,
                recommended_discount_percent=rec_pct,
                hours_left=round(hrs, 1),
                remaining_ratio=round(rem_ratio, 2),
                orders_count=ord_cnt,
                price_changes_count=ph_cnt,
                risk_level=risk,
                action=action,
                explanation=expl,
            )
        )

    summary = {
        "kk": f"{len(insights)} белсенді партия талданды. Жоғары тәуекелдегі партиялар: {high_risk}.",
        "ru": f"Проанализировано {len(insights)} активных партий. Партий с высоким риском списания: {high_risk}.",
        "en": f"Analyzed {len(insights)} active batches. High waste-risk batches: {high_risk}.",
    }[lang]
    return SellerInsightsResponse(store_name=store.name, summary=summary, insights=insights)
