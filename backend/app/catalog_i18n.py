"""Multilingual (KK / RU / EN) catalog localization for categories, products, and cities.

Provides deterministic, clean localization across FastAPI endpoints (`?lang=kk|ru|en`),
AI recommendations/assistant, WSM comparisons, and multilingual search matching.
"""

from __future__ import annotations

from typing import Literal

LangCode = Literal["kk", "ru", "en"]

CATEGORY_META: dict[str, dict[str, str]] = {
    "drinks": {
        "icon": "🥤",
        "kk": "Сусындар",
        "ru": "Напитки",
        "en": "Drinks",
    },
    "bakery": {
        "icon": "🥐",
        "kk": "Нан және тоқаштар",
        "ru": "Хлеб и выпечка",
        "en": "Bread & Bakery",
    },
    "dairy": {
        "icon": "🥛",
        "kk": "Сүт өнімдері",
        "ru": "Молочные продукты",
        "en": "Dairy",
    },
    "restaurant-meals": {
        "icon": "🍽️",
        "kk": "Мейрамхана тағамдары",
        "ru": "Ресторанные блюда",
        "en": "Restaurant Meals",
    },
    "ready-meals": {
        "icon": "🥗",
        "kk": "Дайын тағамдар",
        "ru": "Готовая еда и салаты",
        "en": "Ready Meals",
    },
    "desserts-coffee": {
        "icon": "🍰",
        "kk": "Тәттілер мен кофе",
        "ru": "Десерты и кофе",
        "en": "Desserts & Coffee",
    },
    "produce": {
        "icon": "🍅",
        "kk": "Көкөністер мен жемістер",
        "ru": "Овощи и фрукты",
        "en": "Fruits & Veggies",
    },
    "groceries": {
        "icon": "🛒",
        "kk": "Азық-түлік",
        "ru": "Бакалея",
        "en": "Groceries",
    },
    "surprise-boxes": {
        "icon": "🎁",
        "kk": "Сюрприз-бокстар",
        "ru": "Сюрприз-боксы",
        "en": "Surprise Boxes",
    },
}

CATEGORY_ORDER: list[str] = [
    "drinks",
    "bakery",
    "dairy",
    "restaurant-meals",
    "ready-meals",
    "desserts-coffee",
    "produce",
    "groceries",
    "surprise-boxes",
]

# Exact translations keyed by canonical DB product name (lowercased & stripped)
PRODUCT_TRANSLATIONS: dict[str, dict[str, dict[str, str]]] = {
    "ташкент палауы (сиыр етімен)": {
        "kk": {
            "name": "Ташкент палауы (сиыр етімен)",
            "description": "Балғын сиыр еті, сары сәбіз, ноқат және дәмдеуіштермен қазанда пісірілген палау + тандыр нан.",
        },
        "ru": {
            "name": "Ташкентский плов (с говядиной)",
            "description": "Плов из казана со свежей говядиной, жёлтой морковью, нутом и специями + тандырная лепёшка.",
        },
        "en": {
            "name": "Tashkent Beef Pilaf (Plov)",
            "description": "Slow-cooked cauldron pilaf with tender beef, yellow carrots, chickpeas, spices, and tandoor bread.",
        },
    },
    "қолдан жасалған етті манты (5 дана) + қаймақ": {
        "kk": {
            "name": "Қолдан жасалған етті манты (5 дана) + қаймақ",
            "description": "Буға пісірілген ірі манты, сиыр еті мен пияз салмасы, фермерлік қаймақпен.",
        },
        "ru": {
            "name": "Домашние мясные манты (5 шт) + сметана",
            "description": "Крупные манты на пару с рубленой говядиной и луком, подаются с фермерской сметаной.",
        },
        "en": {
            "name": "Handmade Beef Manty Dumplings (5 pcs) + Sour Cream",
            "description": "Steamed Central Asian dumplings filled with chopped beef and onion, served with farm sour cream.",
        },
    },
    "мейрамхана кешкі сюрприз-боксы (2 порция)": {
        "kk": {
            "name": "Мейрамхана кешкі Сюрприз-боксы (2 порция)",
            "description": "Бас аспаздың бүгінгі 2 ыстық тағамы мен салаты — тағам ысырабын азайтатын тиімді сет.",
        },
        "ru": {
            "name": "Вечерний Сюрприз-бокс от ресторана (2 порции)",
            "description": "2 горячих блюда и салат дня от шеф-повара — выгодный набор для спасения еды.",
        },
        "en": {
            "name": "Chef's Evening Surprise Box (2 Portions)",
            "description": "Two hot main dishes and a fresh salad of the day curated by the chef to prevent food waste.",
        },
    },
    "неаполитан маргарита пиццасы (32 см)": {
        "kk": {
            "name": "Неаполитан Маргарита пиццасы (32 см)",
            "description": "Отын пешінде піскен жұқа қамыр, моцарелла ірімшігі, жаңа базилик және томат соусы.",
        },
        "ru": {
            "name": "Неаполитанская пицца Маргарита (32 см)",
            "description": "Тонкое тесто из дровяной печи, сыр моцарелла, свежий базилик и томатный соус.",
        },
        "en": {
            "name": "Neapolitan Margherita Pizza (32 cm)",
            "description": "Wood-fired thin crust pizza with fresh mozzarella, basil leaves, and rich tomato sauce.",
        },
    },
    "гриль лосось және цезарь салаты": {
        "kk": {
            "name": "Гриль лосось және Цезарь салаты",
            "description": "Грильде қуырылған лосось филесі, қытырлақ ромэн салаты және пармезан.",
        },
        "ru": {
            "name": "Лосось на гриле и салат Цезарь",
            "description": "Филе лосося на гриле с хрустящим салатом ромэн и сыром пармезан.",
        },
        "en": {
            "name": "Grilled Salmon & Caesar Salad",
            "description": "Char-grilled salmon fillet served with crisp romaine lettuce, parmesan, and Caesar dressing.",
        },
    },
    "блэк ангус бургер + картоп фри": {
        "kk": {
            "name": "Блэк Ангус бургер + картоп фри",
            "description": "Шырынды мрамор сиыр етінен котлет, чеддер, бриошь наны және үй соусы.",
        },
        "ru": {
            "name": "Бургер Блэк Ангус + картофель фри",
            "description": "Сочная котлета из мраморной говядины, сыр чеддер, булочка бриошь и фирменный соус.",
        },
        "en": {
            "name": "Black Angus Burger + Crispy Fries",
            "description": "Juicy marbled beef patty, melted cheddar, toasted brioche bun, house sauce, and golden fries.",
        },
    },
    "филадельфия ролл сеті (16 дана)": {
        "kk": {
            "name": "Филадельфия ролл сеті (16 дана)",
            "description": "Норвегиялық лосось, крем-чиз және балғын қиярмен 2 толық ролл.",
        },
        "ru": {
            "name": "Сет роллов Филадельфия (16 шт)",
            "description": "2 полноценных ролла с норвежским лососем, крем-чизом и свежим огурцом.",
        },
        "en": {
            "name": "Philadelphia Sushi Roll Set (16 pcs)",
            "description": "Two full sushi rolls made with Norwegian salmon, creamy cheese, and crisp cucumber.",
        },
    },
    "поке-боул лосось және авокадомен": {
        "kk": {
            "name": "Поке-боул лосось және авокадомен",
            "description": "Жапон күріші, балғын лосось, піскен авокадо, эдамаме және кунжут соусы.",
        },
        "ru": {
            "name": "Поке-боул с лососем и авокадо",
            "description": "Японский рис, свежий лосось, спелый авокадо, эдамаме и кунжутный соус.",
        },
        "en": {
            "name": "Salmon & Avocado Poke Bowl",
            "description": "Japanese rice bowl topped with fresh salmon, ripe avocado, edamame, and sesame dressing.",
        },
    },
    "сан-себастьян чизкейкі + капучино": {
        "kk": {
            "name": "Сан-Себастьян чизкейкі + капучино",
            "description": "Кілегейлі испан чизкейкі бельгиялық шоколад соусымен және балғын кофе.",
        },
        "ru": {
            "name": "Чизкейк Сан-Себастьян + капучино",
            "description": "Нежный сливочный испанский чизкейк с бельгийским шоколадом и свежим капучино.",
        },
        "en": {
            "name": "San Sebastian Cheesecake + Cappuccino",
            "description": "Creamy Basque burnt cheesecake drizzled with Belgian chocolate paired with fresh cappuccino.",
        },
    },
    "десерт сюрприз-боксы (3 тәтті)": {
        "kk": {
            "name": "Десерт Сюрприз-боксы (3 тәтті)",
            "description": "Күннің үздік 3 авторлық пирожныйы мен жидек тарты — 48% жеңілдік.",
        },
        "ru": {
            "name": "Десертный Сюрприз-бокс (3 сладости)",
            "description": "3 лучших авторских пирожных дня и ягодный тарт со скидкой 48%.",
        },
        "en": {
            "name": "Pastry Chef's Dessert Surprise Box (3 Treats)",
            "description": "Three artisan pastries and a fresh berry tart selected daily at 48% off.",
        },
    },
    "жасыл боул авокадо және киноамен": {
        "kk": {
            "name": "Жасыл боул авокадо және киноамен",
            "description": "Киноа, авокадо, черри қызанағы, микрокөк және лимон-зәйтүн тұздығы.",
        },
        "ru": {
            "name": "Зелёный боул с авокадо и киноа",
            "description": "Киноа, авокадо, томаты черри, микрозелень и лимонно-оливковая заправка.",
        },
        "en": {
            "name": "Green Quinoa & Avocado Bowl",
            "description": "Wholesome quinoa, ripe avocado, cherry tomatoes, microgreens, and lemon-olive oil dressing.",
        },
    },
    "француз круассан жиынтығы (3 дана)": {
        "kk": {
            "name": "Француз круассан жиынтығы (3 дана)",
            "description": "Таза сары маймен пісірілген қытырлақ круассандар — кешкі партия.",
        },
        "ru": {
            "name": "Набор французских круассанов (3 шт)",
            "description": "Хрустящие круассаны на натуральном сливочном масле — свежая вечерняя партия.",
        },
        "en": {
            "name": "French Butter Croissant Box (3 pcs)",
            "description": "Flaky golden croissants baked with pure butter — evening bakery batch.",
        },
    },
    "ашытқылы қол наны (sourdough)": {
        "kk": {
            "name": "Ашытқылы қол наны (Sourdough)",
            "description": "Бүгін таңертең тас пеште піскен табиғи ашытқылы нан.",
        },
        "ru": {
            "name": "Ремесленный хлеб на закваске (Sourdough)",
            "description": "Натуральный хлеб на закваске, испечённый сегодня утром в каменной печи.",
        },
        "en": {
            "name": "Artisan Sourdough Loaf",
            "description": "Naturally leavened sourdough bread baked fresh this morning in a stone deck oven.",
        },
    },
    "фермерлік сүт + сүзбе 5% жиынтығы": {
        "kk": {
            "name": "Фермерлік сүт + сүзбе 5% жиынтығы",
            "description": "Табиғи фермерлік сүт 1 л және 5% сүзбе 250 г, салқын сөреде сақталған.",
        },
        "ru": {
            "name": "Фермерское молоко + творог 5% (набор)",
            "description": "Натуральное фермерское молоко 1 л и творог 5% (250 г) с охлаждаемой витрины.",
        },
        "en": {
            "name": "Farm Milk (1 L) + 5% Cottage Cheese Set",
            "description": "Fresh farm whole milk (1 L) paired with 5% cottage cheese (250 g), kept chilled.",
        },
    },
    "жаңа көкөніс пен көк себеті (2 кг)": {
        "kk": {
            "name": "Жаңа көкөніс пен көк себеті (2 кг)",
            "description": "Піскен қызанақ, қияр, сәбіз және жаңа көкшөп жиынтығы.",
        },
        "ru": {
            "name": "Корзина свежих овощей и зелени (2 кг)",
            "description": "Спелые томаты, огурцы, морковь и пучок ароматной свежей зелени.",
        },
        "en": {
            "name": "Fresh Vegetables & Herbs Basket (2 kg)",
            "description": "Seasonal selection of ripe tomatoes, cucumbers, carrots, and fresh garden herbs.",
        },
    },
    # --- NEW DRINKS, PASTRY & GROCERY ITEMS ---
    "жаңа сығылған апельсин шырыны (0.5 л)": {
        "kk": {
            "name": "Жаңа сығылған апельсин шырыны (0.5 л)",
            "description": "Қантсыз 100% табиғи апельсин фреші, бүгін таңертең құйылған.",
        },
        "ru": {
            "name": "Свежевыжатый апельсиновый сок (0.5 л)",
            "description": "100% натуральный апельсиновый фреш без сахара, отжатый сегодня утром.",
        },
        "en": {
            "name": "Freshly Squeezed Orange Juice (0.5 L)",
            "description": "100% pure cold-pressed orange juice with no added sugar, bottled this morning.",
        },
    },
    "мұзды латте + матча жиынтығы (2 стақан)": {
        "kk": {
            "name": "Мұзды латте + матча жиынтығы (2 стақан)",
            "description": "Specialty арабикадан мұзды латте және жапон матча-латтесі — қос сусын сеті.",
        },
        "ru": {
            "name": "Айс-латте + матча-латте сет (2 стакана)",
            "description": "Освежающий айс-латте из спешелти-арабики и нежный японский матча-латте.",
        },
        "en": {
            "name": "Iced Latte & Matcha Latte Duo (2 Cups)",
            "description": "Specialty arabica iced latte paired with creamy ceremonial-grade Japanese matcha latte.",
        },
    },
    "үй лимонады: манго-маракуйя (1 л)": {
        "kk": {
            "name": "Үй лимонады: манго-маракуйя (1 л)",
            "description": "Жаңа манго пюресі, маракуйя, жалбыз және газдалған судан жасалған салқын сусын.",
        },
        "ru": {
            "name": "Домашний лимонад: манго-маракуйя (1 л)",
            "description": "Освежающий авторский лимонад с пюре манго, маракуйей и свежей мятой.",
        },
        "en": {
            "name": "Homemade Mango-Passionfruit Lemonade (1 L)",
            "description": "Sparkling house-made lemonade crafted with mango puree, passionfruit, and fresh mint.",
        },
    },
    "табиғи алма-жидек морсы (1 л)": {
        "kk": {
            "name": "Табиғи алма-жидек морсы (1 л)",
            "description": "Алматы апорты мен орман жидектерінен қайнатылған дәруменді салқын морс.",
        },
        "ru": {
            "name": "Натуральный яблочно-ягодный морс (1 л)",
            "description": "Витаминный домашний морс из алматинских яблок и лесных ягод без консервантов.",
        },
        "en": {
            "name": "Natural Apple & Forest Berry Fruit Drink (1 L)",
            "description": "Refreshing homemade fruit drink brewed from Almaty apples and wild berries.",
        },
    },
    "мерекелік макаронс жиынтығы (6 дана)": {
        "kk": {
            "name": "Мерекелік макаронс жиынтығы (6 дана)",
            "description": "Пісте, таңқурай, ваниль және шоколад дәмді француз макаронстары.",
        },
        "ru": {
            "name": "Набор французских макаронс (6 шт)",
            "description": "Ассорти нежных макаронс: фисташка, малина, мадагаскарская ваниль и шоколад.",
        },
        "en": {
            "name": "Artisan French Macarons Box (6 pcs)",
            "description": "Assorted pistachio, raspberry, Madagascar vanilla, and dark chocolate macarons.",
        },
    },
    "құлпынайлы мильфей + шәй сеті": {
        "kk": {
            "name": "Құлпынайлы мильфей + шәй сеті",
            "description": "Қытырлақ қабатты қамыр, ваниль кремі, балғын құлпынай және хош иісті шәй.",
        },
        "ru": {
            "name": "Клубничный мильфей + чайный сет",
            "description": "Хрустящее слоёное тесто с ванильным кремом, свежей клубникой и ароматным чаем.",
        },
        "en": {
            "name": "Strawberry Mille-Feuille + Tea Set",
            "description": "Crisp caramelized puff pastry layered with vanilla custard, fresh strawberries, and tea.",
        },
    },
    "органикалық зәйтүн майы мен паста жиынтығы": {
        "kk": {
            "name": "Органикалық зәйтүн майы мен паста жиынтығы",
            "description": "Extra Virgin зәйтүн майы (250 мл), итальян пастасы (500 г) және песто соусы.",
        },
        "ru": {
            "name": "Набор: оливковое масло и паста",
            "description": "Оливковое масло Extra Virgin (250 мл), итальянская паста (500 г) и соус песто.",
        },
        "en": {
            "name": "Organic Olive Oil & Italian Pasta Pack",
            "description": "Extra Virgin olive oil (250 ml), artisanal durum wheat pasta (500 g), and basil pesto.",
        },
    },
    "балғын багет және фермерлік ірімшік жиынтығы": {
        "kk": {
            "name": "Балғын багет және фермерлік ірімшік жиынтығы",
            "description": "Қытырлақ француз багеті мен гауда ірімшігі (200 г) — таңғы асқа дайын сет.",
        },
        "ru": {
            "name": "Свежий багет и фермерский сыр (набор)",
            "description": "Хрустящий французский багет и выдержанный сыр гауда (200 г) — идеально к завтраку.",
        },
        "en": {
            "name": "Fresh French Baguette & Farm Cheese Set",
            "description": "Crusty freshly baked baguette paired with aged farm Gouda cheese (200 g).",
        },
    },
    # --- LEGACY DB ITEMS ---
    "нан": {
        "kk": {"name": "Бидай наны", "description": "Жоғары сұрыпты бидай ұнынан пісірілген жұмсақ жаңа нан."},
        "ru": {"name": "Пшеничный хлеб", "description": "Мягкий свежий хлеб из пшеничной муки высшего сорта."},
        "en": {"name": "Fresh Wheat Bread", "description": "Soft freshly baked wheat loaf made from premium flour."},
    },
    "ашытқылы нан": {
        "kk": {"name": "Ашытқылы нан", "description": "Бүгін таңертең піскен қол наны, табиғи ашытқымен."},
        "ru": {"name": "Хлеб на закваске", "description": "Ремесленный хлеб на натуральной закваске, испечён сегодня утром."},
        "en": {"name": "Country Sourdough Bread", "description": "Handmade country loaf baked this morning with natural starter."},
    },
    "круассан жиынтығы": {
        "kk": {"name": "Круассан жиынтығы (2 дана)", "description": "2 дана майлы круассан, дәмхананың кешкі партиясы."},
        "ru": {"name": "Набор круассанов (2 шт)", "description": "2 свежих сливочных круассана, вечерняя партия пекарни."},
        "en": {"name": "Butter Croissant Duo (2 pcs)", "description": "Two freshly baked butter croissants from today's bakery batch."},
    },
    "қаймақ president 20%": {
        "kk": {"name": "Қаймақ President 20%", "description": "Қою табиғи қаймақ, 350 г."},
        "ru": {"name": "Сметана President 20%", "description": "Густая натуральная сметана, 350 г."},
        "en": {"name": "President 20% Sour Cream (350 g)", "description": "Rich, creamy natural sour cream, 350 g tub."},
    },
    "сүзбе эмиль 5% 180 г": {
        "kk": {"name": "Сүзбе Эмиль 5% (180 г)", "description": "Балғын сүзбе, салқын сөреде сақталған."},
        "ru": {"name": "Творог Эмиль 5% (180 г)", "description": "Свежий зернистый творог с охлаждаемой полки."},
        "en": {"name": "Emil 5% Cottage Cheese (180 g)", "description": "Fresh low-fat cottage cheese stored chilled."},
    },
}

CITY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "алматы": {"kk": "Алматы", "ru": "Алматы", "en": "Almaty"},
    "almaty": {"kk": "Алматы", "ru": "Алматы", "en": "Almaty"},
    "астана": {"kk": "Астана", "ru": "Астана", "en": "Astana"},
    "astana": {"kk": "Астана", "ru": "Астана", "en": "Astana"},
    "шымкент": {"kk": "Шымкент", "ru": "Шымкент", "en": "Shymkent"},
    "shymkent": {"kk": "Шымкент", "ru": "Шымкент", "en": "Shymkent"},
    "қарағанды": {"kk": "Қарағанды", "ru": "Караганда", "en": "Karaganda"},
    "караганда": {"kk": "Қарағанды", "ru": "Караганда", "en": "Karaganda"},
    "karaganda": {"kk": "Қарағанды", "ru": "Караганда", "en": "Karaganda"},
}

STORE_NAME_TRANSLATIONS: dict[str, dict[str, str]] = {
    "күнде нан & дәмхана": {
        "kk": "Күнде нан & Дәмхана",
        "ru": "Күнде нан & Пекарня",
        "en": "Kunde Nan & Bakery",
    },
    "ecofresh супермаркет": {
        "kk": "EcoFresh Супермаркет",
        "ru": "EcoFresh Супермаркет",
        "en": "EcoFresh Supermarket",
    },
    "duken 24 эко-дүкен": {
        "kk": "Duken 24 Эко-дүкен",
        "ru": "Duken 24 Эко-маркет",
        "en": "Duken 24 Eco Grocery",
    },
    "фермаг": {
        "kk": "Фермаг",
        "ru": "Фермаг",
        "en": "Fermag Farm Market",
    },
}


def normalize_lang(lang: str | None) -> LangCode:
    code = (lang or "kk").strip().lower()
    if code in ("kk", "ru", "en"):
        return code  # type: ignore[return-value]
    return "kk"


def category_icon(slug: str | None) -> str:
    if not slug:
        return "🍽️"
    meta = CATEGORY_META.get(slug.strip().lower())
    return meta["icon"] if meta else "🍽️"


def localize_category_name(slug: str | None, fallback: str | None = None, lang: str | None = None) -> str | None:
    if not slug:
        return fallback
    code = normalize_lang(lang)
    meta = CATEGORY_META.get(slug.strip().lower())
    if meta:
        return meta[code]
    if fallback and "/" in fallback:
        parts = [p.strip() for p in fallback.split("/") if p.strip()]
        if code == "ru" and len(parts) >= 2:
            return parts[1]
        return parts[0]
    return fallback


def localize_product_name(name: str, lang: str | None = None) -> str:
    if not lang:
        return name
    code = normalize_lang(lang)
    key = name.strip().lower()
    entry = PRODUCT_TRANSLATIONS.get(key)
    if entry:
        return entry[code]["name"]
    return name


def localize_product_description(name: str, description: str | None, lang: str | None = None) -> str | None:
    if not description or not lang:
        return description
    code = normalize_lang(lang)
    key = name.strip().lower()
    entry = PRODUCT_TRANSLATIONS.get(key)
    if entry:
        return entry[code]["description"]
    return description


def localize_city(city: str, lang: str | None = None) -> str:
    if not lang:
        return city
    code = normalize_lang(lang)
    entry = CITY_TRANSLATIONS.get(city.strip().lower())
    return entry[code] if entry else city


def localize_store_name(store_name: str, lang: str | None = None) -> str:
    if not lang:
        return store_name
    code = normalize_lang(lang)
    entry = STORE_NAME_TRANSLATIONS.get(store_name.strip().lower())
    return entry[code] if entry else store_name


def product_search_corpus(name: str, description: str | None, store_name: str, category_slug: str | None) -> str:
    """Concatenate KK, RU, and EN variants of a product + category for multilingual search."""
    parts = [name, description or "", store_name]
    key = name.strip().lower()
    entry = PRODUCT_TRANSLATIONS.get(key)
    if entry:
        for loc in ("kk", "ru", "en"):
            parts.append(entry[loc]["name"])
            parts.append(entry[loc]["description"])
    if category_slug:
        meta = CATEGORY_META.get(category_slug.strip().lower())
        if meta:
            parts.extend([category_slug, meta["kk"], meta["ru"], meta["en"]])
    s_entry = STORE_NAME_TRANSLATIONS.get(store_name.strip().lower())
    if s_entry:
        parts.extend([s_entry["kk"], s_entry["ru"], s_entry["en"]])
    return " ".join(parts).lower()
