"""Idempotent demo catalog seeder with rich restaurant, cafe, bakery, and supermarket offers.

Run manually:
    python -m app.seed
Safe to run on Render startup after `alembic upgrade head`.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os

from sqlalchemy import func, select

from .catalog_i18n import CATEGORY_META, CATEGORY_ORDER
from .database import SessionLocal
from .models import Category, InventoryBatch, Product, Store, User
from .security import hash_password


SEED_CATEGORIES = [
    (slug, CATEGORY_META[slug]["kk"]) for slug in CATEGORY_ORDER
]


SEED_STORES = [
    {
        "email": "dastarkhan.restaurant@obalai.kz",
        "full_name": "Айдар Нұрланов",
        "phone": "+7 701 234 56 01",
        "store_name": "Dastarkhan Modern Kitchen",
        "store_type": "restaurant",
        "city": "Алматы",
        "address": "Абай даңғылы, 44",
        "working_hours": "10:00 – 23:00",
        "description": "Қазақ және Орталық Азия асханасының заманауи мейрамханасы. Кешкі ыстық тағамдар 40–50% жеңілдікпен.",
        "items": [
            {
                "name": "Ташкент палауы (сиыр етімен)",
                "category_slug": "restaurant-meals",
                "unit": "portion",
                "description": "Балғын сиыр еті, сары сәбіз, ноқат және дәмдеуіштермен қазанда пісірілген палау + тандыр нан.",
                "image_url": "/static/catalog/plov_kazakh.jpg",
                "regular_price": Decimal("3200.00"),
                "discount_price": Decimal("1790.00"),
                "quantity": Decimal("7"),
                "hours_ahead": 9,
            },
            {
                "name": "Қолдан жасалған етті манты (5 дана) + қаймақ",
                "category_slug": "restaurant-meals",
                "unit": "portion",
                "description": "Буға пісірілген ірі манты, сиыр еті мен пияз салмасы, фермерлік қаймақпен.",
                "image_url": "/static/catalog/manty_lagman.jpg",
                "regular_price": Decimal("2900.00"),
                "discount_price": Decimal("1590.00"),
                "quantity": Decimal("6"),
                "hours_ahead": 7,
            },
            {
                "name": "Мейрамхана кешкі Сюрприз-боксы (2 порция)",
                "category_slug": "surprise-boxes",
                "unit": "portion",
                "description": "Бас аспаздың бүгінгі 2 ыстық тағамы мен салаты — тағам ысырабын азайтатын тиімді сет.",
                "image_url": "/static/catalog/plov_kazakh.jpg",
                "regular_price": Decimal("5800.00"),
                "discount_price": Decimal("2890.00"),
                "quantity": Decimal("4"),
                "hours_ahead": 24,
            },
            {
                "name": "Табиғи алма-жидек морсы (1 л)",
                "category_slug": "drinks",
                "unit": "piece",
                "description": "Алматы апорты мен орман жидектерінен қайнатылған дәруменді салқын морс.",
                "image_url": "/static/catalog/drinks_fresh.jpg",
                "regular_price": Decimal("1400.00"),
                "discount_price": Decimal("750.00"),
                "quantity": Decimal("10"),
                "hours_ahead": 36,
            },
        ],
    },
    {
        "email": "bello.trattoria@obalai.kz",
        "full_name": "Елена Соколова",
        "phone": "+7 702 345 67 02",
        "store_name": "Bello Wood-Fired Trattoria",
        "store_type": "restaurant",
        "city": "Алматы",
        "address": "Достық даңғылы, 91",
        "working_hours": "11:00 – 23:30",
        "description": "Итальяндық пеште пісірілген пицца, паста және гриль тағамдары.",
        "items": [
            {
                "name": "Неаполитан Маргарита пиццасы (32 см)",
                "category_slug": "restaurant-meals",
                "unit": "piece",
                "description": "Отын пешінде піскен жұқа қамыр, моцарелла ірімшігі, жаңа базилик және томат соусы.",
                "image_url": "/static/catalog/pizza_pasta.jpg",
                "regular_price": Decimal("3800.00"),
                "discount_price": Decimal("2190.00"),
                "quantity": Decimal("5"),
                "hours_ahead": 8,
            },
            {
                "name": "Гриль лосось және Цезарь салаты",
                "category_slug": "ready-meals",
                "unit": "portion",
                "description": "Грильде қуырылған лосось филесі, қытырлақ ромэн салаты және пармезан.",
                "image_url": "/static/catalog/steak_salad.jpg",
                "regular_price": Decimal("4600.00"),
                "discount_price": Decimal("2490.00"),
                "quantity": Decimal("4"),
                "hours_ahead": 11,
            },
            {
                "name": "Блэк Ангус бургер + картоп фри",
                "category_slug": "restaurant-meals",
                "unit": "portion",
                "description": "Шырынды мрамор сиыр етінен котлет, чеддер, бриошь наны және үй соусы.",
                "image_url": "/static/catalog/burger_grill.jpg",
                "regular_price": Decimal("3400.00"),
                "discount_price": Decimal("1890.00"),
                "quantity": Decimal("6"),
                "hours_ahead": 28,
            },
            {
                "name": "Үй лимонады: манго-маракуйя (1 л)",
                "category_slug": "drinks",
                "unit": "piece",
                "description": "Жаңа манго пюресі, маракуйя, жалбыз және газдалған судан жасалған салқын сусын.",
                "image_url": "/static/catalog/drinks_fresh.jpg",
                "regular_price": Decimal("1900.00"),
                "discount_price": Decimal("990.00"),
                "quantity": Decimal("8"),
                "hours_ahead": 30,
            },
        ],
    },
    {
        "email": "kuro.sushi@obalai.kz",
        "full_name": "Тимур Ким",
        "phone": "+7 707 456 78 03",
        "store_name": "Kuro Ramen & Sushi Bar",
        "store_type": "restaurant",
        "city": "Астана",
        "address": "Қабанбай батыр даңғылы, 15",
        "working_hours": "11:00 – 23:00",
        "description": "Жапон мейрамханасы: лосось роллдары, рамен және балғын поке-боулдар.",
        "items": [
            {
                "name": "Филадельфия ролл сеті (16 дана)",
                "category_slug": "restaurant-meals",
                "unit": "portion",
                "description": "Норвегиялық лосось, крем-чиз және балғын қиярмен 2 толық ролл.",
                "image_url": "/static/catalog/sushi_ramen.jpg",
                "regular_price": Decimal("4900.00"),
                "discount_price": Decimal("2690.00"),
                "quantity": Decimal("5"),
                "hours_ahead": 6,
            },
            {
                "name": "Поке-боул лосось және авокадомен",
                "category_slug": "ready-meals",
                "unit": "portion",
                "description": "Жапон күріші, балғын лосось, піскен авокадо, эдамаме және кунжут соусы.",
                "image_url": "/static/catalog/salad_bowl.jpg",
                "regular_price": Decimal("3600.00"),
                "discount_price": Decimal("1950.00"),
                "quantity": Decimal("6"),
                "hours_ahead": 9,
            },
        ],
    },
    {
        "email": "aura.cafe@obalai.kz",
        "full_name": "Мадина Сәрсенова",
        "phone": "+7 705 567 89 04",
        "store_name": "Aura Specialty Cafe & Pastry",
        "store_type": "cafe",
        "city": "Астана",
        "address": "Мәңгілік Ел даңғылы, 32",
        "working_hours": "08:00 – 22:00",
        "description": "Specialty кофехана және кондитерлік: чизкейктер, тарттар және пайдалы боулдар.",
        "items": [
            {
                "name": "Сан-Себастьян чизкейкі + капучино",
                "category_slug": "desserts-coffee",
                "unit": "portion",
                "description": "Кілегейлі испан чизкейкі бельгиялық шоколад соусымен және балғын кофе.",
                "image_url": "/static/catalog/coffee_dessert.jpg",
                "regular_price": Decimal("2800.00"),
                "discount_price": Decimal("1490.00"),
                "quantity": Decimal("8"),
                "hours_ahead": 14,
            },
            {
                "name": "Десерт Сюрприз-боксы (3 тәтті)",
                "category_slug": "surprise-boxes",
                "unit": "piece",
                "description": "Күннің үздік 3 авторлық пирожныйы мен жидек тарты — 48% жеңілдік.",
                "image_url": "/static/catalog/coffee_dessert.jpg",
                "regular_price": Decimal("3900.00"),
                "discount_price": Decimal("1990.00"),
                "quantity": Decimal("5"),
                "hours_ahead": 12,
            },
            {
                "name": "Жасыл боул авокадо және киноамен",
                "category_slug": "ready-meals",
                "unit": "portion",
                "description": "Киноа, авокадо, черри қызанағы, микрокөк және лимон-зәйтүн тұздығы.",
                "image_url": "/static/catalog/salad_bowl.jpg",
                "regular_price": Decimal("2600.00"),
                "discount_price": Decimal("1350.00"),
                "quantity": Decimal("6"),
                "hours_ahead": 28,
            },
            {
                "name": "Жаңа сығылған апельсин шырыны (0.5 л)",
                "category_slug": "drinks",
                "unit": "piece",
                "description": "Қантсыз 100% табиғи апельсин фреші, бүгін таңертең құйылған.",
                "image_url": "/static/catalog/drinks_fresh.jpg",
                "regular_price": Decimal("1700.00"),
                "discount_price": Decimal("890.00"),
                "quantity": Decimal("9"),
                "hours_ahead": 24,
            },
            {
                "name": "Мұзды латте + матча жиынтығы (2 стақан)",
                "category_slug": "drinks",
                "unit": "portion",
                "description": "Specialty арабикадан мұзды латте және жапон матча-латтесі — қос сусын сеті.",
                "image_url": "/static/catalog/drinks_fresh.jpg",
                "regular_price": Decimal("2900.00"),
                "discount_price": Decimal("1490.00"),
                "quantity": Decimal("7"),
                "hours_ahead": 20,
            },
        ],
    },
    {
        "email": "demo.seller@obalai.kz",
        "full_name": "Дана Наубайхана",
        "phone": "+7 701 777 42 42",
        "store_name": "Күнде нан & Дәмхана",
        "store_type": "bakery",
        "city": "Алматы",
        "address": "Абай даңғылы, 42",
        "working_hours": "07:30 – 21:00",
        "description": "Табиғи ашытқылы қол наны, француз круассандары және таңғы тоқаштар.",
        "items": [
            {
                "name": "Француз круассан жиынтығы (3 дана)",
                "category_slug": "bakery",
                "unit": "portion",
                "description": "Таза сары маймен пісірілген қытырлақ круассандар — кешкі партия.",
                "image_url": "/static/catalog/bakery_croissant.jpg",
                "regular_price": Decimal("2100.00"),
                "discount_price": Decimal("1090.00"),
                "quantity": Decimal("9"),
                "hours_ahead": 18,
            },
            {
                "name": "Ашытқылы қол наны (Sourdough)",
                "category_slug": "bakery",
                "unit": "piece",
                "description": "Бүгін таңертең тас пеште піскен табиғи ашытқылы нан.",
                "image_url": "/static/catalog/bakery_croissant.jpg",
                "regular_price": Decimal("1100.00"),
                "discount_price": Decimal("590.00"),
                "quantity": Decimal("10"),
                "hours_ahead": 22,
            },
        ],
    },
    {
        "email": "greenmarket.supermarket@obalai.kz",
        "full_name": "Арман Сейітов",
        "phone": "+7 708 901 23 06",
        "store_name": "EcoFresh Супермаркет",
        "store_type": "supermarket",
        "city": "Алматы",
        "address": "Тимирязев көшесі, 28",
        "working_hours": "08:00 – 23:00",
        "description": "Фермерлік сүт өнімдері, жаңа көкөністер және эко-азық-түлік себеттері.",
        "items": [
            {
                "name": "Фермерлік сүт + сүзбе 5% жиынтығы",
                "category_slug": "dairy",
                "unit": "piece",
                "description": "Табиғи фермерлік сүт 1 л және 5% сүзбе 250 г, салқын сөреде сақталған.",
                "image_url": "/static/catalog/dairy_grocery.jpg",
                "regular_price": Decimal("1650.00"),
                "discount_price": Decimal("890.00"),
                "quantity": Decimal("12"),
                "hours_ahead": 30,
            },
            {
                "name": "Жаңа көкөніс пен көк себеті (2 кг)",
                "category_slug": "produce",
                "unit": "kg",
                "description": "Піскен қызанақ, қияр, сәбіз және жаңа көкшөп жиынтығы.",
                "image_url": "/static/catalog/dairy_grocery.jpg",
                "regular_price": Decimal("2400.00"),
                "discount_price": Decimal("1290.00"),
                "quantity": Decimal("8"),
                "hours_ahead": 42,
            },
        ],
    },
    {
        "email": "velvet.patisserie@obalai.kz",
        "full_name": "Айгерім Төлеуова",
        "phone": "+7 701 882 19 07",
        "store_name": "Velvet Patisserie",
        "store_type": "pastry",
        "city": "Алматы",
        "address": "Панфилов көшесі, 108",
        "working_hours": "09:00 – 22:00",
        "description": "Француз кондитерлігі: авторлық макаронстар, мильфей және кешкі тәтті жиынтықтар.",
        "items": [
            {
                "name": "Мерекелік макаронс жиынтығы (6 дана)",
                "category_slug": "desserts-coffee",
                "unit": "piece",
                "description": "Пісте, таңқурай, ваниль және шоколад дәмді француз макаронстары.",
                "image_url": "/static/catalog/pastry_macarons.jpg",
                "regular_price": Decimal("3600.00"),
                "discount_price": Decimal("1890.00"),
                "quantity": Decimal("6"),
                "hours_ahead": 36,
            },
            {
                "name": "Құлпынайлы мильфей + шәй сеті",
                "category_slug": "desserts-coffee",
                "unit": "portion",
                "description": "Қытырлақ қабатты қамыр, ваниль кремі, балғын құлпынай және хош иісті шәй.",
                "image_url": "/static/catalog/pastry_macarons.jpg",
                "regular_price": Decimal("2700.00"),
                "discount_price": Decimal("1390.00"),
                "quantity": Decimal("5"),
                "hours_ahead": 26,
            },
        ],
    },
    {
        "email": "duken24.grocery@obalai.kz",
        "full_name": "Нұрсұлтан Әбішев",
        "phone": "+7 707 512 34 08",
        "store_name": "Duken 24 Эко-дүкен",
        "store_type": "grocery",
        "city": "Астана",
        "address": "Тұран даңғылы, 46",
        "working_hours": "08:00 – 23:00",
        "description": "Үй жанындағы эко-дүкен: бакалея, жаңа багеттер және фермерлік ірімшіктер.",
        "items": [
            {
                "name": "Органикалық зәйтүн майы мен паста жиынтығы",
                "category_slug": "groceries",
                "unit": "piece",
                "description": "Extra Virgin зәйтүн майы (250 мл), итальян пастасы (500 г) және песто соусы.",
                "image_url": "/static/catalog/dairy_grocery.jpg",
                "regular_price": Decimal("4200.00"),
                "discount_price": Decimal("2290.00"),
                "quantity": Decimal("7"),
                "hours_ahead": 60,
            },
            {
                "name": "Балғын багет және фермерлік ірімшік жиынтығы",
                "category_slug": "bakery",
                "unit": "piece",
                "description": "Қытырлақ француз багеті мен гауда ірімшігі (200 г) — таңғы асқа дайын сет.",
                "image_url": "/static/catalog/bakery_croissant.jpg",
                "regular_price": Decimal("2300.00"),
                "discount_price": Decimal("1190.00"),
                "quantity": Decimal("8"),
                "hours_ahead": 32,
            },
        ],
    },
]


def seed_marketplace() -> dict[str, int]:
    """Idempotently ensure rich restaurant/cafe/bakery/supermarket offers exist in PostgreSQL."""
    demo_password = os.getenv("OBALAI_SEED_SELLER_PASSWORD", "DemoSeller2026!")
    now = datetime.now(timezone.utc)
    created_stores = 0
    created_batches = 0
    updated_batches = 0

    with SessionLocal() as db:
        # Ensure all 9 categories (including drinks) exist in PostgreSQL
        existing_cats = {c.slug: c for c in db.scalars(select(Category)).all()}
        for slug, name in SEED_CATEGORIES:
            if slug not in existing_cats:
                cat_obj = Category(name=name, slug=slug, is_active=True)
                db.add(cat_obj)
                db.flush()
                existing_cats[slug] = cat_obj
        categories = existing_cats
        default_hash = hash_password(demo_password)

        for spec in SEED_STORES:
            email = spec["email"].lower()
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email,
                    password_hash=default_hash,
                    role="seller",
                    full_name=spec["full_name"],
                    phone=spec["phone"],
                    is_active=True,
                )
                db.add(user)
                db.flush()

            store = db.scalar(select(Store).where(Store.owner_user_id == user.id))
            if store is None:
                store = Store(
                    owner_user_id=user.id,
                    name=spec["store_name"],
                    store_type=spec["store_type"],
                    city=spec["city"],
                    address=spec["address"],
                    phone=spec["phone"],
                    working_hours=spec["working_hours"],
                    description=spec["description"],
                    is_active=True,
                )
                db.add(store)
                db.flush()
                created_stores += 1
            else:
                store.store_type = spec["store_type"]
                if not store.phone:
                    store.phone = spec["phone"]
                if not store.working_hours:
                    store.working_hours = spec["working_hours"]
                if not store.description:
                    store.description = spec["description"]

            for item in spec["items"]:
                cat = categories.get(item["category_slug"])
                existing_batch = db.scalar(
                    select(InventoryBatch)
                    .join(InventoryBatch.product)
                    .where(
                        InventoryBatch.store_id == store.id,
                        Product.name == item["name"],
                    )
                    .order_by(InventoryBatch.created_at.desc())
                )
                target_expiry = now + timedelta(hours=max(24, item["hours_ahead"]))
                if existing_batch is None:
                    product = Product(
                        name=item["name"],
                        unit=item["unit"],
                        description=item["description"],
                        image_url=item["image_url"],
                        category_id=cat.id if cat else None,
                        is_active=True,
                    )
                    db.add(product)
                    db.flush()
                    batch = InventoryBatch(
                        store_id=store.id,
                        product_id=product.id,
                        quantity_total=item["quantity"],
                        quantity_available=item["quantity"],
                        regular_price=item["regular_price"],
                        discount_price=item["discount_price"],
                        currency="KZT",
                        expires_at=target_expiry,
                        status="active",
                    )
                    db.add(batch)
                    created_batches += 1
                else:
                    # Keep seeded demo items fresh and make sure photo/category are populated
                    existing_batch.product.image_url = item["image_url"]
                    if cat and existing_batch.product.category_id is None:
                        existing_batch.product.category_id = cat.id
                    if existing_batch.expires_at <= now + timedelta(hours=8):
                        existing_batch.expires_at = target_expiry
                        if existing_batch.status == "expired" and existing_batch.quantity_available > 0:
                            existing_batch.status = "active"
                        updated_batches += 1

        # Backfill photos, categories, and freshness for legacy seeded batches
        legacy_batches = db.scalars(
            select(InventoryBatch)
            .join(InventoryBatch.product)
            .where(InventoryBatch.status == "active")
        ).all()
        for lb in legacy_batches:
            nm = lb.product.name.lower()
            if lb.product.image_url is None:
                if any(w in nm for w in ("нан", "круассан", "хлеб", "булоч")):
                    lb.product.image_url = "/static/catalog/bakery_croissant.jpg"
                elif any(w in nm for w in ("сүзб", "қаймақ", "сүт", "молок", "сыр")):
                    lb.product.image_url = "/static/catalog/dairy_grocery.jpg"
                elif any(w in nm for w in ("шырын", "сусын", "лимонад", "морс", "латте", "сок", "напит")):
                    lb.product.image_url = "/static/catalog/drinks_fresh.jpg"
                else:
                    lb.product.image_url = "/static/catalog/plov_kazakh.jpg"
            if lb.product.category_id is None:
                if any(w in nm for w in ("нан", "круассан", "хлеб", "булоч", "багет")):
                    lb.product.category_id = categories["bakery"].id
                elif any(w in nm for w in ("сүзб", "қаймақ", "сүт", "молок", "сыр")):
                    lb.product.category_id = categories["dairy"].id
                elif any(w in nm for w in ("шырын", "сусын", "лимонад", "морс", "латте", "сок")):
                    lb.product.category_id = categories["drinks"].id
            if lb.expires_at <= now + timedelta(hours=6) and lb.quantity_available > 0:
                lb.expires_at = now + timedelta(hours=36)
                updated_batches += 1

        # Optional admin creation when explicitly configured via env vars (no hardcoded secrets in code!)
        admin_email = os.getenv("OBALAI_ADMIN_EMAIL")
        admin_password = os.getenv("OBALAI_ADMIN_PASSWORD")
        if admin_email and admin_password and len(admin_password) >= 8:
            clean_admin = admin_email.strip().lower()
            adm = db.scalar(select(User).where(User.email == clean_admin))
            if adm is None:
                db.add(
                    User(
                        email=clean_admin,
                        password_hash=hash_password(admin_password),
                        role="admin",
                        full_name="ObalAi Admin",
                        is_active=True,
                    )
                )

        db.commit()
        active_total = (
            db.scalar(
                select(func.count(InventoryBatch.id))
                .where(
                    InventoryBatch.status == "active",
                    InventoryBatch.quantity_available > 0,
                    InventoryBatch.expires_at > func.now(),
                )
            )
            or 0
        )

    return {
        "created_stores": created_stores,
        "created_batches": created_batches,
        "updated_batches": updated_batches,
        "active_catalog_total": int(active_total),
    }


if __name__ == "__main__":
    summary = seed_marketplace()
    print("SEED_COMPLETE:", summary)
